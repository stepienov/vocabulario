"""Orkiestracja enrichmentu przez LSP (vocabulario.card.v1)."""

from __future__ import annotations

import asyncio
import logging
import re
import unicodedata
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app.ai.prompt_cache import pair_cache_key
from app.ai.schemas.similar_words import MIN_SIMILAR_FOR_QUIZ, MIN_SIMILAR_WORDS
from app.core.lemma_keys import canonical_lemma
from app.core.text_repair import repair_strings
from app.db.lifecycle import LifecycleBlocked
from app.lsp.constants import CARD_SCHEMA_VERSION, SUPPORTED_L2_LANGS
from app.lsp.lang_utils import articles_for
from app.lsp.models import LanguageManifest
from app.lsp.prompts import (
    build_inflection_gap_prompt_parts,
    build_inflection_prompt_parts,
    build_inflection_sense_prompt_parts,
    build_slot_inflection_prompt_parts,
)
from app.lsp.sense_binding import (
    QUALITY_GUARD as _QUALITY_GUARD,
    binding_matches,
    build_binding,
    glosses_from_context,
    groups_from_rejections,
    independent_forms as _independent_source_forms,
    parse_mismatches,
    variants_cover,
)
from app.lsp.registry import get_manifest
from app.lsp.validate import (
    apply_manifest_ui_labels,
    inflection_to_legacy_conjugation,
    validate_inflection,
)
from app.models import LanguageProfile
from app.services import inflection_check as icheck
from app.services.enrichment import (
    MAX_MEANINGS,
    _merge_examples_into_meanings,
    _normalize_related_words,
    _normalize_usages,
    _resolve_pos,
    examples_unique_across_meanings,
    filter_associations,
    strip_prepositional_construction_meanings,
)
from app.services.inflection_mapping import lookup_mapped_inflection
from app.services.inflection_rules import (
    RULESET_VERSION,
    RuleResult,
    apply_rules,
    fr_uses_dual_auxiliary,
)
from app.services.inflection_sources import SourceDataError, SourceUnavailableError
from app.services.llm import LLMService
from app.services.pos_normalize import normalize_pos_bucket
from app.services.similar_words import fetch_similar_words
from app.services.word_family_quality import filter_word_family

logger = logging.getLogger(__name__)

OnMeanings = Callable[[dict], Awaitable[None]]
OnStudy = Callable[[dict], Awaitable[None]]
OnRelated = Callable[[dict], Awaitable[None]]
# Alias dla starych testów / wywołań.
OnCore = OnStudy

_STEM_CHANGE_NOTE = re.compile(
    r"([a-záéíóúüñ])\s*[>:]\s*([a-záéíóúüñ]{1,3})",
    re.IGNORECASE,
)


def normalize_headword_note(raw: object) -> str | None:
    """Keep only a real stem-change mark like (e>ie). Drop regular/empty/invented notes."""
    text = str(raw or "").strip()
    if not text:
        return None
    match = _STEM_CHANGE_NOTE.search(text)
    if not match:
        return None
    src, dst = match.group(1).lower(), match.group(2).lower()
    if src == dst:
        return None
    return f"({src}>{dst})"


def _core_examples_valid(meanings: list[dict]) -> bool:
    glosses = [m.get("gloss_l1") for m in meanings if isinstance(m, dict) and m.get("gloss_l1")]
    if not glosses:
        return False
    return examples_unique_across_meanings({"meanings": meanings}, expected=len(glosses))


def _same_headword(left: str | None, right: str | None) -> bool:
    a = canonical_lemma(left)
    b = canonical_lemma(right)
    return bool(a and b and a == b)


_GRID_POS = {
    "verb": "verb",
    "noun": "noun",
    "adj": "adj",
    "adv": "adv",
    "pron": "pron",
    "det": "det",
    "num": "num",
}
_POLISH_ANTERIOR = "non_finite/imieslow_przeszly"
_POLISH_ANTERIOR_RULE = "pl_imperfective_no_anterior"


def _grid_category(pos: str | None, learning_lang: str) -> str | None:
    bucket = _resolve_pos(pos)
    key = _GRID_POS.get(bucket or "")
    if not key or not (learning_lang or "").strip():
        return None
    try:
        manifest = get_manifest(learning_lang)
    except Exception:
        return None
    grids = manifest.inflection_grids
    if grids is None or key not in grids.categories:
        return None
    category = grids.categories[key]
    if category.state == "invariant" or not category.slots:
        return None
    return key


def _confirmed_invariant(pos: str | None, learning_lang: str) -> bool:
    bucket = _resolve_pos(pos)
    key = _GRID_POS.get(bucket or "")
    if not key or not (learning_lang or "").strip():
        return False
    try:
        category = get_manifest(learning_lang).inflection_grids.categories[key]
    except Exception:
        return False
    return category.state == "invariant"


def _has_full_ai_grid_guard(language: str, pos: str | None) -> bool:
    bucket = _resolve_pos(pos)
    if bucket in {"phrase", "construction"}:
        return (language or "").strip().lower() not in {"zh", "vi"}
    return _grid_category(pos, language) is not None


def _language_features(language: str) -> dict[str, str]:
    if language.strip().lower() == "pt-br":
        return {"regional_variant": "pt_br"}
    return {}


def _russian_perfective_consistent(
    fields: icheck.VerbFields, values: Mapping[str, object]
) -> bool:
    present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
    future = {key for key, field in fields.fields.items() if field.tense == "budushchee"}
    return (
        not any(icheck.is_real_form(values.get(key)) for key in present)
        and bool(future)
        and all(
            icheck.is_real_form(values.get(key)) and len(str(values[key]).split()) == 1
            for key in future
        )
    )


def _polish_perfective_consistent(
    fields: icheck.VerbFields, values: Mapping[str, object], lemma: str
) -> bool:
    present = {key for key, field in fields.fields.items() if field.tense == "czas_terazniejszy"}
    future = {key for key, field in fields.fields.items() if field.tense == "czas_przyszly"}
    reflexive = canonical_lemma(lemma).endswith(" się")
    return (
        not any(icheck.is_real_form(values.get(key)) for key in present)
        and bool(future)
        and all(
            icheck.is_real_form(values.get(key))
            and (
                len(str(values[key]).split()) == 1
                or (
                    reflexive
                    and len(str(values[key]).split()) == 2
                    and str(values[key]).split()[-1].casefold() == "się"
                )
            )
            for key in future
        )
    )


def _generated_binding(
    glosses: list[str],
    grid_version: int,
    *,
    decision: str = "generated",
    groups: list[list[int]] | None = None,
    independent: Mapping[str, str | None] | None = None,
    sources: Mapping[str, object] | None = None,
) -> dict:
    if groups is None:
        groups = [list(range(len(glosses)))] if glosses else []
    return build_binding(
        glosses=glosses,
        groups=groups,
        independent=independent or {},
        sources=sources,
        grid_version=grid_version,
        ruleset_version=RULESET_VERSION,
        decision=decision,
    )


def _source_exclusively_imperfective(mapped: object) -> bool:
    inputs = getattr(mapped, "inputs", None)
    items = inputs.get("pl_aspect") if isinstance(inputs, Mapping) else None
    if not items:
        return False
    texts = {
        str(getattr(item, "text", "")).strip().casefold()
        for item in items
        if str(getattr(item, "text", "")).strip()
    }
    return texts == {"imperf"}


def _apply_polish_anterior_rule(
    values: dict[str, str],
    absent: set[str],
    provenance: dict[str, dict],
    *,
    imperfective: bool,
) -> None:
    """Niedokonany nie ma imiesłowu uprzedniego. To reguła, nie lista słów i nie pętla."""
    if not imperfective:
        return
    values.pop(_POLISH_ANTERIOR, None)
    absent.add(_POLISH_ANTERIOR)
    provenance[_POLISH_ANTERIOR] = {
        "source": "rule",
        "rule": _POLISH_ANTERIOR_RULE,
        "absent": True,
    }


def _normalize_pt_br_person_keys(
    verbs: object, manifest: LanguageManifest
) -> tuple[dict | None, dict[str, str]]:
    if not isinstance(verbs, dict) or not manifest.verbs:
        return verbs if isinstance(verbs, dict) else None, {}

    grids = manifest.verbs.person_grids
    fields_by_tense = {}
    for item in manifest.verbs.tenses:
        grid = grids.get(item.person_grid or "")
        if grid is not None:
            fields_by_tense[item.key] = set(grid.keys)
    normalized = dict(verbs)
    normalized_tenses: dict[str, object] = {}
    conflicts: dict[str, str] = {}
    source_tenses = verbs.get("tenses")
    if not isinstance(source_tenses, Mapping):
        return normalized, conflicts

    for tense, raw_forms in source_tenses.items():
        if not isinstance(raw_forms, Mapping):
            normalized_tenses[tense] = raw_forms
            continue
        allowed = fields_by_tense.get(tense, set())
        imperative = tense == "imperativo"
        aliases = (
            {
                "voce": "você",
                "voce_ele_ela": "você",
                "nos": "nós",
                "voces": "vocês",
                "voces_eles_elas": "vocês",
            }
            if imperative
            else {
                "voce": "ele",
                "voce_ele_ela": "ele",
                "voce_ele_ela_a_gente": "ele",
                "a_gente": "ele",
                "nos": "nós",
                "voces": "eles",
                "voces_eles_elas": "eles",
            }
        )
        candidates: dict[str, list[tuple[str, object]]] = {}
        passthrough: dict[str, object] = {}
        for person, value in raw_forms.items():
            alias_key = icheck.grid_key(person) if isinstance(person, str) else person
            target = person if person in allowed else aliases.get(alias_key)
            if target not in allowed:
                passthrough[person] = value
                continue
            candidates.setdefault(target, []).append((person, value))

        normalized_forms = dict(passthrough)
        for target, forms in candidates.items():
            if all(value == forms[0][1] for _, value in forms):
                normalized_forms[target] = forms[0][1]
                continue
            conflicts[f"tenses/{tense}/{target}"] = "person_alias_conflict"
            for source, value in forms:
                if source != target:
                    normalized_forms[source] = value
        normalized_tenses[tense] = normalized_forms

    normalized["tenses"] = normalized_tenses
    return normalized, conflicts


def _pt_br_ui_meta(manifest, existing: object) -> dict:
    meta = dict(existing) if isinstance(existing, dict) else {}
    if manifest.verbs is None:
        return meta
    grids = manifest.verbs.person_grids
    main_grid = grids["pt_br_5"]
    labels = {
        key: label
        for grid in grids.values()
        for key, label in grid.labels.items()
    }
    meta["person_order"] = list(main_grid.keys)
    meta["person_labels"] = labels
    return meta


def _table_spec(manifest: LanguageManifest, category_name: str, features=None):
    if category_name == "verb":
        fields = icheck.verb_fields(manifest)
        return fields, fields.slot_map(features)
    return None, icheck.category_fields(manifest.inflection_grids.categories[category_name])


def _table_values(inflection: dict, category_name: str, fields: icheck.VerbFields | None) -> dict:
    if category_name == "verb":
        return icheck.values_from_verbs(fields, inflection.get("verbs"))
    forms = inflection.get("forms")
    return dict(forms) if isinstance(forms, dict) else {}


def _features_acceptable(
    language: str,
    features: Mapping[str, object],
    fields: icheck.VerbFields | None,
    values: Mapping[str, object],
    lemma: str,
    check: Mapping[str, object],
) -> bool:
    expected = _language_features(language)
    allowed = set(expected)
    if language in {"pl", "ru"} and fields is not None:
        allowed.add("aspect")
    elif fields is None:
        category_name = check.get("category")
        if isinstance(category_name, str):
            try:
                dimensions = get_manifest(language).inflection_grids.categories[category_name].features
                allowed.update(dimensions)
                if any(
                    key in features and (
                        not isinstance(features[key], str) or features[key] not in dimension.values
                    )
                    for key, dimension in dimensions.items()
                ):
                    return False
            except Exception:
                return False
    if set(features) - allowed:
        return False
    if any(features.get(key) != value for key, value in expected.items()):
        return False
    aspect = features.get("aspect")
    if aspect is None:
        return True
    if aspect not in {"perfective", "imperfective", "biaspectual"} or fields is None:
        return False
    if aspect != "perfective":
        return True
    sources = check.get("feature_sources")
    if check.get("source_mode") == "full_ai" and (
        not isinstance(sources, Mapping) or sources.get("aspect") != icheck.AI_SOURCE
    ):
        return False
    if language == "ru":
        return _russian_perfective_consistent(fields, values)
    if language == "pl":
        return _polish_perfective_consistent(fields, values, lemma) and not icheck.is_real_form(
            values.get("non_finite/imieslow_przyszly")
        )
    return False


def _sense_ready(
    content: Mapping[str, object],
    inflection: Mapping[str, object],
    check: Mapping[str, object],
    *,
    values: Mapping[str, str],
    absent: list[str],
    grid_version: int,
) -> bool:
    glosses = _locked_glosses(content.get("meanings") or [])
    if not glosses:
        return True
    provenance = inflection.get("provenance") if isinstance(inflection.get("provenance"), dict) else {}
    binding = check.get("sense_binding")
    stored = check.get("independent_forms")
    independent = (
        stored
        if isinstance(stored, Mapping)
        else _independent_source_forms(values, set(absent), provenance)
    )
    if not binding_matches(
        binding,
        glosses=glosses,
        independent=independent,
        sources=inflection.get("sources") if isinstance(inflection.get("sources"), dict) else {},
        grid_version=grid_version,
        ruleset_version=RULESET_VERSION,
    ):
        return False
    if not variants_cover(content, binding):
        return False
    for variant in content.get("inflection_variants") or []:
        variant_inflection = variant["inflection"]
        variant_check = variant_inflection["check"]
        if (
            variant_check.get("category") != check.get("category")
            or variant_check.get("grid_version") != check.get("grid_version")
            or variant_check.get("source_mode") != check.get("source_mode")
            or "features" not in variant_check
            or "absent" not in variant_check
            or "excluded" not in variant_check
        ):
            return False
        checked_variant = {
            **variant_inflection,
            "check": {
                "language": check.get("language"),
                "lemma": check.get("lemma"),
                "pos": check.get("pos"),
                "quality_guard": check.get("quality_guard"),
                "feature_sources": check.get("feature_sources", {}),
                **variant_check,
            },
        }
        category = check.get("category")
        if category in {"noun", "adj"}:
            display_key = "nouns" if category == "noun" else "adjectives"
            if checked_variant.get(display_key) != checked_variant.get("forms"):
                return False
        if not has_required_inflection(
            {"inflection": checked_variant},
            pos=str(check.get("pos") or ""),
            lemma=str(check.get("lemma") or ""),
            learning_lang=str(check.get("language") or ""),
        ):
            return False
    return True


def has_required_inflection(
    content: dict, *, pos: str, lemma: str, learning_lang: str
) -> bool:
    """Odmiana, której LSP chce dla tego POS. Puste klucze to brak, nie sukces."""
    key = inflect_pos_key(pos, lemma=lemma, learning_lang=learning_lang)
    if key is None:
        return True
    inf = content.get("inflection") if isinstance(content.get("inflection"), dict) else {}
    check = inf.get("check")
    full_ai_grid_guard = _has_full_ai_grid_guard(learning_lang, pos)
    if (
        icheck.check_enabled(learning_lang)
        or full_ai_grid_guard
        or (
            isinstance(check, dict) and check.get("quality_guard") == _QUALITY_GUARD
        )
    ):
        ready = (
            isinstance(check, dict)
            and check.get("status") in icheck.READY_STATUSES
            and check_identity_matches(check, learning_lang=learning_lang, lemma=lemma, pos=pos)
            and not check.get("missing")
            and not check.get("unresolved")
        )
        if not ready:
            return False
        assert isinstance(check, dict)
        language = learning_lang.strip().lower()
        manifest = get_manifest(language)
        category_name = key if key in _GRID_POS.values() else "verb"
        source_mode = check.get("source_mode")
        features = check.get("features", {})
        fields, slot_map = _table_spec(
            manifest, category_name, features if isinstance(features, dict) else None
        )
        absent = check.get("absent")
        excluded = check.get("excluded")
        if (
            source_mode not in {"full_ai", "sources"}
            or check.get("category") != category_name
            or check.get("grid_version") != manifest.inflection_grids.version
            or not isinstance(features, dict)
            or not isinstance(absent, list)
            or not isinstance(excluded, list)
            or any(not isinstance(item, str) for item in absent + excluded)
            or check.get("source_error")
            or check.get("ai_error")
            or check.get("sense_error")
        ):
            return False
        values = _table_values(inf, category_name, fields)
        if source_mode == "full_ai" and (
            check.get("quality_guard") != _QUALITY_GUARD or not full_ai_grid_guard
        ):
            return False
        if not _features_acceptable(language, features, fields, values, lemma, check):
            return False
        actual = icheck.check_fields(
            manifest.inflection_grids.categories[category_name],
            slot_map,
            values,
            features=features,
            absent=absent,
        )
        shape_invalid = False
        if category_name == "verb" and fields is not None:
            shape_invalid = (
                language == "ja"
                and (
                    any(not icheck.japanese_form_has_reading(values[item]) for item in actual.filled)
                    or bool(icheck.japanese_conflicting_fields(fields, values, absent))
                )
            ) or (
                language == "pl"
                and any(
                    not icheck.polish_adverbial_form_valid(fields.fields[item], values[item])
                    for item in actual.filled
                )
            )
        if (
            _final_status(actual, _resolve_pos(pos) or "unknown", 0) != check["status"]
            or actual.unknown
            or set(values) != set(actual.filled)
            or set(absent) != set(actual.absent)
            or set(excluded) != set(actual.excluded)
            or shape_invalid
        ):
            return False
        provenance = inf.get("provenance")
        if not isinstance(provenance, dict):
            return False
        for field in actual.filled:
            entry = provenance.get(field)
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("source"), str)
                or not entry["source"]
                or entry.get("absent") is True
                or (source_mode == "full_ai" and entry["source"] != icheck.AI_SOURCE)
            ):
                return False
        for field in actual.absent:
            entry = provenance.get(field)
            if (
                not isinstance(entry, dict)
                or not isinstance(entry.get("source"), str)
                or not entry["source"]
                or entry.get("absent") is not True
                or (
                    source_mode == "full_ai"
                    and entry["source"] != icheck.AI_SOURCE
                    and entry.get("rule") != _POLISH_ANTERIOR_RULE
                )
            ):
                return False
        if (
            category_name == "verb"
            and content.get("conjugation")
            and icheck.values_from_verbs(fields, content["conjugation"]) != values
        ):
            return False
        return _sense_ready(
            content,
            inf,
            check,
            values=values,
            absent=absent,
            grid_version=manifest.inflection_grids.version,
        )
    if (
        content.get("inflection_status") == "not_applicable"
        and _resolve_pos(pos) in {"phrase", "construction"}
    ):
        return True
    verbs = inf.get("verbs") if isinstance(inf, dict) else None
    has_forms = isinstance(verbs, dict) and (verbs.get("tenses") or verbs.get("non_finite"))
    return bool(has_forms or content.get("conjugation"))


def _check_identity(learning_lang: str, lemma: str, pos: str | None) -> dict[str, str]:
    return {
        "language": (learning_lang or "").strip().lower(),
        "lemma": canonical_lemma(lemma) or "",
        "pos": _resolve_pos(pos) or "unknown",
    }


def check_identity_matches(
    check: dict, *, learning_lang: str, lemma: str, pos: str | None
) -> bool:
    identity = _check_identity(learning_lang, lemma, pos)
    return bool(identity["lemma"]) and all(check.get(k) == v for k, v in identity.items())


def _skip_current_inflection(pos: str | None, learning_lang: str) -> bool:
    """Potwierdzona nieodmienność. Brak implementacji nie jest już not_applicable."""
    return _confirmed_invariant(pos, learning_lang)


def normalize_inflection_status(
    content: dict, *, pos: str | None, learning_lang: str
) -> dict:
    if _skip_current_inflection(pos, learning_lang):
        return {**content, "inflection_status": "not_applicable"}
    if _resolve_pos(pos) in _GRID_POS and content.get("inflection_status") == "not_applicable":
        content = dict(content)
        content.pop("inflection_status")
    return content


def inflect_pos_key(pos: str | None, lemma: str = "", learning_lang: str = "") -> str | None:
    bucket = _resolve_pos(pos) or "unknown"
    if bucket == "construction":
        return None if _confirmed_invariant("verb", learning_lang) else "verb"
    if bucket == "phrase":
        words = (lemma or "").split()
        articles = articles_for(learning_lang)
        if words and words[0].lower().rstrip("'") in articles:
            return None
        return None if _confirmed_invariant("verb", learning_lang) else "verb"
    if _skip_current_inflection(pos, learning_lang):
        return None
    return _grid_category(pos, learning_lang)


def side_jobs_need_retry(
    lookup_lemma: str,
    lookup_pos: str | None,
    final_lemma: str,
    final_pos: str | None,
    *,
    learning_lang: str = "",
) -> tuple[bool, bool]:
    """Czy similar / odmiana odpalone na POS/lemat z lookupu są nieaktualne.

    Lookup często ma już formę hasłową i POS. Retry tylko gdy core je zmieni
    (albo dopiero ustali POS, gdy lookup był unknown).
    """
    lemma_changed = bool(
        lookup_lemma and final_lemma and not _same_headword(lookup_lemma, final_lemma)
    )
    look_p = normalize_pos_bucket(lookup_pos)
    final_p = normalize_pos_bucket(final_pos)
    pos_changed = look_p != final_p and not (
        look_p != "unknown" and final_p == "unknown"
    )
    retry_similar = lemma_changed or pos_changed
    retry_inflection = lemma_changed or pos_changed or (
        inflect_pos_key(lookup_pos, lemma=lookup_lemma, learning_lang=learning_lang)
        != inflect_pos_key(final_pos, lemma=final_lemma, learning_lang=learning_lang)
    )
    return retry_similar, retry_inflection


def _locked_glosses(meanings: list) -> list[str]:
    out: list[str] = []
    for m in meanings:
        if isinstance(m, dict):
            g = str(m.get("gloss_l1") or "").strip()
            if g:
                out.append(g)
    return out


def _glosses_match_locked(locked: list[str], finished: dict) -> bool:
    got = _locked_glosses(finished.get("meanings") or [])
    return got == locked


def _force_locked_glosses(locked: list[str], finished: dict) -> dict:
    data = dict(finished)
    meanings = [m for m in (data.get("meanings") or []) if isinstance(m, dict)]
    forced: list[dict] = []
    for i, gloss in enumerate(locked):
        base = dict(meanings[i]) if i < len(meanings) else {}
        base["gloss_l1"] = gloss
        forced.append(base)
    data["meanings"] = forced
    return data


async def _fetch_meanings(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str,
    *,
    gloss_hint: str | None,
) -> dict:
    return await llm.enrich_meanings(profile, lemma, pos, gloss_hint)


async def _fetch_study_finish(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str,
    locked_meanings: list[dict],
) -> dict:
    locked = _locked_glosses(locked_meanings)
    study = await llm.enrich_study_finish(profile, lemma, pos, locked_meanings)
    if not _glosses_match_locked(locked, study):
        study = await llm.enrich_study_finish(profile, lemma, pos, locked_meanings)
    if not _glosses_match_locked(locked, study):
        study = _force_locked_glosses(locked, study)

    meanings = [m for m in (study.get("meanings") or []) if isinstance(m, dict)]
    if _core_examples_valid(meanings):
        return study

    glosses = _locked_glosses(meanings) or locked
    if glosses:
        pos_final = _resolve_pos(study.get("pos")) or _resolve_pos(pos) or "unknown"
        examples_data = await llm.generate_examples(
            lemma=study.get("lemma") or lemma,
            pos=pos_final,
            glosses=glosses,
            native=profile.app_lang,
            learning=profile.learning_lang,
            retry=True,
        )
        _merge_examples_into_meanings(study, examples_data)
        study = _force_locked_glosses(locked or glosses, study)
    return study


# Kompatybilność starych testów: patchowali `_fetch_core_with_examples`.
async def _fetch_core_with_examples(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str,
    *,
    gloss_hint: str | None,
) -> dict:
    meanings = await _fetch_meanings(
        llm, profile, lemma, pos, gloss_hint=gloss_hint
    )
    locked = [
        {"gloss_l1": g}
        for g in _locked_glosses(meanings.get("meanings") or [])
    ]
    if not locked:
        locked = [{"gloss_l1": gloss_hint or "bedeutung"}]
    return await _fetch_study_finish(
        llm, profile, meanings.get("lemma") or lemma, pos, locked
    )


async def fetch_lsp_inflection(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    previous: dict | None = None,
    meaning_context: list[str] | None = None,
) -> dict:
    pos_final = inflect_pos_key(pos, lemma=lemma, learning_lang=profile.learning_lang)
    if pos_final is None:
        return {}
    if icheck.check_enabled(profile.learning_lang):
        if pos_final != "verb":
            from app.lsp.inflection_arbitration import fetch_checked_slots

            return await fetch_checked_slots(
                llm,
                profile,
                lemma,
                pos,
                pos_final,
                previous=previous,
                meaning_context=meaning_context,
            )
        return await _fetch_checked_inflection(
            llm,
            profile,
            lemma,
            pos,
            previous=previous,
            meaning_context=meaning_context,
        )
    manifest = get_manifest(profile.learning_lang)
    full_ai_grid_guard = _has_full_ai_grid_guard(profile.learning_lang, pos)
    if pos_final != "verb":
        from app.lsp.inflection_arbitration import fetch_slot_inflection

        return await fetch_slot_inflection(
            llm,
            profile,
            lemma,
            pos,
            pos_final,
            previous=previous,
            meaning_context=meaning_context,
        )
    if full_ai_grid_guard and isinstance(previous, dict):
        check = previous.get("check")
        if (
            isinstance(check, dict)
            and check.get("quality_guard") == _QUALITY_GUARD
            and check.get("source_mode") == "full_ai"
            and check.get("category") == "verb"
            and check.get("grid_version") == manifest.inflection_grids.version
            and check_identity_matches(
                check, learning_lang=profile.learning_lang, lemma=lemma, pos=pos
            )
            and binding_matches(
                check.get("sense_binding"),
                glosses=glosses_from_context(meaning_context),
                independent={},
                sources=previous.get("sources") if isinstance(previous.get("sources"), dict) else {},
                grid_version=manifest.inflection_grids.version,
                ruleset_version=RULESET_VERSION,
            )
        ):
            glosses = glosses_from_context(meaning_context)
            if has_required_inflection(
                {
                    "inflection": previous,
                    "inflection_variants": previous.get("inflection_variants", []),
                    "meanings": [{"gloss_l1": gloss} for gloss in glosses],
                },
                pos=pos, lemma=lemma, learning_lang=profile.learning_lang,
            ):
                return dict(previous)
            if len(glosses) <= 1 and not previous.get("inflection_variants") and not check.get("sense_error"):
                return await _retry_full_ai_inflection(
                    llm, profile, lemma, pos, previous, meaning_context=meaning_context
                )
    app_lang = profile.app_lang
    static, dynamic = build_inflection_prompt_parts(
        manifest,
        lemma=lemma,
        pos=pos_final,
        app_lang=app_lang,
        meaning_context=meaning_context,
    )
    prompt = static + "\n" + dynamic if dynamic else static
    cache_key = pair_cache_key("inflect", app_lang, manifest.code)
    try:
        raw = await llm.generate_lsp_inflection(
            prompt,
            cache_key=cache_key if dynamic else None,
            prompt_static=static if dynamic else None,
            prompt_dynamic=dynamic or None,
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        if not full_ai_grid_guard:
            raise
        logger.exception("inflection_check ai_error lang=%s pos=%s", manifest.code, pos)
        failed = _guard_full_inflection(
            validate_inflection(None, manifest, pos=pos_final),
            manifest.code,
            lemma,
            pos,
            meaning_context=meaning_context,
        )
        failed["check"]["ai_error"] = True
        return failed
    inflection = validate_inflection(raw, manifest, pos=pos_final)
    if full_ai_grid_guard:
        guarded = _guard_full_inflection(
            inflection, manifest.code, lemma, pos, meaning_context=meaning_context
        )
        if not isinstance(raw, dict):
            logger.warning("inflection_check invalid_ai_response lang=%s pos=%s", manifest.code, pos)
            guarded["check"]["ai_error"] = True
        icheck.log_outcome(
            language=manifest.code,
            pos=_resolve_pos(pos) or "unknown",
            before=icheck.MISSING,
            after=guarded["check"]["status"],
            source_forms=0,
            ai_forms=guarded["check"]["ai_forms"],
            requested=len(icheck.verb_fields(manifest).fields),
            rejected=guarded["check"]["rejected"],
            ai_called=True,
        )
        from app.lsp.inflection_arbitration import attach_generated_variants

        return attach_generated_variants(
            guarded,
            raw if isinstance(raw, dict) else None,
            glosses=glosses_from_context(meaning_context),
            manifest=manifest,
        )
    return inflection


def _guard_full_inflection(
    inflection: dict,
    language: str,
    lemma: str,
    pos: str | None,
    *,
    meaning_context: list[str] | None,
) -> dict:
    manifest = get_manifest(language)
    language = manifest.code
    category = manifest.inflection_grids.categories["verb"]
    fields = icheck.verb_fields(manifest)
    unresolved: dict[str, str] = {}
    known_absent: dict[str, str] = {}
    features = _language_features(language)
    previous_check = inflection.get("check")
    saved_check = (
        isinstance(previous_check, dict)
        and previous_check.get("quality_guard") == _QUALITY_GUARD
        and previous_check.get("source_mode") == "full_ai"
        and previous_check.get("category") == "verb"
        and previous_check.get("grid_version") == manifest.inflection_grids.version
        and check_identity_matches(previous_check, learning_lang=language, lemma=lemma, pos=pos)
    )
    previous_provenance = inflection.get("provenance")
    ai_absent: set[str] = set()
    if saved_check:
        if isinstance(previous_provenance, dict):
            ai_absent = {
                key
                for key in previous_check.get("absent") or []
                if isinstance(key, str)
                and key in fields.fields
                and isinstance(previous_provenance.get(key), dict)
                and previous_provenance[key].get("source") == icheck.AI_SOURCE
                and previous_provenance[key].get("absent") is True
            }
    old_verbs, alias_conflicts = (
        _normalize_pt_br_person_keys(inflection.get("verbs"), manifest)
        if language == "pt-br"
        else (inflection.get("verbs"), {})
    )
    unresolved.update(alias_conflicts)
    context = glosses_from_context(meaning_context)
    raw_values = icheck.values_from_verbs(fields, old_verbs)
    raw_value_count = len(raw_values)
    if isinstance(previous_check, dict) and not saved_check:
        logger.warning("inflection_check discarded_invalid_previous lang=%s pos=%s", language, pos)
        raw_values = {}
    if saved_check:
        provenance = previous_provenance if isinstance(previous_provenance, dict) else {}
        raw_values = {
            key: value
            for key, value in raw_values.items()
            if key not in fields.fields
            or (
                isinstance(provenance.get(key), dict)
                and provenance[key].get("source") == icheck.AI_SOURCE
                and provenance[key].get("absent") is not True
            )
        }
    if language == "ja":
        conflicts = icheck.japanese_conflicting_fields(fields, raw_values, ai_absent)
        if conflicts:
            logger.warning("inflection_check inconsistent_japanese_slots count=%d", len(conflicts))
            raw_values = {key: value for key, value in raw_values.items() if key not in conflicts}
            ai_absent -= conflicts
    feature_sources: dict[str, str] = {}
    if language in {"pl", "ru"} and "aspect" not in features:
        supplied = old_verbs.get("features") if isinstance(old_verbs, dict) else None
        previous_sources = (
            previous_check.get("feature_sources") if isinstance(previous_check, dict) else None
        )
        if (
            saved_check
            and isinstance(previous_sources, dict)
            and previous_sources.get("aspect") == icheck.AI_SOURCE
        ):
            supplied = previous_check.get("features")
        if isinstance(supplied, dict) and supplied.get("aspect") in {
            "perfective",
            "imperfective",
            "biaspectual",
        }:
            aspect = supplied.get("aspect")
            tense = "nastoyashchee" if language == "ru" else "czas_terazniejszy"
            present = {key for key, field in fields.fields.items() if field.tense == tense}
            present_filled = any(icheck.is_real_form(raw_values.get(key)) for key in present)
            if aspect == "perfective" and present_filled:
                unresolved.update((key, "aspect_conflicts_with_present") for key in present)
            elif aspect == "perfective" and (
                _russian_perfective_consistent(fields, raw_values)
                if language == "ru"
                else _polish_perfective_consistent(fields, raw_values, lemma)
            ):
                if language == "pl" and icheck.is_real_form(
                    raw_values.get("non_finite/imieslow_przyszly")
                ):
                    raw_values.pop("non_finite/imieslow_przyszly")
                    logger.info("inflection_quality lang=pl rejected_perfective_contemporary=1")
                features["aspect"] = "perfective"
                feature_sources["aspect"] = icheck.AI_SOURCE
            elif aspect == "imperfective":
                features["aspect"] = "imperfective"
                feature_sources["aspect"] = icheck.AI_SOURCE
            elif aspect == "biaspectual":
                features["aspect"] = "biaspectual"
                feature_sources["aspect"] = icheck.AI_SOURCE
    excluded = set(icheck.check_fields(category, fields.slot_map(features), {}, features=features).excluded)
    if language == "ru" and "aspect" not in features:
        present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
        if present and present.issubset(ai_absent):
            ai_absent -= present
    ai_absent -= set(unresolved) | excluded
    absent = set(ai_absent)
    if language == "pl" and features.get("aspect") == "imperfective" and _POLISH_ANTERIOR in fields.fields:
        absent.add(_POLISH_ANTERIOR)
    blocked = set(unresolved) | absent | excluded
    values = {
        key: str(value).strip()
        for key, value in raw_values.items()
        if key in fields.fields and key not in blocked and icheck.is_real_form(value)
        and (language != "pl" or icheck.polish_adverbial_form_valid(fields.fields[key], value))
        and (
            language != "ja"
            or icheck.japanese_form_has_reading(value)
            or (
                icheck.japanese_needs_reading(str(value))
                and not any(char in str(value) for char in "()（）")
            )
        )
    }
    unknown = {key: value for key, value in raw_values.items() if key not in fields.fields}
    checked_values = {
        key: value
        for key, value in values.items()
        if language != "ja" or icheck.japanese_form_has_reading(value)
    }
    checked = icheck.check_fields(
        category, fields.slot_map(features), {**unknown, **checked_values}, features=features, absent=absent
    )
    verbs = icheck.verbs_from_values(fields, values)
    if verbs and language == "pt-br":
        verbs["ui_meta"] = _pt_br_ui_meta(
            manifest, old_verbs.get("ui_meta") if isinstance(old_verbs, dict) else None
        )
    elif verbs and isinstance(old_verbs, dict) and isinstance(old_verbs.get("ui_meta"), dict):
        verbs["ui_meta"] = old_verbs["ui_meta"]
    provenance = {key: {"source": icheck.AI_SOURCE} for key in values}
    if saved_check and isinstance(previous_provenance, dict):
        for key in values:
            previous_entry = previous_provenance.get(key)
            if isinstance(previous_entry, dict) and previous_entry.get("reading_source") == icheck.AI_SOURCE:
                provenance[key]["reading_source"] = icheck.AI_SOURCE
    provenance.update(
        (key, {"source": icheck.AI_SOURCE, "absent": True}) for key in checked.absent if key in ai_absent
    )
    if language == "pl" and _POLISH_ANTERIOR in absent and features.get("aspect") == "imperfective":
        provenance[_POLISH_ANTERIOR] = {
            "source": "rule",
            "rule": _POLISH_ANTERIOR_RULE,
            "absent": True,
        }
    sources: dict[str, dict] = {}
    rejected = raw_value_count - len(values)
    if rejected:
        logger.info("inflection_quality lang=%s rejected=%d", language, rejected)
    return {
        **inflection,
        "verbs": verbs,
        "check": {
            **_check_identity(language, lemma, pos),
            "category": "verb",
            "grid_version": manifest.inflection_grids.version,
            "quality_guard": _QUALITY_GUARD,
            "source_mode": "full_ai",
            "sense_binding": _generated_binding(
                context,
                manifest.inflection_grids.version,
                decision="generated",
            ),
            "status": _final_status(checked, _resolve_pos(pos) or "unknown", 0),
            "missing": list(checked.missing),
            "absent": list(checked.absent),
            "excluded": list(checked.excluded),
            "unresolved": sorted(unresolved),
            "unresolved_reasons": unresolved,
            "unknown": list(checked.unknown),
            "features": features,
            "feature_sources": feature_sources,
            "source_error": False,
            "ai_error": False,
            "ai_forms": len(values),
            "rejected": rejected,
        },
        "provenance": provenance,
        "sources": sources,
    }


async def _retry_full_ai_inflection(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    previous: dict,
    *,
    meaning_context: list[str] | None,
) -> dict:
    language = profile.learning_lang
    manifest = get_manifest(language)
    fields = icheck.verb_fields(manifest)
    current = _guard_full_inflection(
        previous, language, lemma, pos, meaning_context=meaning_context
    )
    check = current["check"]
    unresolved = set(check["unresolved"])
    values = icheck.values_from_verbs(fields, current.get("verbs"))
    known = {key: str(value) for key, value in values.items() if icheck.is_real_form(value)}
    reading_needed = {
        key: form
        for key, form in known.items()
        if language == "ja" and not icheck.japanese_form_has_reading(form)
    }
    reading_groups = _japanese_reading_groups(fields, reading_needed)
    requested = list(dict.fromkeys(
        key
        for key in [*check["missing"], *sorted(unresolved)]
        if key not in reading_needed or key in reading_groups
    ))
    if not requested:
        return current

    labels = [
        (key, " · ".join(filter(None, (fields.fields[key].tense_label, fields.fields[key].person_label))))
        for key in requested
    ]
    request_aspect = language in {"pl", "ru"} and "aspect" not in check["features"]
    static, dynamic = build_inflection_gap_prompt_parts(
        manifest,
        lemma=lemma,
        pos="verb",
        app_lang=profile.app_lang,
        known={key: form for key, form in known.items() if key not in reading_needed},
        requested=labels,
        reading_forms={key: reading_needed[key] for key in reading_groups},
        meaning_context=meaning_context,
        request_aspect=request_aspect,
    )
    try:
        raw = await llm.generate_lsp_inflection_gaps(
            prompt_static=static,
            prompt_dynamic=dynamic,
            cache_key=pair_cache_key("inflect_gaps", profile.app_lang, manifest.code),
            requested=requested,
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("inflection_check ai_error lang=%s pos=%s", language, pos)
        check["ai_error"] = True
        check["requested"] = len(requested)
        icheck.log_outcome(
            language=language, pos=_resolve_pos(pos) or "unknown", before=check["status"],
            after=check["status"], source_forms=0, ai_forms=0, requested=len(requested),
            rejected=0, ai_called=True,
        )
        return current

    absent = set(check["absent"])
    provenance = dict(current["provenance"])
    rejected = 0
    added = 0
    answer = raw.get("forms") if isinstance(raw, dict) else None
    if isinstance(answer, dict):
        wanted = set(requested)
        for key, form in answer.items():
            if key not in wanted:
                rejected += 1
            elif key in reading_groups:
                reading = icheck.japanese_reading_from_answer(form, reading_needed[key])
                annotated = f"{reading_needed[key]}（{reading}）" if reading else ""
                if not reading or not icheck.japanese_form_has_reading(annotated):
                    rejected += 1
                    continue
                for target in reading_groups[key]:
                    known[target] = annotated
                    provenance[target] = {
                        **provenance[target],
                        "reading_source": icheck.AI_SOURCE,
                    }
            elif form is None:
                absent.add(key)
                provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
            elif icheck.is_real_form(form) and (
                language != "ja" or icheck.japanese_form_has_reading(form)
            ) and (
                language != "pl" or icheck.polish_adverbial_form_valid(fields.fields[key], form)
            ):
                known[key] = str(form).strip()
                provenance[key] = {"source": icheck.AI_SOURCE}
                added += 1
            else:
                rejected += 1
    else:
        rejected += 1

    verbs = icheck.verbs_from_values(fields, known) or {"tenses": {}, "non_finite": {}}
    old_verbs = current.get("verbs")
    if isinstance(old_verbs, dict) and isinstance(old_verbs.get("ui_meta"), dict):
        verbs["ui_meta"] = old_verbs["ui_meta"]
    supplied_features = raw.get("features") if isinstance(raw, dict) else None
    if request_aspect and isinstance(supplied_features, dict):
        verbs["features"] = {"aspect": supplied_features.get("aspect")}
    candidate = {
        **current,
        "verbs": verbs,
        "check": {**check, "absent": sorted(absent)},
        "provenance": provenance,
    }
    retried = _guard_full_inflection(
        candidate, language, lemma, pos, meaning_context=meaning_context
    )
    retried["check"]["requested"] = len(requested)
    retried["check"]["rejected"] += rejected
    icheck.log_outcome(
        language=language, pos=_resolve_pos(pos) or "unknown", before=check["status"],
        after=retried["check"]["status"], source_forms=0, ai_forms=added,
        requested=len(requested), rejected=rejected, ai_called=True,
    )
    return retried


def _japanese_reading_groups(
    fields: icheck.VerbFields, reading_needed: Mapping[str, str]
) -> dict[str, list[str]]:
    groups: dict[str, list[str]] = {}
    representatives: dict[tuple[str, str], str] = {}
    for key, surface in reading_needed.items():
        group = (fields.fields[key].slot, surface)
        representative = representatives.setdefault(group, key)
        groups.setdefault(representative, []).append(key)
    return groups


def _restore_japanese_conflicts(
    fields: icheck.VerbFields,
    values: dict[str, str],
    absent: set[str],
    provenance: dict,
    source_values: Mapping[str, str] | None = None,
) -> None:
    conflicts = icheck.japanese_conflicting_fields(fields, values, absent)
    if not conflicts:
        return
    logger.warning("inflection_check inconsistent_japanese_slots count=%d", len(conflicts))
    for key in conflicts:
        absent.discard(key)
        if source_values is not None and key in source_values:
            values[key] = source_values[key]
            provenance[key].pop("reading_source", None)
        else:
            values.pop(key, None)
            provenance.pop(key, None)


def _single_field_slots(fields: icheck.VerbFields) -> set[str]:
    """Pola, którym forma slotu odpowiada jednoznacznie (ja/ko: osoby jednego slotu nie)."""
    per_entry: dict[tuple[str, str], list[str]] = {}
    for key, f in fields.fields.items():
        per_entry.setdefault((f.slot, f.tense or f"nf:{f.nf}"), []).append(key)
    return {keys[0] for keys in per_entry.values() if len(keys) == 1}


def _previous_ai_answers(
    previous: dict | None,
    fields: icheck.VerbFields,
    identity: dict[str, str],
    grid_version: int,
) -> tuple[dict[str, str], set[str], dict]:
    if not isinstance(previous, dict):
        return {}, set(), {}
    check = previous.get("check")
    if (
        not isinstance(check, dict)
        or any(check.get(k) != v for k, v in identity.items())
        or check.get("category") != "verb"
        or check.get("grid_version") != grid_version
        or check.get("source_mode") not in {"full_ai", "sources"}
    ):
        return {}, set(), {}
    provenance = previous.get("provenance") if isinstance(previous.get("provenance"), dict) else {}

    def from_ai(key: str) -> bool:
        p = provenance.get(key)
        return isinstance(p, dict) and p.get("source") == icheck.AI_SOURCE

    values = icheck.values_from_verbs(fields, previous.get("verbs"))
    forms = {
        k: str(v).strip()
        for k, v in values.items()
        if k in fields.fields
        and from_ai(k)
        and provenance[k].get("absent") is not True
        and icheck.is_real_form(v)
    }
    absent = {
        k
        for k in check.get("absent") or []
        if k in fields.fields and from_ai(k) and provenance[k].get("absent") is True
    }
    return forms, absent, previous


def _reuse_japanese_readings(
    previous: dict, fields: icheck.VerbFields, values: dict[str, str], provenance: dict[str, dict]
) -> None:
    old_values = icheck.values_from_verbs(fields, previous.get("verbs"))
    old_provenance = previous.get("provenance")
    if not isinstance(old_provenance, dict):
        return
    for key, surface in values.items():
        old = old_provenance.get(key)
        current = provenance.get(key)
        old_form = old_values.get(key)
        if (
            not icheck.japanese_needs_reading(surface)
            or not isinstance(old, dict)
            or not isinstance(current, dict)
            or old.get("reading_source") != icheck.AI_SOURCE
            or old.get("source") != current.get("source")
            or old.get("rule") != current.get("rule")
            or not isinstance(old_form, str)
            or not old_form.startswith(surface)
        ):
            continue
        reading = icheck.japanese_reading_from_answer(old_form, surface)
        annotated = f"{surface}（{reading}）" if reading else ""
        if reading and icheck.japanese_form_has_reading(annotated):
            values[key] = annotated
            provenance[key] = {**current, "reading_source": icheck.AI_SOURCE}


async def _fetch_checked_inflection(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    previous: dict | None,
    meaning_context: list[str] | None,
) -> dict:
    """E-006/F-005: zrodlo, potem AI tylko dla pol nieustalonych dla znaczenia 0."""
    from app.lsp.inflection_arbitration import fetch_checked_verb

    return await fetch_checked_verb(
        llm,
        profile,
        lemma,
        pos,
        previous=previous,
        meaning_context=meaning_context,
    )


def _add_sources(sources: dict[str, dict], provenance) -> None:
    for p in provenance:
        sources.setdefault(
            p.source,
            {
                "revision": p.revision,
                "sha256": p.sha256,
                "license": p.license,
                "license_url": p.license_url,
                "url": p.url,
                "attribution": p.attribution,
            },
        )


def _person_invariant_fields(lang: str, fields: icheck.VerbFields) -> set[str]:
    """ja masu: jedna forma dla wszystkich osób (T-005, ja.masu_persons)."""
    if lang != "ja":
        return set()
    return {key for key, f in fields.fields.items() if f.slot == "catalog_masu"}


def _final_status(check: icheck.CheckResult, bucket: str, source_forms: int) -> str:
    """Zwrot bez form, gdy AI jawnie zaprzeczyło wszystkim polom: odmiana nie dotyczy."""
    if (
        check.status == icheck.MISSING
        and not check.missing
        and not check.filled
        and check.absent
        and source_forms == 0
        and bucket in {"phrase", "construction"}
    ):
        return icheck.NOT_APPLICABLE
    return check.status


def _resolve_lemma_pos(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    payload: dict,
) -> tuple[str, str]:
    payload_lemma = payload.get("lemma") or lemma
    pos_lookup = _resolve_pos(pos) or pos or "unknown"
    if lemma and payload_lemma and not _same_headword(lemma, payload_lemma):
        lemma_final = lemma
    else:
        from app.services.pos_normalize import prefer_citation_headword

        lemma_final = prefer_citation_headword(
            lemma,
            payload_lemma,
            pos=pos_lookup,
            learning_lang=profile.learning_lang,
        ) or payload_lemma or lemma
    if pos_lookup in {"phrase", "construction"}:
        pos_final = pos_lookup
    else:
        pos_final = _resolve_pos(payload.get("pos")) or pos_lookup or "unknown"
    return str(lemma_final), str(pos_final)


def assemble_meanings_card(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    meanings_payload: dict,
) -> dict:
    """Sama lista glos — bez zdań; examples_pending + related_pending."""
    manifest = get_manifest(profile.learning_lang)
    lemma_final, pos_final = _resolve_lemma_pos(profile, lemma, pos, meanings_payload)
    raw = [m for m in (meanings_payload.get("meanings") or []) if isinstance(m, dict)]
    meanings: list[dict] = []
    for m in raw[:MAX_MEANINGS]:
        gloss = str(m.get("gloss_l1") or "").strip()
        if not gloss:
            continue
        meanings.append(
            {
                "gloss_l1": gloss,
                "synonyms_l1": [],
                "examples": [],
                "usages": [],
            }
        )
    meanings = strip_prepositional_construction_meanings(
        lemma_final, meanings, profile.learning_lang
    )
    ui_hints = {
        "script": manifest.script,
        "rtl": manifest.rtl,
        "inflection_kind": manifest.inflection_kind,
    }
    if inflect_pos_key(pos_final, lemma=lemma_final, learning_lang=profile.learning_lang) == "verb":
        ui_hints["show_conjugation"] = True
    return repair_strings({
        "schema_version": CARD_SCHEMA_VERSION,
        "entry_kind": "lemma",
        "lsp_version": manifest.lsp_version,
        "lemma": lemma_final,
        "language": profile.learning_lang,
        "pos": pos_final,
        "ipa": None,
        "headword_note": None,
        "ui_hints": ui_hints,
        "meanings": meanings,
        "synonyms_l2": [],
        "antonyms_l2": [],
        "word_family_l2": [],
        "associations_l2": [],
        "similar_words": [],
        "inflection": None,
        "conjugation": None,
        "language_specific": {},
        "notes": None,
        "confidence": None,
        "examples_pending": True,
        "related_pending": True,
    })


def _previous_inflection(content: dict) -> dict | None:
    previous = content.get("inflection")
    if not isinstance(previous, dict):
        return None
    previous = dict(previous)
    variants = content.get("inflection_variants")
    if variants:
        previous["inflection_variants"] = variants
    return previous


def _card_meaning_context(content: dict) -> list[str]:
    return [
        gloss
        for meaning in (content.get("meanings") or [])
        if isinstance(meaning, dict)
        if (gloss := str(meaning.get("gloss_l1") or "").strip())
    ]


async def _fetch_inflection_after_meanings(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    meanings_task: asyncio.Task,
    *,
    gloss_hint: str | None,
) -> dict:
    payload = await asyncio.shield(meanings_task)
    card = assemble_meanings_card(profile, lemma, pos, payload)
    context = _card_meaning_context(card)
    if not context and gloss_hint:
        context = [gloss_hint.strip()]
    meaning_kwargs = {"meaning_context": context} if context else {}
    return await fetch_lsp_inflection(
        llm,
        profile,
        str(card.get("lemma") or lemma),
        str(card.get("pos") or pos or "unknown"),
        **meaning_kwargs,
    )


def assemble_study_card(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    study: dict,
) -> dict:
    """vocabulario.card.v1 — pełna nauka (bez powiązanych, similar, odmiany)."""
    manifest = get_manifest(profile.learning_lang)
    lemma_final, pos_final = _resolve_lemma_pos(profile, lemma, pos, study)

    meanings = [m for m in (study.get("meanings") or []) if isinstance(m, dict)]
    _normalize_usages(meanings)
    meanings = strip_prepositional_construction_meanings(
        lemma_final, meanings, profile.learning_lang
    )
    meanings = meanings[:MAX_MEANINGS]

    ui_hints = study.get("ui_hints") if isinstance(study.get("ui_hints"), dict) else {}
    ui_hints = dict(ui_hints)
    ui_hints.setdefault("script", manifest.script)
    ui_hints["rtl"] = manifest.rtl
    ui_hints["inflection_kind"] = manifest.inflection_kind
    if inflect_pos_key(pos_final, lemma=lemma_final, learning_lang=profile.learning_lang) == "verb":
        ui_hints.setdefault("show_conjugation", True)

    return repair_strings({
        "schema_version": CARD_SCHEMA_VERSION,
        "entry_kind": "lemma",
        "lsp_version": manifest.lsp_version,
        "lemma": lemma_final,
        "language": profile.learning_lang,
        "pos": pos_final,
        "ipa": study.get("ipa"),
        "headword_note": normalize_headword_note(study.get("headword_note")),
        "ui_hints": ui_hints,
        "meanings": meanings,
        "synonyms_l2": [],
        "antonyms_l2": [],
        "word_family_l2": [],
        "associations_l2": [],
        "similar_words": [],
        "inflection": None,
        "conjugation": None,
        "language_specific": {},
        "notes": None,
        "confidence": None,
        "related_pending": True,
    })


def merge_study_finish_into_card(card: dict, finished: dict) -> dict:
    """Dokleja IPA/note/examples/usages z finish; zdejmuje examples_pending."""
    out = dict(card)
    if finished.get("ipa") is not None:
        out["ipa"] = finished.get("ipa")
    if "headword_note" in finished:
        out["headword_note"] = normalize_headword_note(finished.get("headword_note"))
    fin_meanings = [m for m in (finished.get("meanings") or []) if isinstance(m, dict)]
    base_meanings = [m for m in (out.get("meanings") or []) if isinstance(m, dict)]
    merged: list[dict] = []
    for i, base in enumerate(base_meanings):
        row = dict(base)
        src = fin_meanings[i] if i < len(fin_meanings) else {}
        if src.get("examples"):
            row["examples"] = src["examples"]
        if src.get("usages") is not None:
            row["usages"] = src["usages"]
        merged.append(row)
    if merged:
        _normalize_usages(merged)
        out["meanings"] = merged
    out.pop("examples_pending", None)
    return repair_strings(out)


def assemble_related_part(
    profile: LanguageProfile,
    lemma_final: str,
    pos_final: str | None,
    related: dict,
) -> dict:
    """Cztery listy powiązanych po normalizacji i filtrach."""
    pos_for_related = (
        (_resolve_pos(pos_final) or pos_final)
        if pos_final and pos_final != "unknown"
        else None
    )
    lang = profile.learning_lang
    synonyms = _normalize_related_words(
        related.get("synonyms_l2"), fallback_pos=pos_for_related, learning_lang=lang
    )
    antonyms = _normalize_related_words(
        related.get("antonyms_l2"), fallback_pos=pos_for_related, learning_lang=lang
    )
    family = _normalize_related_words(
        related.get("word_family_l2"), fallback_pos=None, learning_lang=lang
    )
    family, antonyms = filter_word_family(
        lemma_final, pos_final or "unknown", family, antonyms, lang
    )
    associations = _normalize_related_words(
        related.get("associations_l2"), fallback_pos=None, learning_lang=lang
    )
    associations = filter_associations(
        lemma_final,
        associations,
        synonyms=synonyms,
        antonyms=antonyms,
        family=family,
    )
    return {
        "synonyms_l2": synonyms,
        "antonyms_l2": antonyms,
        "word_family_l2": family,
        "associations_l2": associations,
    }


def assemble_core_card(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    core: dict,
) -> dict:
    """Składa naukę + powiązane (bez related_pending) — kompatybilność testów."""
    card = assemble_study_card(profile, lemma, pos, core)
    part = assemble_related_part(profile, card["lemma"], card.get("pos"), core)
    card.update(part)
    card.pop("related_pending", None)
    if "language_specific" in core:
        card["language_specific"] = core.get("language_specific") or {}
    if "notes" in core:
        card["notes"] = core.get("notes")
    if "confidence" in core:
        card["confidence"] = core.get("confidence")
    return repair_strings(card)


def merge_side_jobs(
    card: dict,
    similar: list[dict] | None,
    inflection: dict | None,
    profile: LanguageProfile,
) -> dict:
    """Dokleja dystraktory i odmianę do karty z rdzenia."""
    merged = dict(card)
    if similar:
        merged["similar_words"] = similar
    inflection = dict(inflection or {})
    if inflection:
        variants = inflection.pop("inflection_variants", None)
        manifest = get_manifest(profile.learning_lang)
        apply_manifest_ui_labels(inflection, manifest, app_lang=profile.app_lang)
        merged["inflection"] = inflection
        merged["conjugation"] = inflection_to_legacy_conjugation(inflection)
        if variants:
            merged["inflection_variants"] = variants
        else:
            merged.pop("inflection_variants", None)
        ui_hints = dict(merged.get("ui_hints") or {})
        if inflection.get("verbs"):
            ui_hints["show_conjugation"] = True
        merged["ui_hints"] = ui_hints
    return repair_strings(merged)


async def _await_task(task: asyncio.Task, default: Any) -> Any:
    try:
        return await task
    except asyncio.CancelledError:
        return default
    except Exception:
        logger.exception("Side-job enrichment failed")
        return default


async def _await_inflection(task: asyncio.Task) -> dict | None:
    """None = błąd albo anulowanie. Słownik, także pusty, = odpowiedź modelu."""
    try:
        result = await task
    except asyncio.CancelledError:
        return None
    except Exception:
        logger.exception("Side-job enrichment failed")
        return None
    return result if isinstance(result, dict) else {}


def inflection_not_applicable(
    content: dict,
    inflection: dict | None,
    *,
    pos: str,
    lemma: str,
    learning_lang: str,
) -> bool:
    """Pusta, poprawna odpowiedź dla zwrotu: odmiana tego hasła nie dotyczy."""
    if inflection is None:
        return False
    bucket = _resolve_pos(pos)
    if bucket not in {"phrase", "construction"}:
        return False
    if inflect_pos_key(pos, lemma=lemma, learning_lang=learning_lang) != "verb":
        return False
    probe = dict(content)
    probe["inflection"] = inflection
    probe["conjugation"] = None
    probe.pop("inflection_status", None)
    return not has_required_inflection(
        probe, pos=pos, lemma=lemma, learning_lang=learning_lang
    )


def _with_inflection_outcome(
    content: dict,
    similar: list[dict] | None,
    inflection: dict | None,
    profile: LanguageProfile,
    *,
    pos: str,
    lemma: str,
) -> dict:
    if _skip_current_inflection(pos, profile.learning_lang):
        merged = merge_side_jobs(content, similar, {}, profile)
        return normalize_inflection_status(
            merged, pos=pos, learning_lang=profile.learning_lang
        )
    check = inflection.get("check") if isinstance(inflection, dict) else None
    if isinstance(check, dict):
        merged = merge_side_jobs(content, similar, inflection, profile)
        if check.get("status") == icheck.NOT_APPLICABLE:
            merged["conjugation"] = None
            merged["inflection_status"] = "not_applicable"
            return merged
        merged.pop("inflection_status", None)
        return merged
    if inflection is not None and inflection_not_applicable(
        content,
        inflection,
        pos=pos,
        lemma=lemma,
        learning_lang=profile.learning_lang,
    ):
        merged = merge_side_jobs(content, similar, {}, profile)
        merged["inflection"] = None
        merged["conjugation"] = None
        merged["inflection_status"] = "not_applicable"
        return merged
    merged = merge_side_jobs(content, similar, inflection or {}, profile)
    return normalize_inflection_status(merged, pos=pos, learning_lang=profile.learning_lang)


def _cancel_if_pending(task: asyncio.Task | None) -> None:
    if task is not None and not task.done():
        task.cancel()


async def _fetch_related_part(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    gloss_hint: str | None,
) -> dict:
    from app.services.related_articles import fill_related_articles_on_core

    related = await llm.enrich_related(profile, lemma, pos, gloss_hint)
    await fill_related_articles_on_core(llm, related, profile.learning_lang)
    return assemble_related_part(profile, lemma, pos, related)


async def finish_side_jobs(
    profile: LanguageProfile,
    content: dict,
    *,
    llm: LLMService | None = None,
) -> dict:
    """Dociąga brakujące powiązane / similar_words / odmianę do karty z nauką."""
    llm = llm or LLMService()
    lemma = str(content.get("lemma") or "")
    pos = str(content.get("pos") or "")
    gloss = None
    meanings = content.get("meanings") or []
    if meanings and isinstance(meanings[0], dict):
        gloss = meanings[0].get("gloss_l1")
    meaning_context = _card_meaning_context(content)
    need_related = bool(content.get("related_pending"))
    need_similar = len(content.get("similar_words") or []) < MIN_SIMILAR_WORDS
    need_inflection = not has_required_inflection(
        content, pos=pos, lemma=lemma, learning_lang=profile.learning_lang
    )

    related_task = (
        asyncio.create_task(
            _fetch_related_part(llm, profile, lemma, pos, gloss_hint=gloss)
        )
        if need_related
        else None
    )
    similar_task = (
        asyncio.create_task(fetch_similar_words(llm, profile, lemma, pos))
        if need_similar
        else None
    )
    inflection_task = (
        asyncio.create_task(
            fetch_lsp_inflection(
                llm,
                profile,
                lemma,
                pos,
                **(
                    {"previous": _previous_inflection(content)}
                    if icheck.check_enabled(profile.learning_lang)
                    or _has_full_ai_grid_guard(profile.learning_lang, pos)
                    else {}
                ),
                **({"meaning_context": meaning_context} if meaning_context else {}),
            )
        )
        if need_inflection
        else None
    )

    out = dict(content)
    if related_task is not None:
        try:
            part = await related_task
        except Exception:
            logger.exception("finish_side_jobs related failed for %r", lemma)
            part = None
        if isinstance(part, dict):
            out.update(part)
            out.pop("related_pending", None)

    similar = (
        await _await_task(similar_task, out.get("similar_words") or [])
        if similar_task
        else (out.get("similar_words") or [])
    )
    if inflection_task is None:
        if _skip_current_inflection(pos, profile.learning_lang):
            return _with_inflection_outcome(
                out, similar, None, profile, pos=pos, lemma=lemma
            )
        existing = out.get("inflection")
        merged = merge_side_jobs(
            out,
            similar,
            existing if isinstance(existing, dict) else {},
            profile,
        )
        return normalize_inflection_status(
            merged, pos=pos, learning_lang=profile.learning_lang
        )
    inflection = await _await_inflection(inflection_task)
    return _with_inflection_outcome(
        out, similar, inflection, profile, pos=pos, lemma=lemma
    )


async def run_lemma_enrichment(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    gloss_hint: str | None = None,
    on_meanings: OnMeanings | None = None,
    on_study: OnStudy | None = None,
    on_related: OnRelated | None = None,
    on_core: OnCore | None = None,
    require_similar: bool = True,
    llm: LLMService | None = None,
) -> dict:
    """meanings ∥ related ∥ similar ∥ odmiana; study_finish po meanings.

    ``on_meanings`` — glosy (`examples_pending`), status bez ``learnable``.
    ``on_study`` (alias ``on_core``) — po finish, treść learnable.
    ``on_related`` — dokleja powiązane po pierwszym zapisie (meanings lub study).
    """
    llm = llm or LLMService()
    on_study = on_study or on_core
    pos_lookup = _resolve_pos(pos) or pos or "unknown"

    meanings_task: asyncio.Task = asyncio.create_task(
        _fetch_meanings(llm, profile, lemma, pos_lookup, gloss_hint=gloss_hint)
    )
    related_task: asyncio.Task | None = asyncio.create_task(
        _fetch_related_part(
            llm, profile, lemma, pos_lookup, gloss_hint=gloss_hint
        )
    )
    similar_task: asyncio.Task | None = asyncio.create_task(
        fetch_similar_words(llm, profile, lemma, pos_lookup)
    )
    inflection_task: asyncio.Task | None = asyncio.create_task(
        _fetch_inflection_after_meanings(
            llm,
            profile,
            lemma,
            pos_lookup,
            meanings_task,
            gloss_hint=gloss_hint,
        )
    )
    finish_task: asyncio.Task | None = None

    card: dict | None = None
    related_part: dict | None = None
    related_done = False
    related_failed = False
    meanings_delivered = False
    study_delivered = False
    lemma_final = lemma
    pos_final = pos_lookup
    meaning_context: list[str] = []
    similar: list | None = None
    inflection: dict | None = None

    pending: set[asyncio.Task] = {
        t
        for t in (meanings_task, related_task, similar_task, inflection_task)
        if t is not None
    }

    def _discard(task: asyncio.Task | None) -> None:
        if task is not None:
            pending.discard(task)

    async def _restart_inflection() -> None:
        nonlocal inflection, inflection_task
        _cancel_if_pending(inflection_task)
        if inflection_task is not None:
            await _await_task(inflection_task, {})
            _discard(inflection_task)
        inflection = None
        meaning_kwargs = {"meaning_context": meaning_context} if meaning_context else {}
        inflection_task = asyncio.create_task(
            fetch_lsp_inflection(
                llm,
                profile,
                lemma_final,
                pos_final,
                **meaning_kwargs,
            )
        )
        pending.add(inflection_task)

    async def _invoke_callback(callback: OnMeanings, payload: dict, name: str) -> None:
        try:
            await callback(payload)
        except (SQLAlchemyError, LifecycleBlocked):
            tasks = {
                task for task in (meanings_task, related_task, similar_task, inflection_task, finish_task)
                if task is not None
            }
            for task in tasks:
                _cancel_if_pending(task)
            await asyncio.gather(*tasks, return_exceptions=True)
            raise
        except Exception:
            logger.exception("%s callback failed for %r", name, lemma_final)

    async def _emit_related() -> None:
        nonlocal card
        if related_part is None or card is None:
            return
        if on_related is not None and meanings_delivered:
            await _invoke_callback(on_related, dict(related_part), "on_related")
            card.update(related_part)
            card.pop("related_pending", None)
        elif not meanings_delivered:
            return
        else:
            card.update(related_part)
            card.pop("related_pending", None)

    while pending:
        done, _ = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
        for task in done:
            pending.discard(task)

            if task is meanings_task:
                try:
                    meanings_payload = task.result()
                except Exception:
                    _cancel_if_pending(related_task)
                    _cancel_if_pending(similar_task)
                    _cancel_if_pending(inflection_task)
                    raise
                card = assemble_meanings_card(
                    profile, lemma, pos_lookup, meanings_payload
                )
                lemma_final = card.get("lemma") or lemma
                pos_final = card.get("pos") or pos_lookup
                meaning_context = _card_meaning_context(card)
                if not meaning_context and gloss_hint:
                    meaning_context = [gloss_hint.strip()]
                if related_part is not None:
                    card.update(related_part)
                    card.pop("related_pending", None)
                if on_meanings is not None:
                    await _invoke_callback(on_meanings, dict(card), "on_meanings")
                meanings_delivered = True

                retry_similar, _ = side_jobs_need_retry(
                    lemma, pos_lookup, lemma_final, pos_final,
                    learning_lang=profile.learning_lang,
                )
                retry_related = retry_similar
                if retry_related and not related_done:
                    _cancel_if_pending(related_task)
                    if related_task is not None:
                        await _await_task(related_task, {})
                        _discard(related_task)
                    related_part = None
                    related_failed = False
                    related_task = asyncio.create_task(
                        _fetch_related_part(
                            llm,
                            profile,
                            lemma_final,
                            pos_final,
                            gloss_hint=gloss_hint,
                        )
                    )
                    pending.add(related_task)
                if retry_similar:
                    _cancel_if_pending(similar_task)
                    if similar_task is not None:
                        await _await_task(similar_task, [])
                        _discard(similar_task)
                    similar = None
                    similar_task = asyncio.create_task(
                        fetch_similar_words(llm, profile, lemma_final, pos_final)
                    )
                    pending.add(similar_task)
                locked = [
                    {"gloss_l1": str(m.get("gloss_l1") or "").strip()}
                    for m in (card.get("meanings") or [])
                    if isinstance(m, dict) and str(m.get("gloss_l1") or "").strip()
                ]
                if not locked:
                    locked = [{"gloss_l1": (gloss_hint or "bedeutung").strip()}]
                finish_task = asyncio.create_task(
                    _fetch_study_finish(
                        llm, profile, lemma_final, pos_final, locked
                    )
                )
                pending.add(finish_task)
                continue

            if finish_task is not None and task is finish_task:
                try:
                    finished = task.result()
                except Exception:
                    _cancel_if_pending(related_task)
                    _cancel_if_pending(similar_task)
                    _cancel_if_pending(inflection_task)
                    raise
                previous_lemma, previous_pos = lemma_final, pos_final
                card = assemble_study_card(profile, lemma, pos_lookup, finished)
                lemma_final = card.get("lemma") or lemma_final
                pos_final = card.get("pos") or pos_final
                meaning_context = _card_meaning_context(card) or meaning_context
                _, retry_inflection = side_jobs_need_retry(
                    previous_lemma, previous_pos, lemma_final, pos_final,
                    learning_lang=profile.learning_lang,
                )
                if related_part is not None:
                    card.update(related_part)
                    card.pop("related_pending", None)
                elif related_failed:
                    card.setdefault("related_pending", True)
                if on_study is not None:
                    await _invoke_callback(on_study, dict(card), "on_study")
                study_delivered = True
                if retry_inflection:
                    await _restart_inflection()
                continue

            if task is related_task:
                related_done = True
                try:
                    related_part = task.result()
                except Exception:
                    logger.exception("enrich_related failed for %r", lemma)
                    related_part = None
                    related_failed = True
                    continue
                if meanings_delivered and related_part is not None:
                    await _emit_related()
                continue

            if task is similar_task:
                similar = await _await_task(task, [])
                continue

            if task is inflection_task:
                inflection = await _await_inflection(task)
                continue

    if card is None or not study_delivered:
        raise RuntimeError("enrich_study_finish did not return a card")

    if related_part is not None and card.get("related_pending"):
        card.update(related_part)
        card.pop("related_pending", None)
    elif related_failed:
        card.setdefault("related_pending", True)

    card = _with_inflection_outcome(
        card,
        similar if similar is not None else [],
        inflection,
        profile,
        pos=str(pos_final or ""),
        lemma=str(lemma_final or ""),
    )

    if require_similar and len(card.get("similar_words") or []) < MIN_SIMILAR_FOR_QUIZ:
        raise ValueError(
            f"AI zwróciło za mało dystraktorów dla „{lemma_final}” "
            f"({len(card.get('similar_words') or [])}/{MIN_SIMILAR_FOR_QUIZ})."
        )
    return card


async def enrich_card_content_lsp(
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    gloss_hint: str | None = None,
) -> dict:
    """Pełna karta w formacie vocabulario.card.v1 dla języka z manifestem LSP."""
    return await run_lemma_enrichment(
        profile, lemma, pos, gloss_hint=gloss_hint, require_similar=True
    )

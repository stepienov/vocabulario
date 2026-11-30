"""Orkiestracja enrichmentu przez LSP (vocabulario.card.v1)."""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app.ai.prompt_cache import pair_cache_key
from app.ai.schemas.similar_words import MIN_SIMILAR_FOR_QUIZ, MIN_SIMILAR_WORDS
from app.core.lemma_keys import canonical_lemma
from app.core.text_repair import repair_strings
from app.db.lifecycle import LifecycleBlocked
from app.lsp.constants import CARD_SCHEMA_VERSION
from app.lsp.lang_utils import articles_for
from app.lsp.prompts import build_inflection_gap_prompt_parts, build_inflection_prompt_parts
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
from app.services.inflection_rules import RuleResult, apply_rules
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


def has_required_inflection(
    content: dict, *, pos: str, lemma: str, learning_lang: str
) -> bool:
    """Odmiana, której LSP chce dla tego POS. Puste klucze to brak, nie sukces."""
    key = inflect_pos_key(pos, lemma=lemma, learning_lang=learning_lang)
    if key is None:
        return True
    inf = content.get("inflection") if isinstance(content.get("inflection"), dict) else {}
    if icheck.check_enabled(learning_lang):
        check = inf.get("check")
        return (
            isinstance(check, dict)
            and check.get("status") in icheck.READY_STATUSES
            and check_identity_matches(check, learning_lang=learning_lang, lemma=lemma, pos=pos)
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
    bucket = _resolve_pos(pos)
    return bucket in {"noun", "adj"} or (
        bucket == "verb" and (learning_lang or "").strip().lower() in {"zh", "vi"}
    )


def normalize_inflection_status(
    content: dict, *, pos: str | None, learning_lang: str
) -> dict:
    if _skip_current_inflection(pos, learning_lang):
        return {**content, "inflection_status": "not_applicable"}
    if _resolve_pos(pos) == "verb" and content.get("inflection_status") == "not_applicable":
        content = dict(content)
        content.pop("inflection_status")
    return content


def inflect_pos_key(pos: str | None, lemma: str = "", learning_lang: str = "") -> str | None:
    bucket = _resolve_pos(pos) or "unknown"
    if _skip_current_inflection(pos, learning_lang):
        return None
    if bucket == "verb":
        return "verb"
    if bucket == "construction":
        return "verb"
    if bucket == "phrase":
        words = (lemma or "").split()
        articles = articles_for(learning_lang)
        if words and words[0].lower().rstrip("'") in articles:
            return None
        return "verb"
    return None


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
) -> dict:
    pos_final = inflect_pos_key(pos, lemma=lemma, learning_lang=profile.learning_lang)
    if pos_final is None:
        return {}
    if icheck.check_enabled(profile.learning_lang):
        return await _fetch_checked_inflection(llm, profile, lemma, pos, previous=previous)
    manifest = get_manifest(profile.learning_lang)
    app_lang = profile.app_lang
    static, dynamic = build_inflection_prompt_parts(
        manifest, lemma=lemma, pos=pos_final, app_lang=app_lang
    )
    prompt = static + "\n" + dynamic if dynamic else static
    cache_key = pair_cache_key("inflect", app_lang, manifest.code)
    raw = await llm.generate_lsp_inflection(
        prompt,
        cache_key=cache_key if dynamic else None,
        prompt_static=static if dynamic else None,
        prompt_dynamic=dynamic or None,
    )
    return validate_inflection(raw, manifest, pos=pos_final)


def _single_field_slots(fields: icheck.VerbFields) -> set[str]:
    """Pola, którym forma slotu odpowiada jednoznacznie (ja/ko: osoby jednego slotu nie)."""
    per_entry: dict[tuple[str, str], list[str]] = {}
    for key, f in fields.fields.items():
        per_entry.setdefault((f.slot, f.tense or f"nf:{f.nf}"), []).append(key)
    return {keys[0] for keys in per_entry.values() if len(keys) == 1}


def _previous_ai_answers(
    previous: dict | None, fields: icheck.VerbFields, identity: dict[str, str]
) -> tuple[dict[str, str], set[str], dict]:
    if not isinstance(previous, dict):
        return {}, set(), {}
    check = previous.get("check")
    if not isinstance(check, dict) or any(check.get(k) != v for k, v in identity.items()):
        return {}, set(), {}
    provenance = previous.get("provenance") if isinstance(previous.get("provenance"), dict) else {}

    def from_ai(key: str) -> bool:
        p = provenance.get(key)
        return isinstance(p, dict) and p.get("source") == icheck.AI_SOURCE

    values = icheck.values_from_verbs(fields, previous.get("verbs"))
    forms = {
        k: str(v).strip()
        for k, v in values.items()
        if k in fields.fields and from_ai(k) and icheck.is_real_form(v)
    }
    absent = {k for k in check.get("absent") or [] if k in fields.fields and from_ai(k)}
    return forms, absent, previous


async def _fetch_checked_inflection(
    llm: LLMService,
    profile: LanguageProfile,
    lemma: str,
    pos: str | None,
    *,
    previous: dict | None,
) -> dict:
    """E-006/F-005: źródło F-004 → kontrola F-002 → AI tylko dla brakujących pól."""
    lang = profile.learning_lang
    manifest = get_manifest(lang)
    category = manifest.inflection_grids.categories["verb"]
    fields = icheck.verb_fields(manifest)
    identity = _check_identity(lang, lemma, pos)
    bucket = identity["pos"]
    slot_map = fields.slot_map()
    values: dict[str, str] = {}
    provenance: dict[str, dict] = {}
    sources: dict[str, dict] = {}
    absent: set[str] = set()

    def result(
        check: icheck.CheckResult,
        status: str,
        *,
        stats: dict[str, int],
        source_error: bool = False,
        ai_error: bool = False,
    ) -> dict:
        return {
            "verbs": icheck.verbs_from_values(fields, values),
            "nouns": None,
            "adjectives": None,
            "periphrases": [],
            "check": {
                **identity,
                "category": "verb",
                "grid_version": manifest.inflection_grids.version,
                "status": status,
                "missing": list(check.missing),
                "absent": list(check.absent),
                "excluded": list(check.excluded),
                "unknown": list(check.unknown),
                "source_error": source_error,
                "ai_error": ai_error,
                **stats,
            },
            "provenance": {k: v for k, v in provenance.items() if k in values or k in absent},
            "sources": sources,
        }

    index = icheck.source_index()
    try:
        if index is None:
            raise SourceUnavailableError("inflection source index not configured")
        mapped = await asyncio.to_thread(lookup_mapped_inflection, index, lang, lemma, "verb")
    except (SourceDataError, SourceUnavailableError) as exc:
        logger.warning("inflection_check source_error lang=%s pos=%s: %s", lang, bucket, type(exc).__name__)
        prev_forms, prev_absent, prev = _previous_ai_answers(previous, fields, identity)
        if prev:
            values.update(
                {
                    k: str(v).strip()
                    for k, v in icheck.values_from_verbs(fields, prev.get("verbs")).items()
                    if k in fields.fields and icheck.is_real_form(v)
                }
            )
            provenance.update(prev.get("provenance") or {})
            sources.update(prev.get("sources") or {})
            absent |= prev_absent
        check = icheck.check_fields(category, slot_map, values, absent=absent)
        icheck.log_outcome(
            language=lang, pos=bucket, before=icheck.SOURCE_ERROR, after=icheck.SOURCE_ERROR,
            source_forms=0, ai_forms=0, requested=0, rejected=0, ai_called=False,
        )
        return result(check, icheck.SOURCE_ERROR, stats={}, source_error=True)

    unambiguous = _single_field_slots(fields) | _person_invariant_fields(lang, fields)
    for key, f in fields.fields.items():
        form = mapped.forms.get(f.slot)
        if form is None or key not in unambiguous or not icheck.is_real_form(form.text):
            continue
        values[key] = form.text.strip()
        first = form.provenance[0]
        provenance[key] = {"source": first.source, "entry": first.entry}
        _add_sources(sources, form.provenance)
    source_forms = len(values)
    try:
        rules = apply_rules(mapped)
    except Exception:
        logger.exception("inflection_rule error lang=%s pos=%s", lang, bucket)
        rules = RuleResult()
    for key, f in fields.fields.items():
        if key in values or key not in unambiguous:
            continue
        rule_form = rules.forms.get(f.slot)
        if rule_form is not None:
            values[key] = rule_form.text
            provenance[key] = {
                "source": "rule",
                "rule": rule_form.rule,
                "inputs": list(rule_form.inputs),
                "input_sources": [
                    {"source": p.source, "entry": p.entry} for p in rule_form.provenance[:8]
                ],
            }
            _add_sources(sources, rule_form.provenance)
        elif f.slot in rules.absent:
            absent.add(key)
            provenance[key] = {"source": "rule", "rule": rules.absent[f.slot], "absent": True}
    rule_forms = len(values) - source_forms
    prev_forms, prev_absent, _ = _previous_ai_answers(previous, fields, identity)
    for key, form in prev_forms.items():
        if key not in values and key not in absent:
            values[key] = form
            provenance[key] = {"source": icheck.AI_SOURCE}
    for key in prev_absent - values.keys() - absent:
        absent.add(key)
        provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}

    before = icheck.check_fields(category, slot_map, values, absent=absent)
    rule_stats = {"rule_forms": rule_forms, "rule_refusals": len(rules.refusals)}
    stats = {
        "source_forms": source_forms,
        "ai_forms": len(values) - source_forms - rule_forms,
        **rule_stats,
    }
    if not before.missing:
        icheck.log_outcome(
            language=lang, pos=bucket, before=before.status, after=before.status,
            source_forms=source_forms, ai_forms=stats["ai_forms"], requested=0, rejected=0,
            ai_called=False, **rule_stats,
        )
        return result(before, _final_status(before, bucket, source_forms + rule_forms), stats=stats)

    requested = list(before.missing)
    labels = [
        (k, " · ".join(x for x in (fields.fields[k].tense_label, fields.fields[k].person_label) if x))
        for k in requested
    ]
    static, dynamic = build_inflection_gap_prompt_parts(
        manifest,
        lemma=lemma,
        pos=inflect_pos_key(pos, lemma=lemma, learning_lang=lang) or "verb",
        app_lang=profile.app_lang,
        known=dict(values),
        requested=labels,
    )
    ai_error = False
    raw: object = None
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
        logger.exception("inflection_check ai_error lang=%s pos=%s", lang, bucket)
        ai_error = True

    wanted = set(requested)
    rejected = 0
    ai_forms = 0
    answer = raw.get("forms") if isinstance(raw, dict) else None
    if isinstance(answer, dict):
        for key, form in answer.items():
            if key not in wanted:
                rejected += 1
            elif form is None:
                absent.add(key)
                provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
            elif icheck.is_real_form(form):
                values[key] = str(form).strip()
                provenance[key] = {"source": icheck.AI_SOURCE}
                ai_forms += 1
            else:
                rejected += 1
    elif raw is not None:
        rejected += 1
    after = icheck.check_fields(category, slot_map, values, absent=absent)
    stats = {
        "source_forms": source_forms,
        "ai_forms": len(values) - source_forms - rule_forms,
        **rule_stats,
        "requested": len(requested),
        "rejected": rejected,
    }
    status = _final_status(after, bucket, source_forms + rule_forms)
    icheck.log_outcome(
        language=lang, pos=bucket, before=before.status, after=status,
        source_forms=source_forms, ai_forms=ai_forms, requested=len(requested),
        rejected=rejected, ai_called=True, **rule_stats,
    )
    return result(after, status, stats=stats, ai_error=ai_error)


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
    inflection = inflection or {}
    if inflection:
        manifest = get_manifest(profile.learning_lang)
        apply_manifest_ui_labels(inflection, manifest, app_lang=profile.app_lang)
        merged["inflection"] = inflection
        merged["conjugation"] = inflection_to_legacy_conjugation(inflection)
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
                    {"previous": content.get("inflection")}
                    if icheck.check_enabled(profile.learning_lang)
                    else {}
                ),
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
        fetch_lsp_inflection(llm, profile, lemma, pos_lookup)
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
        inflection_task = asyncio.create_task(
            fetch_lsp_inflection(llm, profile, lemma_final, pos_final)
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
                if related_part is not None:
                    card.update(related_part)
                    card.pop("related_pending", None)
                if on_meanings is not None:
                    await _invoke_callback(on_meanings, dict(card), "on_meanings")
                meanings_delivered = True

                retry_similar, retry_inflection = side_jobs_need_retry(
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
                if retry_inflection:
                    await _restart_inflection()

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

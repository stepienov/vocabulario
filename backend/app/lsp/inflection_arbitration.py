"""E-006/F-005/T-003+T-004 and F-006: sources first, AI decides the rest.

A complete source grid is a lemma table, not proof that the forms belong to the
card's meanings. Rule-composed forms are not independent evidence.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Mapping

from app.ai.prompt_cache import pair_cache_key
from app.lsp.prompts import (
    build_inflection_gap_prompt_parts,
    build_inflection_sense_prompt_parts,
    build_noun_meaning_profiles_prompt_parts,
    build_slot_inflection_prompt_parts,
)
from app.lsp.registry import get_manifest
from app.lsp.sense_binding import (
    binding_matches,
    build_binding,
    glosses_from_context,
    groups_from_rejections,
    independent_forms,
    parse_mismatches,
    variants_cover,
)
from app.services import inflection_check as icheck
from app.services.inflection_rules import RULESET_VERSION, RuleResult, apply_rules
from app.services.inflection_sources import SourceDataError, SourceUnavailableError

logger = logging.getLogger(__name__)


def _enrich():
    from app.lsp import enrichment as enrich

    return enrich


def _add_sources(sources: dict[str, dict], provenance) -> None:
    for item in provenance:
        sources.setdefault(
            item.source,
            {
                "revision": item.revision,
                "sha256": item.sha256,
                "license": item.license,
                "license_url": item.license_url,
                "url": item.url,
                "attribution": item.attribution,
            },
        )


def _candidates(forms) -> list[str]:
    out: list[str] = []
    for form in forms or []:
        text = getattr(form, "text", None)
        if icheck.is_real_form(text):
            value = str(text).strip()
            if value not in out:
                out.append(value)
    return out


def _shape_invalid(language: str, field, form: object) -> bool:
    if language == "pl" and field is not None and not icheck.polish_adverbial_form_valid(field, form):
        return True
    if language == "ja" and icheck.is_real_form(form) and not icheck.japanese_form_has_reading(form):
        return True
    return False


def _same_dispute(entry: object, dispute: dict) -> bool:
    if not isinstance(entry, dict) or entry.get("source") != icheck.AI_SOURCE:
        return False
    if entry.get("arbitrated") != dispute.get("reason"):
        return False
    return list(entry.get("candidates") or []) == list(dispute.get("candidates") or [])


def _drop_dependent_rules(
    values: dict[str, str],
    absent: set[str],
    provenance: dict[str, dict],
    slot: str,
) -> None:
    for key, entry in list(provenance.items()):
        if not isinstance(entry, dict) or entry.get("source") != "rule":
            continue
        if slot not in (entry.get("inputs") or []):
            continue
        values.pop(key, None)
        absent.discard(key)
        provenance.pop(key, None)


def _apply_rejections(
    values: dict[str, str],
    absent: set[str],
    provenance: dict[str, dict],
    rejected: Mapping[str, str | None],
    fields: icheck.VerbFields | None,
) -> None:
    for key in rejected:
        slot = fields.fields[key].slot if fields is not None and key in fields.fields else key
        _drop_dependent_rules(values, absent, provenance, slot)
    for key, form in rejected.items():
        if form is None:
            values.pop(key, None)
            absent.add(key)
            provenance[key] = {"source": icheck.AI_SOURCE, "absent": True, "arbitrated": "sense_mismatch"}
        else:
            absent.discard(key)
            values[key] = form
            provenance[key] = {"source": icheck.AI_SOURCE, "arbitrated": "sense_mismatch"}


def _copy_table(
    values: Mapping[str, str], absent: set[str], provenance: Mapping[str, dict]
) -> tuple[dict[str, str], set[str], dict[str, dict]]:
    return dict(values), set(absent), {key: dict(entry) for key, entry in provenance.items()}


async def fetch_checked_verb(
    llm,
    profile,
    lemma: str,
    pos: str | None,
    *,
    previous: dict | None,
    meaning_context: list[str] | None,
) -> dict:
    """Source table, then one gap call for missing and disputed fields, then sense binding."""
    enrich = _enrich()
    lang = profile.learning_lang
    manifest = get_manifest(lang)
    category = manifest.inflection_grids.categories["verb"]
    fields = icheck.verb_fields(manifest)
    identity = enrich._check_identity(lang, lemma, pos)
    bucket = identity["pos"]
    values: dict[str, str] = {}
    provenance: dict[str, dict] = {}
    sources: dict[str, dict] = {}
    features = enrich._language_features(lang)
    slot_map = fields.slot_map(features)
    glosses = glosses_from_context(meaning_context)
    absent: set[str] = set()
    disputes: dict[str, dict] = {}
    excluded = set(icheck.check_fields(category, slot_map, {}, features=features).excluded)
    grid_version = manifest.inflection_grids.version

    def payload(
        check: icheck.CheckResult,
        status: str,
        *,
        stats: dict,
        source_error: bool = False,
        ai_error: bool = False,
        sense_error: bool = False,
        binding: dict | None = None,
        variants: list | None = None,
    ) -> dict:
        body = {
            "verbs": icheck.verbs_from_values(fields, values),
            "nouns": None,
            "adjectives": None,
            "periphrases": [],
            "check": {
                **identity,
                "category": "verb",
                "grid_version": grid_version,
                "source_mode": "sources",
                "status": status,
                "missing": list(check.missing),
                "absent": list(check.absent),
                "excluded": list(check.excluded),
                "unresolved": [],
                "unresolved_reasons": {},
                "unknown": list(check.unknown),
                "features": features,
                "source_error": source_error,
                "ai_error": ai_error,
                "sense_error": sense_error,
                **stats,
            },
            "provenance": {
                key: value
                for key, value in provenance.items()
                if key in values or key in absent or key in excluded
            },
            "sources": sources,
        }
        if binding is not None:
            body["check"]["sense_binding"] = binding
            body["check"]["quality_guard"] = enrich._QUALITY_GUARD
            body["check"]["independent_forms"] = {
                key: form for key, form in source_independent.items()
            }
        if variants:
            body["inflection_variants"] = variants
        return body

    index = icheck.source_index()
    try:
        if index is None:
            raise SourceUnavailableError("inflection source index not configured")
        mapped = await asyncio.to_thread(enrich.lookup_mapped_inflection, index, lang, lemma, "verb")
    except (SourceDataError, SourceUnavailableError) as exc:
        logger.warning(
            "inflection_check source_error lang=%s pos=%s: %s", lang, bucket, type(exc).__name__
        )
        _, prev_absent, prev = enrich._previous_ai_answers(previous, fields, identity, grid_version)
        if prev:
            old_values = icheck.values_from_verbs(fields, prev.get("verbs"))
            old_provenance = prev.get("provenance") if isinstance(prev.get("provenance"), dict) else {}
            invalid_previous = {
                key
                for key, form in old_values.items()
                if key in fields.fields
                and (
                    (
                        lang == "ja"
                        and isinstance(old_provenance.get(key), dict)
                        and old_provenance[key].get("source") == icheck.AI_SOURCE
                        and not icheck.japanese_form_has_reading(form)
                    )
                    or (
                        lang == "pl"
                        and not icheck.polish_adverbial_form_valid(fields.fields[key], form)
                    )
                )
            }
            values.update(
                {
                    key: str(form).strip()
                    for key, form in old_values.items()
                    if key in fields.fields
                    and key not in invalid_previous
                    and key not in excluded
                    and icheck.is_real_form(form)
                }
            )
            prev_absent -= excluded
            provenance.update(
                {
                    key: value
                    for key, value in old_provenance.items()
                    if key in values or key in prev_absent
                }
            )
            sources.update(prev.get("sources") or {})
            absent |= prev_absent
        if lang == "ja":
            enrich._restore_japanese_conflicts(fields, values, absent, provenance)
        checked_values = {
            key: form
            for key, form in values.items()
            if lang != "ja" or icheck.japanese_form_has_reading(form)
        }
        check = icheck.check_fields(
            category, slot_map, checked_values, features=features, absent=absent
        )
        icheck.log_outcome(
            language=lang,
            pos=bucket,
            before=icheck.SOURCE_ERROR,
            after=icheck.SOURCE_ERROR,
            source_forms=0,
            ai_forms=0,
            requested=0,
            rejected=0,
            ai_called=False,
        )
        return payload(check, icheck.SOURCE_ERROR, stats={}, source_error=True)

    for key, field in fields.fields.items():
        if key in excluded or field.slot not in mapped.conflicts:
            continue
        disputes[key] = {
            "reason": "source_disagreement",
            "candidates": _candidates(mapped.conflicts.get(field.slot)),
        }
    unambiguous = enrich._single_field_slots(fields) | enrich._person_invariant_fields(lang, fields)
    for key, field in fields.fields.items():
        form = mapped.forms.get(field.slot)
        if (
            key in disputes
            or key in excluded
            or form is None
            or key not in unambiguous
            or not icheck.is_real_form(form.text)
        ):
            continue
        if lang == "pl" and not icheck.polish_adverbial_form_valid(field, form.text):
            disputes[key] = {"reason": "invalid_adverbial_form", "candidates": [form.text.strip()]}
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
    for key, field in fields.fields.items():
        if key in disputes or key in excluded or key in values or key not in unambiguous:
            continue
        rule_form = rules.forms.get(field.slot)
        if rule_form is not None:
            if lang == "pl" and not icheck.polish_adverbial_form_valid(field, rule_form.text):
                disputes[key] = {
                    "reason": "invalid_adverbial_form",
                    "candidates": [rule_form.text.strip()],
                }
                continue
            values[key] = rule_form.text
            provenance[key] = {
                "source": "rule",
                "rule": rule_form.rule,
                "inputs": list(rule_form.inputs),
                "input_sources": [
                    {"source": item.source, "entry": item.entry} for item in rule_form.provenance[:8]
                ],
            }
            _add_sources(sources, rule_form.provenance)
        elif field.slot in rules.absent:
            absent.add(key)
            provenance[key] = {"source": "rule", "rule": rules.absent[field.slot], "absent": True}
    rule_forms = len(values) - source_forms
    source_independent = independent_forms(values, absent, provenance)
    prev_forms, prev_absent, prev = enrich._previous_ai_answers(
        previous, fields, identity, grid_version
    )
    prev_provenance = prev.get("provenance") if isinstance(prev, dict) else {}
    if not isinstance(prev_provenance, dict):
        prev_provenance = {}
    if lang in {"ja", "pl"}:
        invalid_previous = {
            key
            for key, form in prev_forms.items()
            if key not in values
            and key not in absent
            and (
                (lang == "ja" and not icheck.japanese_form_has_reading(form))
                or (lang == "pl" and not icheck.polish_adverbial_form_valid(fields.fields[key], form))
            )
        }
        for key in invalid_previous:
            del prev_forms[key]
    for key in disputes:
        values.pop(key, None)
        absent.discard(key)
        provenance.pop(key, None)
    source_values = {
        key: form
        for key, form in values.items()
        if isinstance(provenance.get(key), dict) and provenance[key].get("source") != icheck.AI_SOURCE
    }
    if lang == "ja" and prev:
        enrich._reuse_japanese_readings(prev, fields, values, provenance)
    if lang == "ja":
        enrich._restore_japanese_conflicts(fields, values, absent, provenance, source_values)
    if enrich._source_exclusively_imperfective(mapped):
        enrich._apply_polish_anterior_rule(values, absent, provenance, imperfective=True)
        disputes.pop(enrich._POLISH_ANTERIOR, None)
    reading_needed = {
        key: form
        for key, form in values.items()
        if lang == "ja" and not icheck.japanese_form_has_reading(form)
    }
    checked_values = {key: form for key, form in values.items() if key not in reading_needed}
    before = icheck.check_fields(category, slot_map, checked_values, features=features, absent=absent)
    rule_stats = {"rule_forms": rule_forms, "rule_refusals": len(rules.refusals)}
    previous_binding = None
    if isinstance(previous, dict) and isinstance(previous.get("check"), dict):
        previous_binding = previous["check"].get("sense_binding")
    if binding_matches(
        previous_binding,
        glosses=glosses,
        independent=source_independent,
        sources=sources,
        grid_version=grid_version,
        ruleset_version=RULESET_VERSION,
    ) and isinstance(previous, dict):
        reused = dict(previous)
        if previous.get("inflection_variants"):
            reused["inflection_variants"] = previous["inflection_variants"]
        if enrich.has_required_inflection(
            {
                "inflection": reused,
                "inflection_variants": reused.get("inflection_variants", []),
                "meanings": [{"gloss_l1": gloss} for gloss in glosses],
            },
            pos=pos, lemma=lemma, learning_lang=lang,
        ):
            icheck.log_outcome(
                language=lang,
                pos=bucket,
                before=before.status,
                after=reused["check"].get("status", before.status),
                source_forms=source_forms,
                ai_forms=0,
                requested=0,
                rejected=0,
                ai_called=False,
                **rule_stats,
            )
            return reused

    reuse_previous_ai = not glosses or binding_matches(
        previous_binding,
        glosses=glosses,
        independent=source_independent,
        sources=sources,
        grid_version=grid_version,
        ruleset_version=RULESET_VERSION,
    )
    if reuse_previous_ai:
        for key, form in prev_forms.items():
            if key in excluded or key in values or key in absent:
                continue
            if key in disputes and not _same_dispute(prev_provenance.get(key), disputes[key]):
                continue
            values[key] = form
            provenance[key] = (
                dict(prev_provenance[key])
                if isinstance(prev_provenance.get(key), dict)
                else {"source": icheck.AI_SOURCE}
            )
            disputes.pop(key, None)
        for key in prev_absent - values.keys() - absent - excluded - set(disputes):
            absent.add(key)
            provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
        if lang == "ja" and prev:
            enrich._reuse_japanese_readings(prev, fields, values, provenance)
            enrich._restore_japanese_conflicts(fields, values, absent, provenance, source_values)
        reading_needed = {
            key: form
            for key, form in values.items()
            if lang == "ja" and not icheck.japanese_form_has_reading(form)
        }
        checked_values = {key: form for key, form in values.items() if key not in reading_needed}
        before = icheck.check_fields(
            category, slot_map, checked_values, features=features, absent=absent
        )

    reading_groups = enrich._japanese_reading_groups(fields, reading_needed)
    requested = [
        key
        for key in list(before.missing) + [key for key in disputes if key not in before.missing]
        if key not in reading_needed or key in reading_groups
    ]
    raw = None
    ai_error = False
    rejected = 0
    ai_forms = 0
    if requested:
        labels = [
            (
                key,
                " · ".join(
                    part
                    for part in (fields.fields[key].tense_label, fields.fields[key].person_label)
                    if part
                ),
            )
            for key in requested
        ]
        static, dynamic = build_inflection_gap_prompt_parts(
            manifest,
            lemma=lemma,
            pos=enrich.inflect_pos_key(pos, lemma=lemma, learning_lang=lang) or "verb",
            app_lang=profile.app_lang,
            known=checked_values,
            requested=labels,
            reading_forms={key: reading_needed[key] for key in reading_groups},
            meaning_context=meaning_context,
            request_aspect=lang in {"pl", "ru"} and "aspect" not in features,
            disputes=disputes,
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
            logger.exception("inflection_check ai_error lang=%s pos=%s", lang, bucket)
            ai_error = True
        rejected, ai_forms, shape_rejected = _consume_gap_answer(
            raw,
            requested=requested,
            reading_groups=reading_groups,
            reading_needed=reading_needed,
            values=values,
            absent=absent,
            provenance=provenance,
            disputes=disputes,
            fields=fields,
            language=lang,
        )
        if shape_rejected and not ai_error:
            retry_labels = [item for item in labels if item[0] in shape_rejected]
            static, dynamic = build_inflection_gap_prompt_parts(
                manifest,
                lemma=lemma,
                pos=enrich.inflect_pos_key(pos, lemma=lemma, learning_lang=lang) or "verb",
                app_lang=profile.app_lang,
                known={key: form for key, form in values.items() if key not in reading_needed},
                requested=retry_labels,
                meaning_context=meaning_context,
                disputes={key: disputes[key] for key in shape_rejected if key in disputes},
            )
            try:
                retried = await llm.generate_lsp_inflection_gaps(
                    prompt_static=static,
                    prompt_dynamic=dynamic,
                    cache_key=pair_cache_key("inflect_gaps", profile.app_lang, manifest.code),
                    requested=sorted(shape_rejected),
                )
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("inflection_check ai_error lang=%s pos=%s", lang, bucket)
                ai_error = True
                retried = None
            extra_rejected, extra_added, _ = _consume_gap_answer(
                retried,
                requested=sorted(shape_rejected),
                reading_groups={
                    key: reading_groups[key] for key in shape_rejected if key in reading_groups
                },
                reading_needed=reading_needed,
                values=values,
                absent=absent,
                provenance=provenance,
                disputes=disputes,
                fields=fields,
                language=lang,
            )
            rejected += extra_rejected
            ai_forms += extra_added
        if lang == "ja":
            enrich._restore_japanese_conflicts(fields, values, absent, provenance, source_values)
        _apply_answered_aspect(raw, language=lang, features=features, fields=fields, values=values, lemma=lemma)
        if lang == "pl" and features.get("aspect") == "imperfective":
            enrich._apply_polish_anterior_rule(values, absent, provenance, imperfective=True)

    slot_map = fields.slot_map(features)
    reading_needed = {
        key: form for key, form in values.items() if lang == "ja" and not icheck.japanese_form_has_reading(form)
    }
    checked_values = {key: form for key, form in values.items() if key not in reading_needed}
    after = icheck.check_fields(category, slot_map, checked_values, features=features, absent=absent)
    binding = None
    variants: list = []
    sense_error = False
    sense_called = False
    if glosses and not ai_error and not after.missing:
        binding, variants, sense_called, sense_error = await _bind_verb_senses(
            llm,
            profile,
            lemma,
            pos,
            manifest=manifest,
            fields=fields,
            category=category,
            values=values,
            absent=absent,
            provenance=provenance,
            sources=sources,
            features=features,
            glosses=glosses,
            source_independent=source_independent,
            disputes=disputes,
            grid_version=grid_version,
        )
        after = icheck.check_fields(
            category, slot_map, values, features=features, absent=absent
        )
    stats = {
        "source_forms": source_forms,
        "ai_forms": len(values) - source_forms - rule_forms,
        **rule_stats,
        "requested": len(requested),
        "rejected": rejected,
    }
    if lang == "ja":
        stats["ai_readings"] = sum(
            item.get("reading_source") == icheck.AI_SOURCE for item in provenance.values()
        )
    status = enrich._final_status(after, bucket, source_forms + rule_forms)
    icheck.log_outcome(
        language=lang,
        pos=bucket,
        before=before.status,
        after=status,
        source_forms=source_forms,
        ai_forms=ai_forms,
        requested=len(requested),
        rejected=rejected,
        ai_called=bool(requested) or sense_called,
        **rule_stats,
    )
    return payload(
        after,
        status,
        stats=stats,
        ai_error=ai_error,
        sense_error=sense_error,
        binding=binding,
        variants=variants,
    )


def _consume_gap_answer(
    raw,
    *,
    requested: list[str],
    reading_groups: dict[str, list[str]],
    reading_needed: dict[str, str],
    values: dict[str, str],
    absent: set[str],
    provenance: dict[str, dict],
    disputes: dict[str, dict],
    fields: icheck.VerbFields,
    language: str,
) -> tuple[int, int, set[str]]:
    rejected = 0
    added = 0
    shape_rejected: set[str] = set()
    answer = raw.get("forms") if isinstance(raw, dict) else None
    if not isinstance(answer, dict):
        return (1 if raw is not None else 0), 0, shape_rejected
    wanted = set(requested)
    for key, form in answer.items():
        if key not in wanted:
            rejected += 1
            continue
        if key in reading_groups:
            reading = icheck.japanese_reading_from_answer(form, reading_needed[key])
            annotated = f"{reading_needed[key]}（{reading}）" if reading else ""
            if not reading or not icheck.japanese_form_has_reading(annotated):
                rejected += 1
                shape_rejected.add(key)
                continue
            for target in reading_groups[key]:
                values[target] = annotated
                provenance[target] = {**provenance.get(target, {}), "reading_source": icheck.AI_SOURCE}
            continue
        if form is None:
            absent.add(key)
            entry = {"source": icheck.AI_SOURCE, "absent": True}
            if key in disputes:
                entry["arbitrated"] = disputes[key]["reason"]
                entry["candidates"] = list(disputes[key].get("candidates") or [])
            provenance[key] = entry
            continue
        field = fields.fields.get(key)
        if icheck.is_real_form(form) and not _shape_invalid(language, field, form):
            values[key] = str(form).strip()
            entry = {"source": icheck.AI_SOURCE}
            if key in disputes:
                entry["arbitrated"] = disputes[key]["reason"]
                entry["candidates"] = list(disputes[key].get("candidates") or [])
            provenance[key] = entry
            added += 1
        else:
            rejected += 1
            if icheck.is_real_form(form):
                shape_rejected.add(key)
    return rejected, added, shape_rejected


def _apply_answered_aspect(raw, *, language: str, features: dict, fields, values, lemma: str) -> None:
    if language not in {"pl", "ru"} or not isinstance(raw, dict):
        return
    supplied = raw.get("features")
    if not isinstance(supplied, dict):
        return
    aspect = supplied.get("aspect")
    if aspect not in {"perfective", "imperfective", "biaspectual"}:
        return
    enrich = _enrich()
    if aspect == "perfective":
        consistent = (
            enrich._russian_perfective_consistent(fields, values)
            if language == "ru"
            else enrich._polish_perfective_consistent(fields, values, lemma)
        )
        tense = "nastoyashchee" if language == "ru" else "czas_terazniejszy"
        present = {key for key, field in fields.fields.items() if field.tense == tense}
        if any(icheck.is_real_form(values.get(key)) for key in present) or not consistent:
            return
        features["aspect"] = "perfective"
        return
    features["aspect"] = aspect


async def _bind_verb_senses(
    llm,
    profile,
    lemma: str,
    pos: str | None,
    *,
    manifest,
    fields: icheck.VerbFields,
    category,
    values: dict[str, str],
    absent: set[str],
    provenance: dict[str, dict],
    sources: dict,
    features: dict,
    glosses: list[str],
    source_independent: dict[str, str | None],
    disputes: dict[str, dict],
    grid_version: int,
) -> tuple[dict | None, list, bool, bool]:
    enrich = _enrich()
    if not source_independent and len(glosses) == 1:
        return (
            enrich._generated_binding(glosses, grid_version, independent=source_independent, sources=sources),
            [],
            False,
            False,
        )
    called = False
    table_forms = {**values, **{key: None for key in absent}}
    static, dynamic = build_inflection_sense_prompt_parts(
        manifest,
        lemma=lemma,
        pos=enrich.inflect_pos_key(pos, lemma=lemma, learning_lang=profile.learning_lang) or "verb",
        app_lang=profile.app_lang,
        independent_forms=table_forms,
        meaning_context=glosses,
        disputes=disputes,
    )
    try:
        sense_raw = await llm.generate_lsp_inflection_sense(
            prompt_static=static,
            prompt_dynamic=dynamic,
            cache_key=pair_cache_key("inflect_sense", profile.app_lang, manifest.code),
        )
        called = True
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("inflection_check sense_error lang=%s", manifest.code)
        return None, [], True, True
    parsed = parse_mismatches(
        sense_raw,
        gloss_count=len(glosses),
        independent_keys=set(table_forms),
    )
    if parsed is None:
        return None, [], called, True
    if not parsed:
        binding = build_binding(
            glosses=glosses,
            groups=[list(range(len(glosses)))],
            independent=source_independent,
            sources=sources,
            grid_version=grid_version,
            ruleset_version=RULESET_VERSION,
            decision="accepted",
        )
        return binding, [], called, False

    groups = groups_from_rejections(len(glosses), parsed)
    snapshot = _copy_table(values, absent, provenance)
    primary = parsed.get(0, {})
    if primary:
        _apply_rejections(values, absent, provenance, primary, fields)
    variants = []
    incomplete: list[tuple[list[int], dict, set, dict]] = []
    if primary and _table_missing(category, fields, values, absent, features):
        incomplete.append((groups[0], values, absent, provenance))
    for group in groups[1:]:
        rejected = parsed.get(group[0], {})
        group_values, group_absent, group_provenance = _copy_table(*snapshot)
        _apply_rejections(group_values, group_absent, group_provenance, rejected, fields)
        if _table_missing(category, fields, group_values, group_absent, features):
            incomplete.append((group, group_values, group_absent, group_provenance))
            continue
        variants.append(
            _verb_variant(group, group_values, group_absent, group_provenance, fields, category, features, manifest)
        )
    if incomplete:
        for group, group_values, group_absent, group_provenance in incomplete:
            success = await _fill_verb_group(
                llm, profile, lemma, pos, manifest, fields, category, features,
                [glosses[index] for index in group],
                group_values, group_absent, group_provenance,
            )
            called = True
            if not success:
                return None, [], called, True
            if 0 not in group:
                variants.append(
                    _verb_variant(group, group_values, group_absent, group_provenance, fields, category, features, manifest)
                )
    variants.sort(key=lambda variant: variant["meanings"][0])
    decision = "split" if len(groups) > 1 else "accepted"
    binding = build_binding(
        glosses=glosses,
        groups=groups,
        independent=source_independent,
        sources=sources,
        grid_version=grid_version,
        ruleset_version=RULESET_VERSION,
        decision=decision,
    )
    if not variants_cover({"inflection_variants": variants}, binding):
        return None, [], called, True
    return binding, variants, called, False


def _table_missing(category, fields: icheck.VerbFields, values, absent, features) -> bool:
    checked = icheck.check_fields(
        category, fields.slot_map(features), values, features=features, absent=absent
    )
    return bool(checked.missing)


def _verb_variant(meanings, values, absent, provenance, fields, category, features, manifest) -> dict:
    checked = icheck.check_fields(
        category, fields.slot_map(features), values, features=features, absent=absent
    )
    return {
        "meanings": list(meanings),
        "inflection": {
            "verbs": icheck.verbs_from_values(fields, values),
            "check": {
                "status": checked.status,
                "missing": list(checked.missing),
                "unresolved": [],
                "absent": list(checked.absent),
                "excluded": list(checked.excluded),
                "features": dict(features),
                "category": "verb",
                "grid_version": manifest.inflection_grids.version,
                "source_mode": "sources",
            },
            "provenance": provenance,
        },
    }


async def _fill_verb_group(
    llm, profile, lemma, pos, manifest, fields, category, features, glosses,
    values, absent, provenance,
) -> bool:
    enrich = _enrich()
    missing = icheck.check_fields(
        category, fields.slot_map(features), values, features=features, absent=absent
    ).missing
    labels = [
        (key, " · ".join(part for part in (
            fields.fields[key].tense_label, fields.fields[key].person_label
        ) if part))
        for key in missing
    ]
    static, dynamic = build_inflection_gap_prompt_parts(
        manifest,
        lemma=lemma,
        pos=enrich.inflect_pos_key(pos, lemma=lemma, learning_lang=profile.learning_lang) or "verb",
        app_lang=profile.app_lang,
        known=values,
        requested=labels,
        meaning_context=glosses,
    )
    try:
        raw = await llm.generate_lsp_inflection_gaps(
            prompt_static=static,
            prompt_dynamic=dynamic,
            cache_key=pair_cache_key("inflect_gaps", profile.app_lang, manifest.code),
            requested=list(missing),
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("inflection_check ai_error lang=%s", manifest.code)
        return False
    _consume_gap_answer(
        raw, requested=list(missing), reading_groups={}, reading_needed={},
        values=values, absent=absent, provenance=provenance, disputes={},
        fields=fields, language=manifest.code,
    )
    return not _table_missing(category, fields, values, absent, features)


def _verbs_to_ai_table(block, fields: icheck.VerbFields):
    if not isinstance(block, dict):
        return None
    raw_values = icheck.values_from_verbs(fields, block)
    values: dict[str, str] = {}
    absent: set[str] = set()
    provenance: dict[str, dict] = {}
    for key in fields.fields:
        if key not in raw_values:
            return None
        form = raw_values[key]
        if form is None:
            absent.add(key)
            provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
        elif icheck.is_real_form(form):
            values[key] = str(form).strip()
            provenance[key] = {"source": icheck.AI_SOURCE}
        else:
            return None
    return values, absent, provenance


async def fetch_slot_inflection(
    llm,
    profile,
    lemma: str,
    pos: str | None,
    category_name: str,
    *,
    previous: dict | None,
    meaning_context: list[str] | None,
) -> dict:
    """Full AI table for a non-verb grid. Sources, when enabled, are applied first."""
    if icheck.check_enabled(profile.learning_lang):
        return await fetch_checked_slots(
            llm,
            profile,
            lemma,
            pos,
            category_name,
            previous=previous,
            meaning_context=meaning_context,
        )
    enrich = _enrich()
    manifest = get_manifest(profile.learning_lang)
    category = manifest.inflection_grids.categories[category_name]
    glosses = glosses_from_context(meaning_context)
    if _reusable_slot(previous, profile, lemma, pos, category_name, manifest, glosses):
        return dict(previous)
    slots = [(slot.key, slot.label) for slot in category.slots]
    static, dynamic = build_slot_inflection_prompt_parts(
        manifest,
        lemma=lemma,
        pos=category_name,
        app_lang=profile.app_lang,
        slots=slots,
        meaning_context=meaning_context,
    )
    try:
        raw = await llm.generate_lsp_inflection(
            static + "\n" + dynamic,
            cache_key=pair_cache_key("inflect", profile.app_lang, manifest.code),
            prompt_static=static,
            prompt_dynamic=dynamic,
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("inflection_check ai_error lang=%s pos=%s", manifest.code, pos)
        failed = _guard_slot(None, manifest, category_name, lemma, pos, glosses, ai_error=True)
        return failed
    guarded = _guard_slot(raw if isinstance(raw, dict) else None, manifest, category_name, lemma, pos, glosses)
    if not isinstance(raw, dict):
        guarded["check"]["ai_error"] = True
    elif (
        len(glosses) > 1
        and not guarded["check"]["sense_error"]
        and not guarded["check"]["missing"]
    ):
        existing_variants = guarded.get("inflection_variants", [])
        previous_features = {index: dict(guarded["check"]["features"]) for index in range(len(glosses))}
        alternatives: dict[str, dict] = {}
        for variant in existing_variants:
            variant_inflection = variant["inflection"]
            for index in variant["meanings"]:
                previous_features[index] = dict(variant_inflection["check"]["features"])
            for key, form in variant_inflection["forms"].items():
                if form != guarded["forms"].get(key):
                    item = alternatives.setdefault(key, {"reason": "generated_variants", "candidates": []})
                    if form not in item["candidates"]:
                        item["candidates"].append(form)
        values = dict(guarded["forms"])
        absent = set(guarded["check"]["absent"])
        provenance = dict(guarded["provenance"])
        features = dict(guarded["check"]["features"])
        binding, variants, sense_error = await _bind_slot_senses(
            llm, profile, lemma, manifest, category_name, glosses,
            values, absent, provenance, {}, features, {}, alternatives,
            source_mode="full_ai", previous_features=previous_features,
        )
        checked = icheck.check_fields(
            category, icheck.category_fields(category), values, features=features, absent=absent
        )
        guarded = _slot_payload(
            enrich._check_identity(manifest.code, lemma, pos),
            category_name, manifest, values, absent, provenance, {}, features,
            checked, checked.status, sense_error=sense_error,
            binding=binding, source_mode="full_ai",
        )
        if variants and not sense_error:
            guarded["inflection_variants"] = variants
    return guarded


def _reusable_slot(previous, profile, lemma, pos, category_name, manifest, glosses) -> bool:
    enrich = _enrich()
    if not isinstance(previous, dict) or not isinstance(previous.get("check"), dict):
        return False
    check = previous["check"]
    return (
        check.get("quality_guard") == enrich._QUALITY_GUARD
        and check.get("source_mode") == "full_ai"
        and check.get("category") == category_name
        and check.get("grid_version") == manifest.inflection_grids.version
        and enrich.check_identity_matches(
            check, learning_lang=profile.learning_lang, lemma=lemma, pos=pos
        )
        and not check.get("missing")
        and not check.get("unresolved")
        and binding_matches(
            check.get("sense_binding"),
            glosses=glosses,
            independent={},
            sources=previous.get("sources") if isinstance(previous.get("sources"), dict) else {},
            grid_version=manifest.inflection_grids.version,
            ruleset_version=RULESET_VERSION,
        )
        and enrich.has_required_inflection(
            {
                "inflection": previous,
                "inflection_variants": previous.get("inflection_variants", []),
                "meanings": [{"gloss_l1": gloss} for gloss in glosses],
            },
            pos=pos, lemma=lemma, learning_lang=profile.learning_lang,
        )
    )


def _guard_slot(raw, manifest, category_name: str, lemma: str, pos, glosses: list[str], ai_error: bool = False) -> dict:
    enrich = _enrich()
    category = manifest.inflection_grids.categories[category_name]
    slot_map = icheck.category_fields(category)
    forms_raw = raw.get("forms") if isinstance(raw, dict) else None
    if not isinstance(forms_raw, dict):
        forms_raw = {}
    values: dict[str, str] = {}
    absent: set[str] = set()
    provenance: dict[str, dict] = {}
    rejected = 0
    for key, form in forms_raw.items():
        if key not in slot_map:
            rejected += 1
            continue
        if form is None:
            absent.add(key)
            provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
        elif icheck.is_real_form(form):
            values[key] = str(form).strip()
            provenance[key] = {"source": icheck.AI_SOURCE}
        else:
            rejected += 1
    features = enrich._language_features(manifest.code)
    supplied = raw.get("features") if isinstance(raw, dict) else None
    feature_error = supplied is not None and not isinstance(supplied, dict)
    if isinstance(supplied, dict):
        for key, value in supplied.items():
            feature = category.features.get(key)
            if key == "gender" and value is None and feature is not None:
                continue
            if feature is not None and isinstance(value, str) and value in feature.values:
                features[key] = value
            else:
                feature_error = True
    if (
        glosses and category_name == "noun" and "gender" in category.features
        and (not isinstance(supplied, dict) or "gender" not in supplied)
    ):
        feature_error = True
    checked = icheck.check_fields(category, slot_map, values, features=features, absent=absent)
    binding = enrich._generated_binding(glosses, manifest.inflection_grids.version)
    variants = _slot_variants(raw, category, slot_map, glosses, manifest, category_name)
    if variants:
        variant_indexes = {index for item in variants for index in item["meanings"]}
        binding = enrich._generated_binding(
            glosses,
            manifest.inflection_grids.version,
            groups=[
                [index for index in range(len(glosses)) if index not in variant_indexes],
                *[item["meanings"] for item in variants],
            ],
        )
    body = {
        "verbs": None,
        "nouns": values if category_name == "noun" else None,
        "adjectives": values if category_name == "adj" else None,
        "forms": values,
        "periphrases": [],
        "check": {
            **enrich._check_identity(manifest.code, lemma, pos),
            "category": category_name,
            "grid_version": manifest.inflection_grids.version,
            "quality_guard": enrich._QUALITY_GUARD,
            "source_mode": "full_ai",
            "sense_binding": binding,
            "status": checked.status,
            "missing": list(checked.missing),
            "absent": list(checked.absent),
            "excluded": list(checked.excluded),
            "unresolved": [],
            "unresolved_reasons": {},
            "unknown": list(checked.unknown),
            "features": features,
            "feature_sources": {key: icheck.AI_SOURCE for key in features},
            "source_error": False,
            "ai_error": ai_error,
            "sense_error": feature_error or variants is None or (
                bool(variants) and not variants_cover({"inflection_variants": variants}, binding)
            ),
            "ai_forms": len(values),
            "rejected": rejected,
        },
        "provenance": provenance,
        "sources": {},
    }
    if variants and not body["check"]["sense_error"]:
        body["inflection_variants"] = variants
    return body


def _slot_variant(meanings, values, absent, provenance, features, checked, manifest, category_name, source_mode):
    return {
        "meanings": list(meanings),
        "inflection": {
            "forms": dict(values),
            "nouns": dict(values) if category_name == "noun" else None,
            "adjectives": dict(values) if category_name == "adj" else None,
            "check": {
                "status": checked.status,
                "missing": list(checked.missing),
                "unresolved": [],
                "absent": list(checked.absent),
                "excluded": list(checked.excluded),
                "features": dict(features),
                "category": category_name,
                "grid_version": manifest.inflection_grids.version,
                "source_mode": source_mode,
            },
            "provenance": provenance,
        },
    }


def _slot_variants(raw, category, slot_map, glosses, manifest, category_name) -> list | None:
    if not isinstance(raw, dict) or "variants" not in raw:
        return []
    if not isinstance(raw["variants"], list):
        return None
    variants = []
    for item in raw["variants"]:
        if not isinstance(item, dict) or not isinstance(item.get("meanings"), list):
            return None
        if not item["meanings"] or any(
            not isinstance(index, int) or isinstance(index, bool) or index <= 0 or index >= len(glosses)
            for index in item["meanings"]
        ):
            return None
        if not isinstance(item.get("forms"), dict):
            return None
        forms = item["forms"]
        values = {}
        absent = set()
        provenance = {}
        for key, form in forms.items():
            if key not in slot_map:
                return None
            if form is None:
                absent.add(key)
                provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
            elif icheck.is_real_form(form):
                values[key] = str(form).strip()
                provenance[key] = {"source": icheck.AI_SOURCE}
            else:
                return None
        raw_features = item.get("features", {})
        if not isinstance(raw_features, dict):
            return None
        if glosses and category_name == "noun" and "gender" in category.features and "gender" not in raw_features:
            return None
        if any(
            key not in category.features or (
                not (key == "gender" and value is None)
                and (not isinstance(value, str) or value not in category.features[key].values)
            )
            for key, value in raw_features.items()
        ):
            return None
        variant_features = {
            **_enrich()._language_features(manifest.code),
            **{key: value for key, value in raw_features.items() if value is not None},
        }
        checked = icheck.check_fields(category, slot_map, values, features=variant_features, absent=absent)
        variants.append(_slot_variant(
            item["meanings"], values, absent, provenance, variant_features,
            checked, manifest, category_name, "full_ai"
        ))
    return variants


async def fetch_checked_slots(
    llm,
    profile,
    lemma: str,
    pos: str | None,
    category_name: str,
    *,
    previous: dict | None,
    meaning_context: list[str] | None,
) -> dict:
    enrich = _enrich()
    lang = profile.learning_lang
    manifest = get_manifest(lang)
    category = manifest.inflection_grids.categories[category_name]
    slot_map = icheck.category_fields(category)
    identity = enrich._check_identity(lang, lemma, pos)
    glosses = glosses_from_context(meaning_context)
    values: dict[str, str] = {}
    provenance: dict[str, dict] = {}
    sources: dict[str, dict] = {}
    absent: set[str] = set()
    disputes: dict[str, dict] = {}
    features: dict[str, str] = enrich._language_features(lang)
    excluded = set(icheck.check_fields(category, slot_map, {}, features=features).excluded)
    index = icheck.source_index()
    try:
        if index is None:
            raise SourceUnavailableError("inflection source index not configured")
        mapped = await asyncio.to_thread(
            enrich.lookup_mapped_inflection, index, lang, lemma, category_name
        )
    except (SourceDataError, SourceUnavailableError):
        logger.warning("inflection_check source_error lang=%s pos=%s", lang, category_name)
        checked = icheck.check_fields(category, slot_map, {}, features=features)
        return _slot_payload(
            identity,
            category_name,
            manifest,
            values,
            absent,
            provenance,
            sources,
            features,
            checked,
            icheck.SOURCE_ERROR,
            source_error=True,
        )
    for key in slot_map:
        if key in mapped.conflicts and key not in excluded:
            disputes[key] = {
                "reason": "source_disagreement",
                "candidates": _candidates(mapped.conflicts.get(key)),
            }
    for key in slot_map:
        form = mapped.forms.get(key)
        if key in disputes or key in excluded or form is None or not icheck.is_real_form(form.text):
            continue
        values[key] = form.text.strip()
        first = form.provenance[0]
        provenance[key] = {"source": first.source, "entry": first.entry}
        _add_sources(sources, form.provenance)
    source_independent = independent_forms(values, absent, provenance)
    for key in disputes:
        values.pop(key, None)
        provenance.pop(key, None)
    checked_before = icheck.check_fields(category, slot_map, values, features=features, absent=absent)
    requested = list(checked_before.missing)
    raw = None
    ai_error = False
    if requested:
        labels = [(key, category.slots[[slot.key for slot in category.slots].index(key)].label if key in slot_map else key) for key in requested]
        static, dynamic = build_inflection_gap_prompt_parts(
            manifest,
            lemma=lemma,
            pos=category_name,
            app_lang=profile.app_lang,
            known=values,
            requested=labels,
            meaning_context=meaning_context,
            disputes=disputes,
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
            logger.exception("inflection_check ai_error lang=%s pos=%s", lang, category_name)
            ai_error = True
        answer = raw.get("forms") if isinstance(raw, dict) else None
        if isinstance(answer, dict):
            for key, form in answer.items():
                if key not in requested:
                    continue
                if form is None:
                    absent.add(key)
                    provenance[key] = {"source": icheck.AI_SOURCE, "absent": True}
                elif icheck.is_real_form(form):
                    values[key] = str(form).strip()
                    provenance[key] = {"source": icheck.AI_SOURCE}
    checked = icheck.check_fields(category, slot_map, values, features=features, absent=absent)
    binding = None
    variants = []
    sense_error = False
    if glosses and not ai_error and not checked.missing:
        gender = category.features.get("gender") if category_name == "noun" else None
        gender_values = list(gender.values) if gender else None
        if source_independent or len(glosses) > 1 or gender_values:
            binding, variants, sense_error = await _bind_slot_senses(
                llm, profile, lemma, manifest, category_name, glosses,
                values, absent, provenance, sources, features, source_independent,
                disputes, source_mode="sources",
            )
            checked = icheck.check_fields(category, slot_map, values, features=features, absent=absent)
        else:
            binding = enrich._generated_binding(glosses, manifest.inflection_grids.version, sources=sources)
    result = _slot_payload(
        identity,
        category_name,
        manifest,
        values,
        absent,
        provenance,
        sources,
        features,
        checked,
        checked.status,
        ai_error=ai_error,
        sense_error=sense_error,
        binding=binding,
        independent=source_independent if binding is not None else None,
        source_mode="sources",
    )
    if variants and not sense_error:
        result["inflection_variants"] = variants
    return result


async def _bind_slot_senses(
    llm, profile, lemma, manifest, category_name, glosses, values, absent,
    provenance, sources, features, source_independent, disputes, *,
    source_mode, previous_features=None,
):
    category = manifest.inflection_grids.categories[category_name]
    slot_map = icheck.category_fields(category)
    gender = category.features.get("gender") if category_name == "noun" else None
    gender_values = list(gender.values) if gender else None
    table_forms = {**values, **{key: None for key in absent}}
    profiles = None
    profile_genders = None
    if gender_values and len(glosses) > 1:
        profile_static, profile_dynamic = build_noun_meaning_profiles_prompt_parts(
            manifest, lemma=lemma, app_lang=profile.app_lang,
            meaning_context=glosses, gender_values=gender_values,
        )
        try:
            profiles = await llm.generate_lsp_noun_meaning_profiles(
                prompt_static=profile_static, prompt_dynamic=profile_dynamic,
                cache_key=pair_cache_key("inflect_profiles", profile.app_lang, manifest.code),
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("inflection_check meaning_profiles_error lang=%s", manifest.code)
            return None, [], True
        profile_genders = _meaning_gender_features(profiles, len(glosses), gender_values)
        if (
            profile_genders is None or profiles.get("uncertain") is not None
            or any(
                key not in item or (
                    item[key] is not None and not icheck.is_real_form(item[key])
                )
                for item in profiles["meaning_features"] for key in ("singular", "plural")
            )
        ):
            logger.warning("inflection_check invalid_meaning_profiles lang=%s", manifest.code)
            return None, [], True
    static, dynamic = build_inflection_sense_prompt_parts(
        manifest, lemma=lemma, pos=category_name, app_lang=profile.app_lang,
        independent_forms=table_forms, meaning_context=glosses,
        gender_values=gender_values, disputes=disputes,
    )
    try:
        raw = await llm.generate_lsp_inflection_sense(
            prompt_static=static, prompt_dynamic=dynamic,
            cache_key=pair_cache_key("inflect_sense", profile.app_lang, manifest.code),
        )
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("inflection_check sense_error lang=%s", manifest.code)
        return None, [], True
    parsed = parse_mismatches(raw, gloss_count=len(glosses), independent_keys=set(table_forms))
    genders = _meaning_gender_features(raw, len(glosses), gender_values)
    if parsed is None or genders is None or (
        profile_genders is not None and genders != profile_genders
    ):
        logger.warning("inflection_check invalid_or_conflicting_sense lang=%s", manifest.code)
        return None, [], True
    meaning_features = {
        index: {**(previous_features or {}).get(index, features), **genders.get(index, {})}
        for index in range(len(glosses))
    }
    groups = groups_from_rejections(len(glosses), parsed, meaning_features)
    snapshot = _copy_table(values, absent, provenance)
    features.clear()
    features.update({key: value for key, value in meaning_features[0].items() if value is not None})
    _apply_rejections(values, absent, provenance, parsed.get(0, {}), None)
    variants = []
    for group in groups[1:]:
        group_values, group_absent, group_provenance = _copy_table(*snapshot)
        group_features = {
            key: value for key, value in meaning_features[group[0]].items() if value is not None
        }
        _apply_rejections(group_values, group_absent, group_provenance, parsed.get(group[0], {}), None)
        group_check = icheck.check_fields(
            category, slot_map, group_values, features=group_features, absent=group_absent
        )
        variants.append(_slot_variant(
            group, group_values, group_absent, group_provenance,
            group_features, group_check, manifest, category_name, source_mode,
        ))
    binding = build_binding(
        glosses=glosses, groups=groups, independent=source_independent, sources=sources,
        grid_version=manifest.inflection_grids.version, ruleset_version=RULESET_VERSION,
        decision="split" if len(groups) > 1 else "accepted",
    )
    return binding, variants, not variants_cover({"inflection_variants": variants}, binding)


def _meaning_gender_features(raw, count: int, allowed: list[str] | None):
    if not allowed:
        return {}
    if not isinstance(raw, dict) or not isinstance(raw.get("meaning_features"), list):
        return None
    result: dict[int, dict[str, str | None]] = {}
    for item in raw["meaning_features"]:
        if not isinstance(item, dict):
            return None
        index, gender = item.get("meaning"), item.get("gender")
        if (
            not isinstance(index, int) or isinstance(index, bool)
            or index < 0 or index >= count or index in result
            or "gender" not in item or (gender is not None and gender not in allowed)
        ):
            return None
        result[index] = {"gender": gender}
    return result if len(result) == count else None


def attach_generated_variants(inflection: dict, raw, *, glosses: list[str], manifest) -> dict:
    """Full-AI variants are complete tables for non-primary groups, or the card is not ready."""
    if not glosses or not isinstance(raw, dict) or not isinstance(inflection.get("check"), dict):
        return inflection
    if "variants" not in raw:
        return inflection
    supplied = raw["variants"]
    if not isinstance(supplied, list):
        inflection["check"]["sense_error"] = True
        return inflection
    if not supplied:
        return inflection
    fields = icheck.verb_fields(manifest)
    category = manifest.inflection_grids.categories["verb"]
    features = inflection["check"].get("features") if isinstance(inflection["check"].get("features"), dict) else {}
    built = []
    for item in supplied:
        if not isinstance(item, dict) or not isinstance(item.get("meanings"), list):
            inflection["check"]["sense_error"] = True
            return inflection
        if any(not isinstance(index, int) or index <= 0 or index >= len(glosses) for index in item["meanings"]):
            inflection["check"]["sense_error"] = True
            return inflection
        table = _verbs_to_ai_table(item.get("verbs"), fields)
        if table is None:
            inflection["check"]["sense_error"] = True
            return inflection
        values, absent, provenance = table
        checked = icheck.check_fields(category, fields.slot_map(features), values, features=features, absent=absent)
        if checked.missing or checked.status not in icheck.READY_STATUSES:
            inflection["check"]["sense_error"] = True
            return inflection
        built.append(
            {
                "meanings": list(item["meanings"]),
                "inflection": {
                    "verbs": icheck.verbs_from_values(fields, values),
                    "check": {
                        "status": checked.status,
                        "missing": [],
                        "unresolved": [],
                        "absent": list(checked.absent),
                        "excluded": list(checked.excluded),
                        "features": dict(features),
                        "category": "verb",
                        "grid_version": manifest.inflection_grids.version,
                        "source_mode": "full_ai",
                    },
                    "provenance": provenance,
                },
            }
        )
    variant_indexes = {index for item in built for index in item["meanings"]}
    groups = [
        [index for index in range(len(glosses)) if index not in variant_indexes],
        *[item["meanings"] for item in built],
    ]
    from app.lsp.sense_binding import cover_ok

    if not cover_ok(groups, len(glosses)):
        inflection["check"]["sense_error"] = True
        return inflection
    inflection["check"]["sense_binding"] = build_binding(
        glosses=glosses,
        groups=groups,
        independent={},
        sources={},
        grid_version=manifest.inflection_grids.version,
        ruleset_version=RULESET_VERSION,
        decision="generated",
    )
    inflection["inflection_variants"] = built
    return inflection


def _slot_payload(
    identity,
    category_name,
    manifest,
    values,
    absent,
    provenance,
    sources,
    features,
    checked,
    status,
    *,
    source_error: bool = False,
    ai_error: bool = False,
    sense_error: bool = False,
    binding: dict | None = None,
    independent: dict | None = None,
    source_mode: str = "sources",
) -> dict:
    enrich = _enrich()
    check = {
        **identity,
        "category": category_name,
        "grid_version": manifest.inflection_grids.version,
        "source_mode": source_mode,
        "status": status,
        "missing": list(checked.missing),
        "absent": list(checked.absent),
        "excluded": list(checked.excluded),
        "unresolved": [],
        "unknown": list(checked.unknown),
        "features": features,
        "source_error": source_error,
        "ai_error": ai_error,
        "sense_error": sense_error,
    }
    if binding is not None:
        check["sense_binding"] = binding
        check["quality_guard"] = enrich._QUALITY_GUARD
        if independent is not None:
            check["independent_forms"] = dict(independent)
    return {
        "verbs": None,
        "nouns": values if category_name == "noun" else None,
        "adjectives": values if category_name == "adj" else None,
        "forms": dict(values),
        "periphrases": [],
        "check": check,
        "provenance": {
            key: value
            for key, value in provenance.items()
            if key in values or key in absent
        },
        "sources": sources,
    }

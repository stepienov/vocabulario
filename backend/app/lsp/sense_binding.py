"""E-006/F-005/T-003+T-004: wiązanie form ze znaczeniami karty.

Forma jest ustalona dla znaczenia tylko wtedy, gdy AI ją do niego przypisało,
reguła złożyła ją wyłącznie z wejść już ustalonych dla tego znaczenia, albo AI
ją wygenerowało dla tego znaczenia. Kompletna tabela lematu tego nie dowodzi.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping, Sequence

QUALITY_GUARD = "arbitration_sense_binding_v1"
SENSE_VERSION = "sense_binding_v1"
PROMPT_VERSION = "inflection_decision_v3"
RULE_SOURCE = "rule"
AI_SOURCE = "ai"


def digest_independent(forms: Mapping[str, str | None]) -> str:
    """Kanoniczny skrót niezależnych form źródła (wartość albo jawny brak)."""
    payload = {
        key: forms[key] for key in sorted(forms) if isinstance(key, str)
    }
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def source_revisions(sources: Mapping[str, object] | None) -> dict[str, str]:
    out: dict[str, str] = {}
    if not isinstance(sources, Mapping):
        return out
    for source_id, meta in sources.items():
        if not isinstance(source_id, str) or not source_id:
            continue
        revision = ""
        if isinstance(meta, Mapping) and meta.get("revision") is not None:
            revision = str(meta.get("revision"))
        out[source_id] = revision
    return dict(sorted(out.items()))


def locked_glosses(meanings: object) -> list[str]:
    if not isinstance(meanings, Sequence) or isinstance(meanings, (str, bytes)):
        return []
    out: list[str] = []
    for item in meanings:
        if not isinstance(item, Mapping):
            continue
        gloss = str(item.get("gloss_l1") or "").strip()
        if gloss:
            out.append(gloss)
    return out


def glosses_from_context(meaning_context: Sequence[str] | None) -> list[str]:
    return [gloss.strip() for gloss in (meaning_context or []) if str(gloss).strip()]


def independent_forms(
    values: Mapping[str, str],
    absent: set[str],
    provenance: Mapping[str, object],
) -> dict[str, str | None]:
    """Formy zmapowane ze źródła, nie złożone regułą i nie wygenerowane przez AI."""
    out: dict[str, str | None] = {}
    for key, entry in provenance.items():
        if not isinstance(key, str) or not isinstance(entry, Mapping):
            continue
        source = entry.get("source")
        if source in {RULE_SOURCE, AI_SOURCE} or not isinstance(source, str) or not source:
            continue
        if key in values:
            out[key] = values[key]
        elif key in absent and entry.get("absent") is True:
            out[key] = None
    return out


def cover_ok(groups: object, count: int) -> bool:
    if not isinstance(groups, list):
        return False
    if count == 0:
        return groups == []
    seen: list[int] = []
    for group in groups:
        if not isinstance(group, list) or not group:
            return False
        if any(not isinstance(index, int) or isinstance(index, bool) for index in group):
            return False
        if group != sorted(group):
            return False
        seen.extend(group)
    if sorted(seen) != list(range(count)):
        return False
    return groups == sorted(groups, key=lambda group: group[0])


def groups_from_rejections(
    count: int, rejected: Mapping[int, Mapping[str, str | None]],
    features: Mapping[int, Mapping[str, str | None]] | None = None,
) -> list[list[int]]:
    """Grupuj tylko znaczenia z identycznymi poprawkami do tabeli bazowej."""
    if count <= 0:
        return []
    buckets: dict[tuple[frozenset, frozenset], list[int]] = {}
    for index in range(count):
        signature = (
            frozenset(rejected.get(index, {}).items()),
            frozenset((features or {}).get(index, {}).items()),
        )
        buckets.setdefault(signature, []).append(index)
    primary = (
        frozenset(rejected.get(0, {}).items()),
        frozenset((features or {}).get(0, {}).items()),
    )
    groups = [buckets.pop(primary)]
    rest = sorted(buckets.values(), key=lambda indexes: indexes[0])
    groups.extend(rest)
    return groups


def parse_mismatches(
    raw: object,
    *,
    gloss_count: int,
    independent_keys: set[str],
) -> dict[int, dict[str, str | None]] | None:
    """None = niepełna odpowiedź. Pusty słownik = każda forma należy do każdego znaczenia.

    ``{}`` i ``{"mismatches": []}`` są przyjęciem. Klucz spoza niezależnych form,
    indeks spoza karty albo brak decyzji dla wymienionego pola unieważnia wiązanie.
    """
    if raw is None:
        return {} if gloss_count == 0 else None
    if not isinstance(raw, dict):
        return None
    payload = raw.get("sense") if "sense" in raw else raw
    if payload is None:
        return None
    if not isinstance(payload, dict):
        return None
    if not payload:
        return {}
    if payload.get("uncertain") is not None:
        return None
    if "mismatches" not in payload:
        return None
    mismatches = payload.get("mismatches", [])
    if mismatches is None:
        return None
    if not isinstance(mismatches, list):
        return None
    parsed: dict[int, dict[str, str | None]] = {}
    seen: set[int] = set()
    for item in mismatches:
        if not isinstance(item, dict):
            return None
        index = item.get("meaning")
        if not isinstance(index, int) or isinstance(index, bool) or index < 0 or index >= gloss_count:
            return None
        if index in seen:
            return None
        seen.add(index)
        reject = item.get("reject")
        forms = item.get("forms") if isinstance(item.get("forms"), dict) else {}
        if not isinstance(reject, list) or not reject or any(not isinstance(key, str) for key in reject):
            return None
        if set(forms) != set(reject):
            return None
        decision: dict[str, str | None] = {}
        for key in reject:
            if not isinstance(key, str) or key not in independent_keys or key in decision:
                return None
            if key not in forms:
                return None
            value = forms[key]
            if value is None:
                decision[key] = None
            elif isinstance(value, str) and value.strip():
                decision[key] = value.strip()
            else:
                return None
        parsed[index] = decision
    return parsed


def build_binding(
    *,
    glosses: Sequence[str],
    groups: Sequence[Sequence[int]],
    independent: Mapping[str, str | None],
    sources: Mapping[str, object] | None,
    grid_version: int,
    ruleset_version: str,
    decision: str,
    quality_guard: str = QUALITY_GUARD,
) -> dict:
    return {
        "version": SENSE_VERSION,
        "groups": [list(group) for group in groups],
        "glosses": list(glosses),
        "independent_forms_sha256": digest_independent(independent),
        "source_revisions": source_revisions(sources),
        "grid_version": grid_version,
        "ruleset_version": ruleset_version,
        "prompt_version": PROMPT_VERSION,
        "decision": decision,
        "quality_guard": quality_guard,
    }


def binding_matches(
    binding: object,
    *,
    glosses: Sequence[str],
    independent: Mapping[str, str | None],
    sources: Mapping[str, object] | None,
    grid_version: int,
    ruleset_version: str,
    quality_guard: str = QUALITY_GUARD,
) -> bool:
    if not isinstance(binding, dict):
        return False
    if binding.get("version") != SENSE_VERSION:
        return False
    if binding.get("glosses") != list(glosses):
        return False
    if binding.get("independent_forms_sha256") != digest_independent(independent):
        return False
    if binding.get("source_revisions") != source_revisions(sources):
        return False
    if binding.get("grid_version") != grid_version:
        return False
    if binding.get("ruleset_version") != ruleset_version:
        return False
    if binding.get("prompt_version") != PROMPT_VERSION:
        return False
    if binding.get("quality_guard") != quality_guard:
        return False
    decision = binding.get("decision")
    if decision not in {"accepted", "split", "generated"}:
        return False
    groups = binding.get("groups")
    if not cover_ok(groups, len(glosses)):
        return False
    if glosses and 0 not in groups[0]:
        return False
    if decision == "accepted" and len(groups) != (1 if glosses else 0):
        return False
    if decision == "split" and len(groups) < 2:
        return False
    return True


def variants_cover(content: Mapping[str, object], binding: Mapping[str, object]) -> bool:
    groups = binding.get("groups")
    if not isinstance(groups, list):
        return False
    expected = groups[1:]
    variants = content.get("inflection_variants") or []
    if not expected:
        return not variants
    if not isinstance(variants, list) or len(variants) != len(expected):
        return False
    for variant, meanings in zip(variants, expected):
        if not isinstance(variant, dict) or variant.get("meanings") != meanings:
            return False
        inflection = variant.get("inflection")
        if not isinstance(inflection, dict):
            return False
        check = inflection.get("check")
        if not isinstance(check, dict):
            return False
        if check.get("missing") or check.get("unresolved"):
            return False
        if check.get("source_error") or check.get("ai_error"):
            return False
        if check.get("status") not in {"complete", "not_applicable"}:
            return False
        if "sense_binding" in check:
            return False
    return True

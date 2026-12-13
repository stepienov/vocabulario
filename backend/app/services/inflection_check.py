"""E-006/F-005: kontrola odmiany względem siatek F-002 i uzupełnianie tylko braków."""

from __future__ import annotations

import logging
import re
import unicodedata
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from app.ai.conjugation import _PLACEHOLDER_FORMS
from app.core.config import get_settings
from app.lsp.models import InflectionCategory, LanguageManifest

logger = logging.getLogger(__name__)

COMPLETE = "complete"
PARTIAL = "partial"
MISSING = "missing"
NOT_APPLICABLE = "not_applicable"
SOURCE_ERROR = "source_error"
READY_STATUSES = frozenset({COMPLETE, NOT_APPLICABLE})
AI_SOURCE = "ai"
MAX_FORM_CHARS = 80


@dataclass(frozen=True)
class CheckResult:
    status: str
    missing: tuple[str, ...] = ()
    absent: tuple[str, ...] = ()
    excluded: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    filled: tuple[str, ...] = ()


@dataclass(frozen=True)
class VerbField:
    key: str
    slot: str
    tense: str | None
    person: str | None
    nf: str | None
    tense_label: str
    person_label: str
    imperfective_slot: str | None = None


@dataclass
class VerbFields:
    fields: dict[str, VerbField] = field(default_factory=dict)

    def slot_map(self, features: Mapping[str, str] | None = None) -> dict[str, str]:
        imperfective = (features or {}).get("aspect") == "imperfective"
        return {
            key: f.imperfective_slot if imperfective and f.imperfective_slot else f.slot
            for key, f in self.fields.items()
        }


def grid_key(text: str) -> str:
    """Ta sama normalizacja co audyt slotów w scripts/lsp_sync.py."""
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return text if text and text[0].isalpha() else "p_" + text


def enabled_languages() -> frozenset[str]:
    raw = get_settings().inflection_check_langs or ""
    return frozenset(c.strip().lower() for c in raw.split(",") if c.strip())


def check_enabled(learning_lang: str | None) -> bool:
    return (learning_lang or "").strip().lower() in enabled_languages()


def source_index() -> Path | None:
    raw = (get_settings().inflection_source_index or "").strip()
    return Path(raw) if raw else None


def is_real_form(value: object) -> bool:
    if not isinstance(value, str):
        return False
    text = value.strip()
    return (
        bool(text)
        and text.lower() not in _PLACEHOLDER_FORMS
        and len(text) <= MAX_FORM_CHARS
        and "\n" not in text
    )


def polish_adverbial_form_valid(field: VerbField, value: object) -> bool:
    endings = {
        "imieslow_przeszly": r"(?:wszy|łszy)",
        "imieslow_przyszly": "ąc",
    }
    ending = endings.get(field.nf)
    if ending is None:
        return True
    if not is_real_form(value):
        return False
    pattern = rf"(?:nie\s+)?[a-ząćęłńóśźż]+{ending}(?:\s+się)?"
    return all(
        re.fullmatch(pattern, form.strip(), re.IGNORECASE) is not None
        for form in re.split(r"[/;,]", unicodedata.normalize("NFC", str(value)))
    )


def is_japanese_kana(value: object) -> bool:
    if not is_real_form(value):
        return False
    names = [unicodedata.name(char, "") for char in str(value).strip() if char not in " ・･　"]
    return bool(names) and any(
        name.startswith(("HIRAGANA LETTER", "KATAKANA LETTER", "HALFWIDTH KATAKANA LETTER"))
        for name in names
    ) and all("HIRAGANA" in name or "KATAKANA" in name for name in names)


def _fold_kana(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    return "".join(
        chr(ord(char) - 0x60) if "\u30a1" <= char <= "\u30f6" else char
        for char in normalized
        if char not in " ・･　"
    )


def _kana_matches_surface(reading: str, surface: str) -> bool:
    # Okurigana remains audible even when the reading uses the other kana script.
    tail: list[str] = []
    for char in reversed(unicodedata.normalize("NFKC", surface)):
        name = unicodedata.name(char, "")
        if "HIRAGANA" not in name and "KATAKANA" not in name:
            break
        tail.append(char)
    if not tail:
        return True
    suffix = _fold_kana("".join(reversed(tail)))
    normalized_reading = _fold_kana(reading)
    if not normalized_reading.endswith(suffix):
        return False
    has_kanji = any(
        "CJK" in unicodedata.name(char, "") and "IDEOGRAPH" in unicodedata.name(char, "")
        for char in surface
    )
    return not has_kanji or len(normalized_reading) > len(suffix)


def japanese_form_has_reading(value: object) -> bool:
    if is_japanese_kana(value):
        return True
    if not is_real_form(value):
        return False
    match = re.fullmatch(r"([^()（）]+?)(?:（([^（）]+)）|\(([^()]+)\))", str(value).strip())
    if not match or not is_japanese_kana(match.group(2) or match.group(3)):
        return False
    names = (unicodedata.name(char, "") for char in match.group(1))
    japanese_surface = any(
        "HIRAGANA LETTER" in name
        or "KATAKANA LETTER" in name
        or ("CJK" in name and "IDEOGRAPH" in name)
        for name in names
    )
    return japanese_surface and _kana_matches_surface(match.group(2) or match.group(3), match.group(1))


def japanese_needs_reading(value: str) -> bool:
    return any(
        "CJK" in unicodedata.name(char, "") and "IDEOGRAPH" in unicodedata.name(char, "")
        for char in value
    ) and not japanese_form_has_reading(value)


def japanese_reading_from_answer(value: object, surface: str) -> str | None:
    if is_japanese_kana(value):
        reading = str(value).strip()
        return reading if _kana_matches_surface(reading, surface) else None
    if not is_real_form(value):
        return None
    text = str(value).strip()
    if not text.startswith(surface):
        return None
    suffix = text[len(surface):].strip()
    if len(suffix) < 3 or (suffix[0], suffix[-1]) not in {("（", "）"), ("(", ")")}:
        return None
    reading = suffix[1:-1].strip()
    return reading if is_japanese_kana(reading) and _kana_matches_surface(reading, surface) else None


def japanese_conflicting_fields(
    fields: VerbFields, values: Mapping[str, object], absent: Iterable[str] = ()
) -> set[str]:
    groups: dict[str, list[str]] = {}
    for key, spec in fields.fields.items():
        groups.setdefault(spec.slot, []).append(key)
    absent_keys = set(absent)
    conflicts: set[str] = set()

    def signature(value: object) -> tuple[str, str | None]:
        text = unicodedata.normalize("NFKC", str(value).strip())
        if is_japanese_kana(text):
            kana = _fold_kana(text)
            return kana, kana
        match = re.fullmatch(r"([^()]+)\(([^()]+)\)", text)
        if match and japanese_form_has_reading(text):
            return match.group(1).strip(), _fold_kana(match.group(2))
        return text, None

    for keys in groups.values():
        if len(keys) < 2:
            continue
        forms = [signature(values[key]) for key in keys if is_real_form(values.get(key))]
        different = any(
            (left[0] != right[0] and (left[1] is None or left[1] != right[1]))
            or (left[0] == right[0] and left[1] is not None and right[1] is not None and left[1] != right[1])
            for index, left in enumerate(forms)
            for right in forms[index + 1:]
        )
        if different or (forms and absent_keys.intersection(keys)):
            conflicts.update(keys)
    return conflicts


def check_fields(
    category: InflectionCategory,
    fields: Mapping[str, str],
    values: Mapping[str, object],
    *,
    features: Mapping[str, str] | None = None,
    absent: Iterable[str] = (),
) -> CheckResult:
    """Ocena pól (adres → slot siatki). Nieznana cecha nie wyklucza slotu."""
    features = dict(features or {})
    absent_set = set(absent)
    unknown = tuple(sorted(k for k in values if k not in fields))
    paradigm = category.features.get("paradigm")
    if category.state == "invariant" or (
        paradigm is not None and features.get("paradigm") == "invariant"
    ):
        return CheckResult(NOT_APPLICABLE, unknown=unknown)
    slots = {slot.key: slot for slot in category.slots}
    applicability_features = features
    if features.get("aspect") == "biaspectual":
        applicability_features = {key: value for key, value in features.items() if key != "aspect"}
    missing: list[str] = []
    declared: list[str] = []
    excluded: list[str] = []
    filled: list[str] = []
    for key, slot_key in fields.items():
        if category.slot_applicability(slots[slot_key], applicability_features) is False:
            excluded.append(key)
        elif is_real_form(values.get(key)):
            filled.append(key)
        elif key in absent_set:
            declared.append(key)
        else:
            missing.append(key)
    if missing:
        status = PARTIAL if filled or declared else MISSING
    elif filled:
        status = COMPLETE
    else:
        status = MISSING
    return CheckResult(
        status,
        missing=tuple(missing),
        absent=tuple(declared),
        excluded=tuple(excluded),
        unknown=unknown,
        filled=tuple(filled),
    )


def category_fields(category: InflectionCategory) -> dict[str, str]:
    """Pola ogólnej siatki: każdy slot jest własnym polem."""
    return {slot.key: slot.key for slot in category.slots}


def verb_fields(manifest: LanguageManifest) -> VerbFields:
    """Adresy karty (tenses/<czas>/<osoba>, non_finite/<klucz>) → sloty catalog_*."""
    out = VerbFields()
    grids = manifest.inflection_grids
    spec = manifest.verbs
    if grids is None or spec is None or grids.categories["verb"].state == "invariant":
        return out
    slots = {slot.key for slot in grids.categories["verb"].slots}
    no_person_axis = manifest.code in {"ja", "ko"}

    def add(f: VerbField) -> None:
        if f.slot in slots:
            out.fields[f.key] = f

    for item in spec.tenses:
        prefix = "catalog_" + grid_key(item.key)
        grid = spec.person_grids.get(item.person_grid or "")
        if grid is None:
            continue
        for person in grid.keys:
            slot = prefix if no_person_axis else f"{prefix}_p_{grid_key(person)}"
            imperfective_slot = None
            if (manifest.code, item.key) in {("pl", "czas_przyszly"), ("ru", "budushchee")}:
                alternative = f"future_analytic_p_{grid_key(person)}"
                if alternative in slots:
                    imperfective_slot = alternative
            if manifest.code == "ar" and slot not in slots:
                doubled = f"{prefix}_p_p_{grid_key(person)}"
                if doubled in slots:
                    slot = doubled
            add(
                VerbField(
                    key=f"tenses/{item.key}/{person}",
                    slot=slot,
                    tense=item.key,
                    person=person,
                    nf=None,
                    tense_label=item.label_l2,
                    person_label=grid.labels.get(person, person),
                    imperfective_slot=imperfective_slot,
                )
            )
            if manifest.code == "ar" and person == "3du":
                for suffix in ("m", "f"):
                    add(
                        VerbField(
                            key=f"tenses/{item.key}/3du_{suffix}",
                            slot=f"{prefix}_p_3du_{suffix}",
                            tense=item.key,
                            person=f"3du_{suffix}",
                            nf=None,
                            tense_label=item.label_l2,
                            person_label=grid.labels.get(person, person),
                        )
                    )
    for item in spec.non_finite:
        add(
            VerbField(
                key=f"non_finite/{item.key}",
                slot="catalog_" + grid_key(item.key),
                tense=None,
                person=None,
                nf=item.key,
                tense_label=item.label_l2,
                person_label="",
            )
        )
    return out


def values_from_verbs(fields: VerbFields, verbs: Mapping | None) -> dict[str, object]:
    """Wartości z bloku verbs; klucze spoza siatki wracają jako nieznane."""
    values: dict[str, object] = {}
    if not isinstance(verbs, Mapping):
        return values
    tenses = verbs.get("tenses")
    if isinstance(tenses, Mapping):
        for tense, forms in tenses.items():
            if isinstance(forms, Mapping):
                for person, form in forms.items():
                    values[f"tenses/{tense}/{person}"] = form
    nf = verbs.get("non_finite")
    if isinstance(nf, Mapping):
        for key, form in nf.items():
            values[f"non_finite/{key}"] = form
    return values


def verbs_from_values(fields: VerbFields, values: Mapping[str, str]) -> dict | None:
    tenses: dict[str, dict[str, str]] = {}
    non_finite: dict[str, str] = {}
    for key, f in fields.fields.items():
        form = values.get(key)
        if not is_real_form(form):
            continue
        text = str(form).strip()
        if f.nf is not None:
            non_finite[f.nf] = text
        else:
            tenses.setdefault(str(f.tense), {})[str(f.person)] = text
    if not tenses and not non_finite:
        return None
    return {"tenses": tenses, "non_finite": non_finite, "ui_meta": {}}


def log_outcome(
    *,
    language: str,
    pos: str,
    before: str,
    after: str,
    source_forms: int,
    ai_forms: int,
    requested: int,
    rejected: int,
    ai_called: bool,
    rule_forms: int = 0,
    rule_refusals: int = 0,
) -> None:
    logger.info(
        "inflection_check lang=%s pos=%s before=%s after=%s source_forms=%d ai_forms=%d "
        "requested=%d rejected=%d ai_called=%s rule_forms=%d rule_refusals=%d",
        language,
        pos,
        before,
        after,
        source_forms,
        ai_forms,
        requested,
        rejected,
        ai_called,
        rule_forms,
        rule_refusals,
    )

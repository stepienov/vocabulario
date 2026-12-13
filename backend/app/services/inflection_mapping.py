"""Qualified offline forms mapped to LSP slots, without card or LLM side effects."""

from __future__ import annotations

import logging
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TypedDict

from app.lsp.constants import SUPPORTED_L2_LANGS, normalize_l2_code
from app.lsp.models import InflectionCategory
from app.lsp.registry import get_manifest
from app.services.inflection_sources import (
    SOURCES,
    SourceDataError,
    SourceEntry,
    SourceLookup,
    SourceUnavailableError,
    lookup_source,
    normalize_lemma,
)

logger = logging.getLogger(__name__)
POSITIONS = ("verb", "noun", "adj", "adv", "pron", "det", "num")

# F-003/T-004 qualifies these exact artifacts; legacy EN/PT imports are not approvals.
QUALIFIED_SOURCES = {
    "en": ("morphynet-eng",),
    "de": ("german-nouns", "morphynet-deu"),
    "es": ("unimorph-spa", "unimorph-spa-seg1", "unimorph-spa-seg2"),
    "fr": ("morphynet-fra",),
    "it": ("morphit-ud",),
    "ja": ("unimorph-jpn",),
    "pl": ("polimorf",),
}
SOURCE_POS = {
    "german-nouns": frozenset({"noun"}),
    "morphynet-eng": frozenset({"verb", "noun", "adj"}),
    "morphynet-deu": frozenset({"verb", "noun", "adj"}),
    "morphynet-fra": frozenset({"verb", "noun", "adj"}),
    "unimorph-spa": frozenset({"verb", "noun", "adj"}),
    "unimorph-spa-seg1": frozenset({"verb", "noun", "adj"}),
    "unimorph-spa-seg2": frozenset({"verb", "noun", "adj"}),
    "unimorph-jpn": frozenset({"verb"}),
    "polimorf": frozenset({"verb", "noun", "adj", "adv", "pron", "num"}),
    "morphit-ud": frozenset(POSITIONS),
}


@dataclass(frozen=True)
class Provenance:
    source: str
    revision: str
    sha256: str
    license: str
    url: str
    attribution: str
    license_url: str
    entry: str
    rule: str = "tag_mapping"


@dataclass
class MappedForm:
    text: str
    provenance: list[Provenance]
    applicability: bool | None


@dataclass(frozen=True)
class MappingIssue:
    source: str
    entry: str
    reason: str
    detail: str


@dataclass
class MappedInflection:
    language: str
    lemma: str
    pos: str
    grid_version: int
    category_state: str
    forms: dict[str, MappedForm] = field(default_factory=dict)
    conflicts: dict[str, list[MappedForm]] = field(default_factory=dict)
    issues: list[MappingIssue] = field(default_factory=list)
    unavailable_slots: list[str] = field(default_factory=list)
    source_ids: tuple[str, ...] = ()
    # Source evidence that is not a card slot but feeds T-005 rules (e.g. pl agl stem, aspect).
    inputs: dict[str, list[MappedForm]] = field(default_factory=dict)


class CoverageInfo(TypedDict):
    state: str
    sources: tuple[str, ...]
    slots: tuple[str, ...]
    supported_slots: tuple[str, ...]
    limitation: str


def _category(language: str, pos: str) -> InflectionCategory:
    if language not in SUPPORTED_L2_LANGS or pos not in POSITIONS:
        logger.error("Invalid inflection mapping identity: language=%s pos=%s", language, pos)
        raise SourceDataError("unsupported mapping language or POS")
    grids = get_manifest(language).inflection_grids
    if grids is None:
        logger.error("Inflection grid unavailable: %s", language)
        raise SourceUnavailableError(f"inflection grid unavailable: {language}")
    return grids.categories[pos]


def mapping_coverage() -> dict[str, dict[str, CoverageInfo]]:
    """Return all 16 x 7 combinations; sources are not a completeness guarantee."""
    return {
        language: {
            pos: {
                "state": _category(language, pos).state,
                "sources": tuple(
                    source
                    for source in QUALIFIED_SOURCES.get(language, ())
                    if pos in SOURCE_POS[source]
                ),
                "slots": tuple(slot.key for slot in _category(language, pos).slots),
                "supported_slots": tuple(
                    slot.key
                    for slot in _category(language, pos).slots
                    if any(pos in SOURCE_POS[s] for s in QUALIFIED_SOURCES.get(language, ()))
                    and _supported_slot(language, pos, slot.axes)
                    and not (slot.kind == "construction" and "degree" in slot.axes)
                ),
                "limitation": (
                    "unverified_regional_variant"
                    if language in {"pt-br", "pt-pt"}
                    else "invariant"
                    if _category(language, pos).state == "invariant"
                    else "only_explicit_tags_and_verified_rules"
                    if any(pos in SOURCE_POS[s] for s in QUALIFIED_SOURCES.get(language, ()))
                    else "no_selected_source"
                ),
            }
            for pos in POSITIONS
        }
        for language in sorted(SUPPORTED_L2_LANGS)
    }


def _supported_slot(language: str, pos: str, axes: Mapping[str, str]) -> bool:
    if pos == "verb":
        if language == "pl" and axes.get("form") == "czas_przeszly":
            return axes.get("person") in {"p_on", "p_ona", "p_ono", "p_oni", "p_one"}
        forms = (
            {"jisho", "masu", "ta", "nai", "te", "potential", "imperative"}
            if language == "ja"
            else {
                "base_form",
                "present_simple",
                "past_simple",
                "ing_form",
                "past_participle",
                "present_continuous",
                "past_continuous",
                "present_perfect",
                "past_perfect",
                "future_will",
                "going_to",
                "future_continuous",
                "future_perfect",
                "present_perfect_continuous",
                "past_perfect_continuous",
                "future_perfect_continuous",
            }
            if language == "en"
            else {"czas_terazniejszy", "czas_przyszly", "tryb_rozkazujacy", "bezokolicznik"}
            if language == "pl"
            else set(_VERB_FORMS.get(language, {}).values())
        )
        return axes.get("form") in forms
    if pos == "noun":
        return set(axes) == {"case", "number"}
    if pos in {"adj", "adv"}:
        return (
            set(axes) == {"degree"}
            or pos == "adj"
            and "agreement" in axes
            and "context" not in axes
            and language != "de"
        )
    if language == "pl" and pos == "pron":
        return set(axes) in ({"case"}, {"number"}, {"case", "agreement"})
    if language == "pl" and pos == "num":
        return set(axes) == {"case", "agreement"} or axes == {"function": "cardinal"}
    if language == "it" and pos == "pron" and "function" in axes:
        return axes["function"] in {"subject", "object"}
    if language == "it" and pos == "pron" and set(axes) == {"number"}:
        return True
    return set(axes) in ({"case"}, {"case", "number"}, {"agreement"}, {"function"})


_NUMBERS = {"SG": "singular", "PL": "plural"}
_GENDERS = {"MASC": "masc", "FEM": "fem", "NEUT": "neut"}
_CASES = {
    "NOM": "nom",
    "GEN": "gen",
    "DAT": "dat",
    "ACC": "acc",
    "INS": "ins",
    "LOC": "loc",
    "VOC": "voc",
}
_KNOWN_TAGS = frozenset(
    {
        "V",
        "V.PTCP",
        "V.CVB",
        "N",
        "ADJ",
        "ADV",
        "PRO",
        "PRON",
        "DET",
        "NUM",
        "SG",
        "PL",
        "MASC",
        "FEM",
        "NEUT",
        "NOM",
        "GEN",
        "DAT",
        "ACC",
        "INS",
        "LOC",
        "VOC",
        "1",
        "2",
        "3",
        "PRS",
        "PST",
        "FUT",
        "IND",
        "SBJV",
        "COND",
        "IMP",
        "IMP+SBJV",
        "NFIN",
        "PFV",
        "IPFV",
        "PRF",
        "POS",
        "NEG",
        "CMPR",
        "SPRL",
        "POL",
        "FOREG",
        "FORM",
        "INFM",
        "POT",
        "STRONG",
        "WEAK",
        "MIXED",
        "CARD",
        "ORD",
        "LGSPEC1",
        "LGSPEC2",
    }
)
_PERSONS = {
    "en": ("p_i", "p_you", "p_he_she_it", "p_we", "p_you_pl", "p_they"),
    "de": ("p_ich", "p_du", "p_er", "p_wir", "p_ihr", "p_sie"),
    "es": ("p_yo", "p_tu", "p_el", "p_nosotros", "p_vosotros", "p_ellos"),
    "fr": ("p_je", "p_tu", "p_il", "p_nous", "p_vous", "p_ils"),
    "it": ("p_io", "p_tu", "p_lui", "p_noi", "p_voi", "p_loro"),
    "pl": ("p_ja", "p_ty", "p_on", "p_my", "p_wy", "p_oni"),
}
_VERB_FORMS = {
    "de": {
        "present": "prasens",
        "past": "prateritum",
        "future": "futur_i",
        "imperfect": "prateritum",
        "conditional": "konjunktiv_ii",
        "subjunctive": "konjunktiv_i",
        "infinitive": "infinitiv",
        "participle": "partizip_ii",
        "gerund": "partizip_i",
        "imperative": "imperativ",
    },
    "es": {
        "present": "presente",
        "past": "preterito_indefinido",
        "imperfect": "preterito_imperfecto",
        "future": "futuro_simple",
        "conditional": "condicional_simple",
        "subjunctive": "presente_subjuntivo",
        "imperfect_subjunctive": "imperfecto_subjuntivo",
        "future_subjunctive": "futuro_subjuntivo",
        "infinitive": "infinitivo",
        "participle": "participio",
        "gerund": "gerundio",
        "imperative": "imperativo_afirmativo",
        "negative_imperative": "imperativo_negativo",
    },
    "fr": {
        "present": "present",
        "past": "passe_simple",
        "imperfect": "imparfait",
        "future": "futur_simple",
        "conditional": "conditionnel",
        "subjunctive": "subjonctif_present",
        "infinitive": "infinitif",
        "participle": "participe_passe",
        "gerund": "participe_present",
        "imperative": "imperatif",
    },
    "it": {
        "present": "presente",
        "past": "passato_remoto",
        "imperfect": "imperfetto",
        "future": "futuro_semplice",
        "conditional": "condizionale",
        "subjunctive": "congiuntivo_presente",
        "infinitive": "infinito",
        "participle": "participio",
        "gerund": "gerundio",
        "imperative": "imperativo",
    },
    "pl": {
        "present": "czas_terazniejszy",
        "future": "czas_przyszly",
        "past": "czas_przeszly",
        "infinitive": "bezokolicznik",
        "imperative": "tryb_rozkazujacy",
    },
}


def _one(tags: set[str], values: Mapping[str, str]) -> str | None:
    found = {value for tag, value in values.items() if tag in tags}
    return next(iter(found)) if len(found) == 1 else None


def _verb_kind(tags: set[str]) -> str | None:
    if "NFIN" in tags:
        return "infinitive"
    if "V.CVB" in tags:
        return "gerund"
    if "V.PTCP" in tags:
        return "participle" if "PST" in tags else "gerund" if "PRS" in tags else None
    if "IMP" in tags:
        return "negative_imperative" if "NEG" in tags else "imperative"
    if "COND" in tags:
        return "conditional"
    if "SBJV" in tags:
        return "subjunctive" if "PRS" in tags else None
    if "IND" in tags:
        if "PRS" in tags:
            return "present"
        if "FUT" in tags:
            return "future"
        if "PST" in tags:
            return "imperfect" if "IPFV" in tags else "past" if "PFV" in tags else None
    return None


def _verb_axes(language: str, tags: set[str]) -> list[dict[str, str]]:
    kind = _verb_kind(tags)
    if "PRF" in tags or ("NEG" in tags and kind != "negative_imperative"):
        return []
    if language == "es" and "SBJV" in tags and "PRS" not in tags:
        # E-006/F-004/T-005 decyzja 1: imperfecto_subjuntivo = -ra (LGSPEC1); -se (LGSPEC2) pomijamy.
        if {"PST", "LGSPEC1"} <= tags:
            kind = "imperfect_subjunctive"
        elif "FUT" in tags and not {"LGSPEC1", "LGSPEC2"} & tags:
            kind = "future_subjunctive"
        else:
            return []
    elif {"LGSPEC1", "LGSPEC2"} & tags:
        return []
    if language == "it" and "V.PTCP" in tags and "PST" not in tags:
        return []  # participio presente (mangiante) nie jest gerundio
    if language == "de" and "SBJV" in tags and "PST" in tags:
        kind = "conditional"
    if language == "de" and "IND" in tags and "PST" in tags:
        kind = "past"
    form = _VERB_FORMS.get(language, {}).get(kind or "")
    if form is None:
        return []
    if kind in {"infinitive", "participle", "gerund"}:
        if kind == "participle" and ({"FEM", "PL"} & tags):
            return []
        return [{"form": form}]
    person = _one(tags, {"1": "1", "2": "2", "3": "3"})
    number = _one(tags, _NUMBERS)
    if person is None or number is None:
        return []
    p = _PERSONS[language][int(person) - 1 + (3 if number == "plural" else 0)]
    if language == "es" and "FORM" in tags and person == "2":
        p = "p_usted" if number == "singular" else "p_ustedes"
    axes = [{"form": form, "person": p}]
    if language == "es" and person == "3":
        axes.append({"form": form, "person": "p_usted" if number == "singular" else "p_ustedes"})
    return axes


def _nominal_axes(
    language: str, pos: str, tags: set[str], form: str, lemma: str
) -> list[dict[str, str]]:
    number = _one(tags, _NUMBERS)
    gender = _one(tags, _GENDERS)
    case = _one(tags, _CASES)
    if pos == "noun":
        if case is None and language in {"en", "es", "fr", "it"}:
            case = "nom"
        return [{"case": case, "number": number}] if case and number else []
    degree = "comparative" if "CMPR" in tags else "superlative" if "SPRL" in tags else "positive"
    axes = []
    if pos in {"adj", "adv"}:
        if degree != "positive" and not ({*_CASES, *_GENDERS} & tags):
            axes.append({"degree": degree})
        elif degree == "positive" and form == lemma:
            axes.append({"degree": "positive"})
        if pos == "adj" and number and gender and degree == "positive":
            agreement = f"{'sg' if number == 'singular' else 'pl'}_{gender}"
            if language == "de" and number == "plural":
                agreement = "plural"
            entry = {"agreement": agreement}
            if case:
                entry["case"] = case
            declension = _one(tags, {"STRONG": "strong", "WEAK": "weak", "MIXED": "mixed"})
            if declension:
                entry["declension"] = declension
            axes.append(entry)
    elif pos in {"pron", "det", "num"}:
        if case:
            axes.append({"case": case})
        if case and number:
            axes.append({"case": case, "number": number})
        if pos in {"det", "num"} and number and gender:
            axes.append({"agreement": f"{'sg' if number == 'singular' else 'pl'}_{gender}"})
        if pos == "pron" and case in {"nom", "acc", "dat"}:
            axes.append({"function": "subject" if case == "nom" else "object"})
        if pos == "pron" and number and form == lemma:
            axes.append({"number": number})
        if pos == "num":
            function = _one(tags, {"CARD": "cardinal", "ORD": "ordinal"})
            if function:
                axes.append({"function": function})
    return axes


def _ud_tags(data: dict[str, str]) -> set[str] | None:
    pos = {
        "VERB": "V",
        "AUX": "V",
        "NOUN": "N",
        "ADJ": "ADJ",
        "ADV": "ADV",
        "PRON": "PRON",
        "DET": "DET",
        "NUM": "NUM",
    }.get(data.get("upos", ""))
    if pos is None:
        return None
    tags = {pos}
    mapping = {
        "Number": {"Sing": "SG", "Plur": "PL"},
        "Gender": {"Masc": "MASC", "Fem": "FEM", "Neut": "NEUT"},
        "Person": {"1": "1", "2": "2", "3": "3"},
        "Mood": {"Ind": "IND", "Sub": "SBJV", "Cnd": "COND", "Imp": "IMP"},
        "Tense": {"Pres": "PRS", "Past": "PST", "Imp": "PST;IPFV", "Fut": "FUT"},
        "VerbForm": {"Fin": "", "Inf": "NFIN", "Ger": "V.CVB", "Part": "V.PTCP"},
        "Degree": {"Pos": "", "Cmp": "CMPR", "Sup": "SPRL"},
        "Case": {"Nom": "NOM", "Gen": "GEN", "Dat": "DAT", "Acc": "ACC"},
        "PronType": {"Art": "", "Prs": "", "Dem": "", "Int": "", "Rel": "", "Ind": ""},
        "NumType": {"Card": "CARD", "Ord": "ORD"},
        "Definite": {"Def": "", "Ind": ""},
    }
    seen = set()
    raw = data.get("features", "")
    if raw == "_":
        return tags
    for feature in raw.split("|"):
        pair = feature.split("=")
        if len(pair) != 2 or pair[0] in seen:
            return None
        key, value = pair
        seen.add(key)
        converted = mapping.get(key, {}).get(value)
        if converted is None:
            return None
        tags.update(tag for tag in converted.split(";") if tag)
    if {"IND", "PST"} <= tags and "IPFV" not in tags:
        tags.add("PFV")
    return tags


def _polish_axes(data: dict[str, str]) -> tuple[list[dict[str, str]], str | None]:
    parts = data.get("tags", "").split(":")
    if data.get("qualifier", "") not in {"", "pospolita"}:
        return [], "qualified_variant"
    head = parts[0]
    if head == "depr":
        return [], "depreciative_variant"
    if head == "siebie" and len(parts) == 2:
        cases = parts[1].split(".")
        if any(case not in {"gen", "dat", "acc", "inst", "loc"} for case in cases):
            return [], "unknown_tags"
        return [{"case": "ins" if case == "inst" else case} for case in cases], None
    number = {"sg": "singular", "pl": "plural"}.get(parts[1] if len(parts) > 1 else "")
    if head in {"subst", "adj", "ppron12", "ppron3", "siebie", "num", "numcol"}:
        if len(parts) < 4:
            return [], "incomplete_tags"
        if head == "subst" and len(parts) != 4:
            return [], "unsupported_extra_tags"
        if head == "numcol":
            return [], "unsupported_collective_number"
        if head == "num" and (len(parts) != 5 or parts[4] not in {"rec", "congr"}):
            return [], "unsupported_extra_tags"
        if head == "ppron12" and (
            len(parts) not in {5, 6}
            or parts[4] not in {"pri", "sec"}
            or len(parts) == 6
            and parts[5] not in {"akc", "nakc"}
        ):
            return [], "unsupported_extra_tags"
        if head == "ppron3" and (
            len(parts) not in {5, 6, 7}
            or parts[4] != "ter"
            or len(parts) >= 6
            and parts[5] not in {"akc", "nakc"}
            or len(parts) == 7
            and parts[6] not in {"praep", "npraep"}
        ):
            return [], "unsupported_extra_tags"
        cases = parts[2].split(".")
        genders = parts[3].split(".")
        if any(
            g not in {"m1", "m2", "m3", "f", "n", "n1", "n2", "p1", "p2", "p3"} for g in genders
        ):
            return [], "unknown_gender"
        if not number or any(
            case not in {"nom", "gen", "dat", "acc", "inst", "loc", "voc"} for case in cases
        ):
            return [], "unknown_tags"
        axes = []
        for case in cases:
            case = "ins" if case == "inst" else case
            if head == "subst":
                axes.append({"case": case, "number": number})
            elif head in {"adj", "ppron12", "ppron3", "num"}:
                if head == "adj" and (len(parts) != 5 or parts[4] != "pos"):
                    return [], "unsupported_degree_agreement"
                if head in {"ppron12", "ppron3"}:
                    axes.append({"case": case})
                    if case == "nom":
                        axes.append({"number": number})
                for gender in genders:
                    if number == "plural":
                        agreement = "pl_personal" if gender in {"m1", "p1"} else "pl_nonpersonal"
                    elif gender.startswith("m"):
                        agreement = "sg_masc"
                    elif gender == "f":
                        agreement = "sg_fem"
                    elif gender.startswith("n"):
                        agreement = "sg_neut"
                    else:
                        return [], "unknown_gender"
                    axes.append({"case": case, "agreement": agreement})
            else:
                return [], "unsupported_tags"
        return axes, None
    if head == "adv" and len(parts) == 2:
        degree = {"pos": "positive", "com": "comparative", "sup": "superlative"}.get(parts[1])
        return ([{"degree": degree}], None) if degree else ([], "unknown_degree")
    if head == "inf" and len(parts) == 2:
        return [{"form": "bezokolicznik"}], None
    if head in {"fin", "bedzie", "impt"} and len(parts) == 4 and number:
        person = {"pri": "1", "sec": "2", "ter": "3"}.get(parts[2])
        if person is None or parts[3] not in {"perf", "imperf"}:
            return [], "unknown_tags"
        form = (
            "tryb_rozkazujacy"
            if head == "impt"
            else (
                "czas_przyszly" if head == "bedzie" or parts[3] == "perf" else "czas_terazniejszy"
            )
        )
        p = _PERSONS["pl"][int(person) - 1 + (3 if number == "plural" else 0)]
        persons = [p]
        if person == "3":
            persons = ["p_on", "p_ona", "p_ono"] if number == "singular" else ["p_oni", "p_one"]
        return [{"form": form, "person": p} for p in persons], None
    if head in {"pcon", "pant"} and len(parts) == 2 and parts[1] in {"perf", "imperf"}:
        # Manifest pl: imieslow_przeszly = uprzedni (pant), imieslow_przyszly = współczesny (pcon).
        return [{"form": "imieslow_przyszly" if head == "pcon" else "imieslow_przeszly"}], None
    if (
        head == "praet"
        and len(parts) in {4, 5}
        and number
        and parts[3] in {"perf", "imperf"}
        and (len(parts) == 4 or parts[4] == "nagl")
    ):
        genders = parts[2].split(".")
        persons = set()
        for gender in genders:
            if gender not in {"m1", "m2", "m3", "f", "n", "n1", "n2", "p1", "p2", "p3"}:
                return [], "unknown_gender"
            if number == "plural":
                persons.add("p_oni" if gender in {"m1", "p1"} else "p_one")
            else:
                persons.add(
                    "p_on" if gender.startswith("m") else "p_ona" if gender == "f" else "p_ono"
                )
        return [{"form": "czas_przeszly", "person": p} for p in sorted(persons)], None
    return [], "unsupported_tags"


def _evidence(snapshot: SourceLookup, entry: SourceEntry, rule: str = "tag_mapping") -> Provenance:
    return Provenance(
        snapshot["source"],
        snapshot["revision"],
        snapshot["sha256"],
        snapshot["license"],
        snapshot["url"],
        snapshot["attribution"],
        snapshot["license_url"],
        entry["id"],
        rule,
    )


def lookup_mapped_inflection(
    index: Path,
    language: str,
    lemma: str,
    pos: str,
    *,
    features: Mapping[str, str] | None = None,
    source_ids: Sequence[str] | None = None,
) -> MappedInflection:
    language = normalize_l2_code(language)
    category = _category(language, pos)
    lemma = normalize_lemma(lemma)
    word_features = dict(features or {})
    for key, value in word_features.items():
        if key not in category.features or value not in category.features[key].values:
            logger.error("Invalid word feature for mapping: %s/%s %s=%s", language, pos, key, value)
            raise SourceDataError("unknown word feature or value")
    allowed = tuple(s for s in QUALIFIED_SOURCES.get(language, ()) if pos in SOURCE_POS[s])
    selected = tuple(source_ids) if source_ids is not None else allowed
    if len(set(selected)) != len(selected) or any(s not in allowed for s in selected):
        logger.error("Unqualified mapping sources: %s/%s %s", language, pos, selected)
        raise SourceDataError("source not qualified for this mapping language/POS")
    result = MappedInflection(language, lemma, pos, 1, category.state, source_ids=selected)
    candidates: dict[str, dict[str, MappedForm]] = {}

    def issue(snapshot: SourceLookup, entry: SourceEntry, reason: str, detail: str) -> None:
        result.issues.append(MappingIssue(snapshot["source"], entry["id"], reason, detail))

    def evidence(snapshot: SourceLookup, entry: SourceEntry, name: str, text: str) -> None:
        forms = result.inputs.setdefault(name, [])
        value = next((f for f in forms if f.text == text), None)
        if value is None:
            value = MappedForm(text, [], None)
            forms.append(value)
        provenance = _evidence(snapshot, entry, "rule_input")
        if provenance not in value.provenance:
            value.provenance.append(provenance)

    def add(
        snapshot: SourceLookup,
        entry: SourceEntry,
        text: str,
        axes: dict[str, str],
        rule: str = "tag_mapping",
        synthetic: bool = False,
    ) -> bool:
        matched = False
        for slot in category.slots:
            if slot.axes != axes or (synthetic and slot.kind != "synthetic"):
                continue
            applicable = category.slot_applicability(slot, word_features)
            if applicable is False:
                continue
            value = candidates.setdefault(slot.key, {}).setdefault(
                text, MappedForm(text, [], applicable)
            )
            provenance = _evidence(snapshot, entry, rule)
            if provenance not in value.provenance:
                value.provenance.append(provenance)
            matched = True
        return matched

    def tagged(snapshot: SourceLookup, entry: SourceEntry, tags: set[str]) -> None:
        text = entry["data"].get("form", "").strip()
        if not text or text in {"countable", "uncountable", "comparable", "-", "∅"}:
            issue(snapshot, entry, "invalid_form", text)
            return
        unknown = tags - _KNOWN_TAGS
        if unknown or (pos == "verb" and ({"PRO", "PRON"} & tags)):
            issue(snapshot, entry, "unknown_or_attached_tags", ";".join(sorted(tags)))
            return
        gender = _one(tags, _GENDERS)
        if (
            pos == "noun"
            and gender
            and "gender" in word_features
            and word_features["gender"] != gender
        ):
            return
        if any(
            len(tags & group) > 1
            for group in (
                {"PRS", "PST", "FUT"},
                {"SG", "PL"},
                {"1", "2", "3"},
                {"IND", "SBJV", "COND", "IMP"},
                {"CMPR", "SPRL"},
            )
        ):
            issue(snapshot, entry, "contradictory_tags", ";".join(sorted(tags)))
            return
        axes = []
        if pos == "verb" and language == "en":
            if tags & {"NEG", "SBJV", "COND", "POL", "FORM", "FOREG", "INFM", "POT"}:
                issue(snapshot, entry, "unsupported_english_variant", ";".join(sorted(tags)))
                return
            if "NFIN" in tags and text != lemma:
                issue(snapshot, entry, "noncanonical_infinitive", text)
                return
            if "NFIN" in tags:
                axes.append({"form": "base_form"})
                axes.extend(
                    {"form": "present_simple", "person": p}
                    for p in _PERSONS["en"]
                    if p != "p_he_she_it" and lemma != "be"
                )
            elif {"PRS", "3", "SG"} <= tags and "V.PTCP" not in tags:
                axes.append({"form": "present_simple", "person": "p_he_she_it"})
            elif "V.PTCP" in tags:
                form = "past_participle" if "PST" in tags else "ing_form" if "PRS" in tags else None
                if form:
                    axes.append({"form": form})
            elif "PST" in tags and lemma != "be":
                axes.extend({"form": "past_simple", "person": p} for p in _PERSONS["en"])
        elif pos == "verb" and language == "ja":
            plain = tags - {"V", "IPFV", "PFV", "FOREG"}
            form = {
                frozenset({"PRS"}): "jisho",
                frozenset({"PRS", "POL"}): "masu",
                frozenset({"PST"}): "ta",
                frozenset({"PRS", "NEG"}): "nai",
                frozenset({"PRS", "POT"}): "potential",
                frozenset({"IMP"}): "imperative",
            }.get(frozenset(plain))
            if form:
                axes.append({"form": form})
            if form == "ta" and text.endswith(("た", "だ")):
                add(
                    snapshot,
                    entry,
                    text[:-1] + ("て" if text.endswith("た") else "で"),
                    {"form": "te"},
                    "ja_plain_past_to_te",
                )
        elif pos == "verb":
            if "NFIN" in tags and text != lemma:
                issue(snapshot, entry, "noncanonical_infinitive", text)
                return
            axes = _verb_axes(language, tags)
        else:
            axes = _nominal_axes(language, pos, tags, text, lemma)
        matched = False
        for axis in axes:
            matched = (
                add(
                    snapshot,
                    entry,
                    text,
                    axis,
                    synthetic=pos in {"adj", "adv"} and "degree" in axis,
                )
                or matched
            )
        if not matched:
            issue(snapshot, entry, "unmapped_or_inapplicable_tags", ";".join(sorted(tags)))

    for source_id in selected:
        snapshot = lookup_source(index, source_id, language, lemma, pos)
        source = SOURCES[source_id]
        if (
            snapshot["revision"] != source.revision
            or snapshot["license"] != source.license
            or snapshot["url"] != source.url
            or snapshot["language"] != source.language
        ):
            logger.error("Mapping source metadata differs from qualified version: %s", source_id)
            raise SourceUnavailableError(f"unqualified source version: {source_id}")
        if not snapshot["attribution"] or not snapshot["license_url"]:
            logger.error("Mapping source lacks notices; reimport required: %s", source_id)
            raise SourceUnavailableError(f"source notices missing: {source_id}; reimport required")
        if source_id == "morphynet-deu" and pos == "verb":
            invalid_paradigm = False
            for entry in snapshot["entries"]:
                data = entry["data"]
                tags = set(data.get("tags", "").replace("|", ";").split(";"))
                text = data.get("form", "").strip()
                if (
                    "NFIN" in tags
                    and not tags & {"NEG", "PRO", "PRON"}
                    and text
                    and unicodedata.normalize("NFC", text) != lemma
                ):
                    issue(snapshot, entry, "noncanonical_infinitive", text)
                    invalid_paradigm = True
            if invalid_paradigm:
                continue
        if source.format == "german_nouns":
            rows = snapshot["entries"]
            genders = {e["data"].get("genus", "") for e in rows}
            selected_gender = {"masc": "m", "fem": "f", "neut": "n"}.get(
                word_features.get("gender", "")
            )
            for entry in rows:
                data = entry["data"]
                if (len(genders) > 1 and selected_gender is None) or data.get(
                    "pos"
                ) != "Substantiv":
                    issue(snapshot, entry, "ambiguous_homograph", data.get("genus", ""))
                    continue
                if selected_gender is not None and data.get("genus") != selected_gender:
                    continue
                for key, text in data.items():
                    parts = key.split()
                    if parts and parts[0] in {"nominativ", "genitiv", "dativ", "akkusativ"}:
                        case = {
                            "nominativ": "nom",
                            "genitiv": "gen",
                            "dativ": "dat",
                            "akkusativ": "acc",
                        }[parts[0]]
                        if len(parts) != 2 or parts[1] not in {"singular", "plural"}:
                            issue(snapshot, entry, "unverified_variant", key)
                            continue
                        if text.strip() and text not in {"-", "∅"}:
                            add(snapshot, entry, text.strip(), {"case": case, "number": parts[1]})
        else:
            raw_genders = set()
            if pos == "noun":
                for row in snapshot["entries"]:
                    if source.format == "polimorf":
                        parts = row["data"].get("tags", "").split(":")
                        if len(parts) > 3:
                            raw_genders.update(parts[3].split("."))
                    else:
                        tokens = (
                            _ud_tags(row["data"])
                            if source.format == "ud"
                            else set(row["data"].get("tags", "").replace("|", ";").split(";"))
                        )
                        if tokens:
                            raw_genders.update(tokens & _GENDERS.keys())
            for entry in snapshot["entries"]:
                data = entry["data"]
                if pos == "noun" and len(raw_genders) > 1 and "gender" not in word_features:
                    issue(snapshot, entry, "ambiguous_homograph", ",".join(sorted(raw_genders)))
                    continue
                if source.format == "polimorf":
                    parts = data.get("tags", "").split(":")
                    aspect_tag = next(
                        (p for p in parts[1:] if p in {"perf", "imperf", "imperf.perf"}), None
                    )
                    aspect = {"perf": "perfective", "imperf": "imperfective"}.get(aspect_tag or "")
                    if (
                        pos == "verb"
                        and "aspect" in word_features
                        and aspect
                        and word_features["aspect"] != aspect
                    ):
                        continue
                    if pos == "verb" and aspect_tag:
                        evidence(snapshot, entry, "pl_aspect", aspect_tag)
                    if pos == "verb" and parts[0] == "praet" and parts[-1] == "agl":
                        text = data.get("form", "").strip()
                        if text:
                            evidence(snapshot, entry, "pl_praet_agl", text)
                        continue
                    if pos == "noun" and len(parts) > 3 and "gender" in word_features:
                        expected = {
                            "masc_personal": "m1",
                            "masc_animate": "m2",
                            "masc_inanimate": "m3",
                            "fem": "f",
                            "neut": "n",
                        }
                        if not any(
                            g == expected[word_features["gender"]]
                            or (expected[word_features["gender"]] == "n" and g.startswith("n"))
                            for g in parts[3].split(".")
                        ):
                            continue
                    axes, reason = _polish_axes(data)
                    text = data.get("form", "").strip()
                    if not text:
                        issue(snapshot, entry, "invalid_form", "")
                    elif reason:
                        issue(snapshot, entry, reason, data.get("tags", ""))
                    else:
                        matched = False
                        for axis in axes:
                            matched = (
                                add(
                                    snapshot,
                                    entry,
                                    text,
                                    axis,
                                    synthetic=pos == "adv" and "degree" in axis,
                                )
                                or matched
                            )
                        if pos == "adj" and text == lemma:
                            matched = add(snapshot, entry, text, {"degree": "positive"}) or matched
                        if pos == "num" and parts[0] == "num" and text == lemma:
                            matched = (
                                add(snapshot, entry, text, {"function": "cardinal"}) or matched
                            )
                        if not matched:
                            issue(
                                snapshot,
                                entry,
                                "unmapped_or_inapplicable_tags",
                                data.get("tags", ""),
                            )
                else:
                    tags = (
                        _ud_tags(data)
                        if source.format == "ud"
                        else set(data.get("tags", "").replace("|", ";").split(";"))
                    )
                    if tags is None:
                        issue(snapshot, entry, "unknown_ud_features", data.get("features", ""))
                    else:
                        tagged(snapshot, entry, tags)

    for key, values in candidates.items():
        if len(values) == 1:
            result.forms[key] = next(iter(values.values()))
            continue
        resolved = _resolve_variant(language, lemma, key, list(values.values())) if pos == "verb" else None
        if resolved is None:
            result.conflicts[key] = list(values.values())
        else:
            result.forms[key] = resolved
    if language == "en" and pos == "verb" and word_features.get("paradigm") == "inflecting":
        _english_constructions(category, word_features, result)
    result.unavailable_slots = [
        slot.key
        for slot in category.slots
        if slot.key not in result.forms
        and category.slot_applicability(slot, word_features) is not False
    ]
    if result.issues or result.conflicts:
        logger.warning(
            "Inflection mapping diagnostics: %s/%s issues=%d conflicts=%s",
            language,
            pos,
            len(result.issues),
            sorted(result.conflicts),
        )
    return result


_ES_VOS = {
    # T-004: wariant vos w polu tú; rdzeń = bezokolicznik bez -ar/-er/-ir.
    "catalog_presente_p_tu": {"ar": "ás", "er": "és", "ir": "ís"},
    "catalog_imperativo_afirmativo_p_tu": {"ar": "á", "er": "é", "ir": "í"},
    "catalog_presente_subjuntivo_p_tu": {"ar": "és", "er": "ás", "ir": "ás"},
}
_IT_CLITICS = frozenset(
    "mi ti ci vi si lo la li le ne gli glie melo mela meli mele mene telo tela teli tele tene "
    "selo sela seli sele sene celo cela celi cele cene velo vela veli vele vene glielo gliela "
    "glieli gliele gliene".split()
)


def _strip_acute(text: str) -> str:
    """Usuwa tylko akcent ostry; tylda w ñ zostaje."""
    decomposed = unicodedata.normalize("NFD", text)
    return unicodedata.normalize("NFC", decomposed.replace("\u0301", ""))


def _choose(value: MappedForm, rule: str) -> MappedForm:
    return MappedForm(value.text, [replace(p, rule=rule) for p in value.provenance], value.applicability)


def _resolve_variant(
    language: str, lemma: str, slot: str, values: list[MappedForm]
) -> MappedForm | None:
    """E-006/F-004/T-005 (klasa D): znane warianty źródła; w razie wątpliwości None = konflikt."""
    texts = [v.text for v in values]
    keep: list[str] = []
    rule = ""
    if language == "es" and slot in _ES_VOS and len(texts) == 2:
        ending = {"ír": "ir"}.get(lemma[-2:], lemma[-2:])
        endings = _ES_VOS[slot]
        if ending not in endings:
            return None
        vos = {lemma[:-2] + endings[ending]}
        vos |= {
            a
            for a in texts
            for b in texts
            if a != b and a.endswith(endings[ending]) and _strip_acute(a) == b
        }
        keep, rule = [t for t in texts if t not in vos], "es_voseo_filter"
    elif language == "it":
        candidates = texts
        if slot == "catalog_gerundio":
            candidates = [t for t in texts if t.endswith("ndo")]
        keep = [
            t
            for t in candidates
            if not any(o != t and t.startswith(o) and t[len(o) :] in _IT_CLITICS for o in texts)
            and not any(o in {t + "no", *(t + v for v in "aeio")} for o in texts)
        ]
        rule = "it_variant_filter"
    elif language == "de" and slot == "catalog_imperativ_p_du" and len(texts) == 2:
        short, long = sorted(texts, key=len)
        # Decyzja 4: forma długa (mache) jest poprawna zawsze, gdy źródło ma obie.
        keep, rule = ([long] if long == short + "e" else []), "de_imperativ_du_long"
    if len(keep) != 1:
        return None
    return _choose(next(v for v in values if v.text == keep[0]), rule)


def _english_constructions(
    category: InflectionCategory, features: Mapping[str, str], result: MappedInflection
) -> None:
    base = result.forms.get("catalog_base_form")
    gerund = result.forms.get("catalog_ing_form")
    participle = result.forms.get("catalog_past_participle")
    if base is None or result.lemma == "be":
        return
    for slot in category.slots:
        if slot.kind != "construction" or category.slot_applicability(slot, features) is not True:
            continue
        form = slot.axes.get("form")
        person = slot.axes.get("person")
        if person not in _PERSONS["en"]:
            continue
        third = person == "p_he_she_it"
        first = person == "p_i"
        present_be = "is" if third else "am" if first else "are"
        past_be = "was" if third or first else "were"
        present_have = "has" if third else "have"
        inputs: list[MappedForm] = []
        text = None
        if gerund:
            prefix = {
                "present_continuous": present_be,
                "past_continuous": past_be,
                "future_continuous": "will be",
                "present_perfect_continuous": f"{present_have} been",
                "past_perfect_continuous": "had been",
                "future_perfect_continuous": "will have been",
            }.get(form or "")
            if prefix:
                text, inputs = f"{prefix} {gerund.text}", [gerund]
        if participle and text is None:
            prefix = {
                "present_perfect": present_have,
                "past_perfect": "had",
                "future_perfect": "will have",
            }.get(form or "")
            if prefix:
                text, inputs = f"{prefix} {participle.text}", [participle]
        if text is None:
            prefix = {"future_will": "will", "going_to": f"{present_be} going to"}.get(form or "")
            if prefix:
                text, inputs = f"{prefix} {base.text}", [base]
        if text is None or slot.key in result.conflicts:
            continue
        provenance = [
            Provenance(
                p.source,
                p.revision,
                p.sha256,
                p.license,
                p.url,
                p.attribution,
                p.license_url,
                p.entry,
                f"en_{form}",
            )
            for value in inputs
            for p in value.provenance
        ]
        if slot.key not in result.forms:
            result.forms[slot.key] = MappedForm(text, provenance, True)

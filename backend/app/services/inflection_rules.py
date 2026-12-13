"""E-006/F-004/T-005: formy składane regułą z form źródła; odmowa zostawia pole dla AI."""

from __future__ import annotations

import hashlib
import logging
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from app.lsp.registry import get_manifest
from app.services.inflection_check import is_real_form
from app.services.inflection_mapping import MappedForm, MappedInflection, Provenance

logger = logging.getLogger(__name__)

# Contract 9: a rule runs only when its id is listed here, after the T-005 batch validation.
APPROVED_RULES = frozenset(
    {
        "es.haber_compound",
        "en.constructions",
        "en.conditional_would",
        "pl.past_person",
        "pl.conditional",
        "pl.future_imperfective",
        "pl.aspect_absent",
        "de.futur_i",
        "fr.gerondif",
        "fr.compound_aux",
        "ja.imperative",
    }
)
# T-004 reuse key. Changes when the approved rule set changes.
RULESET_VERSION = hashlib.sha256(
    ",".join(sorted(APPROVED_RULES)).encode("utf-8")
).hexdigest()[:16]


@dataclass(frozen=True)
class RuleForm:
    text: str
    rule: str
    inputs: tuple[str, ...]
    provenance: tuple[Provenance, ...]


@dataclass
class RuleResult:
    forms: dict[str, RuleForm] = field(default_factory=dict)
    absent: dict[str, str] = field(default_factory=dict)
    refusals: dict[str, str] = field(default_factory=dict)
    mismatches: list[str] = field(default_factory=list)


class Refusal(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


_SCRIPTS = {"ja": frozenset({"CJK", "HIRAGANA", "KATAKANA", "KATAKANA-HIRAGANA"})}


def _scripts(text: str) -> set[str]:
    return {unicodedata.name(c, "?").split()[0] for c in text if c.isalpha()}


class _Ctx:
    def __init__(self, mapped: MappedInflection) -> None:
        self.mapped = mapped
        self.out: dict[str, tuple[str, tuple[str, ...]]] = {}
        self.absent: list[str] = []

    def form(self, slot: str, *, word: bool = True) -> str:
        if slot in self.mapped.conflicts:
            raise Refusal("input_conflict")
        value = self.mapped.forms.get(slot)
        if value is None or not is_real_form(value.text):
            raise Refusal("input_missing")
        text = value.text.strip()
        if word and " " in text:
            raise Refusal("input_not_single_word")
        return text

    def one_input(self, name: str) -> str | None:
        values = self.mapped.inputs.get(name) or []
        if len(values) > 1:
            raise Refusal("input_conflict")
        return values[0].text if values else None

    def aspect(self) -> str:
        aspects = {v.text for v in self.mapped.inputs.get("pl_aspect") or []}
        if len(aspects) != 1 or aspects <= {"imperf.perf"}:
            raise Refusal("aspect_ambiguous_or_missing")
        return next(iter(aspects))

    def emit(self, slot: str, text: str, *inputs: str) -> None:
        self.out[slot] = (text, inputs)


# --- es -----------------------------------------------------------------------------------

_ES_PERSONS = ("yo", "tu", "el", "nosotros", "vosotros", "ellos")
# Stała tablica posiłkowego (T-004 pkt 3); test porównuje ją z paradygmatem haber w indeksie.
HABER = {
    "preterito_perfecto": ("he", "has", "ha", "hemos", "habéis", "han"),
    "preterito_pluscuamperfecto": ("había", "habías", "había", "habíamos", "habíais", "habían"),
    "futuro_perfecto": ("habré", "habrás", "habrá", "habremos", "habréis", "habrán"),
    "condicional_compuesto": ("habría", "habrías", "habría", "habríamos", "habríais", "habrían"),
}
_ES_PARTICIPLE_ENDINGS = ("ado", "ido", "ído", "to", "cho", "so")


def _es_haber_compound(c: _Ctx) -> None:
    participle = c.form("catalog_participio")
    if not participle.endswith(_ES_PARTICIPLE_ENDINGS):
        raise Refusal("input_shape")
    for tense, aux in HABER.items():
        for person, a in zip(_ES_PERSONS, aux, strict=True):
            c.emit(f"catalog_{tense}_p_{person}", f"{a} {participle}", "catalog_participio")


# --- en -----------------------------------------------------------------------------------

_EN_PERSONS = ("i", "you", "he_she_it", "we", "you_pl", "they")
# Stative verbs: the continuous form is not a safe mechanical answer; AI decides.
EN_STATIVE = frozenset(
    "believe belong consist contain cost depend deserve doubt equal exist hate include involve "
    "know lack like love matter mean need owe own possess prefer realize recognize resemble "
    "seem suppose understand want wish".split()
)
_EN_CONTINUOUS = {
    "present_continuous": lambda p: {"i": "am", "he_she_it": "is"}.get(p, "are"),
    "past_continuous": lambda p: "was" if p in {"i", "he_she_it"} else "were",
    "future_continuous": lambda p: "will be",
    "present_perfect_continuous": lambda p: "has been" if p == "he_she_it" else "have been",
    "past_perfect_continuous": lambda p: "had been",
    "future_perfect_continuous": lambda p: "will have been",
}
_EN_PERFECT = {
    "present_perfect": lambda p: "has" if p == "he_she_it" else "have",
    "past_perfect": lambda p: "had",
    "future_perfect": lambda p: "will have",
}
_EN_BASE = {
    "future_will": lambda p: "will",
    "going_to": lambda p: {"i": "am", "he_she_it": "is"}.get(p, "are") + " going to",
}


def _en_base(c: _Ctx) -> str:
    if c.mapped.lemma == "be":
        raise Refusal("lemma_be")
    base = c.form("catalog_base_form")
    if base != c.mapped.lemma:
        raise Refusal("noncanonical_base")
    return base


def _en_constructions(c: _Ctx) -> None:
    base = _en_base(c)
    groups: list[tuple[dict, str]] = [(_EN_BASE, "catalog_base_form")]
    refusal = None
    for table, slot in ((_EN_CONTINUOUS, "catalog_ing_form"), (_EN_PERFECT, "catalog_past_participle")):
        if table is _EN_CONTINUOUS and base in EN_STATIVE:
            refusal = refusal or "stative_continuous"
            continue
        try:
            c.form(slot)
        except Refusal as exc:
            refusal = refusal or exc.reason
            continue
        groups.append((table, slot))
    for table, slot in groups:
        text = base if slot == "catalog_base_form" else c.form(slot)
        for form, aux in table.items():
            for person in _EN_PERSONS:
                c.emit(f"catalog_{form}_p_{person}", f"{aux(person)} {text}", slot)
    if refusal:
        raise Refusal(refusal)


def _en_conditional_would(c: _Ctx) -> None:
    base = _en_base(c)
    for person in _EN_PERSONS:
        c.emit(f"catalog_conditionals_p_{person}", f"would {base}", "catalog_base_form")


# --- pl -----------------------------------------------------------------------------------


def _pl_third_past(c: _Ctx) -> dict[str, str]:
    forms = {p: c.form(f"catalog_czas_przeszly_p_{p}") for p in ("on", "ona", "ono", "oni", "one")}
    endings = {"on": "ł", "ona": "ła", "ono": "ło", "oni": "li", "one": "ły"}
    if any(not forms[p].endswith(e) for p, e in endings.items()):
        raise Refusal("input_shape")
    return forms


def _pl_past_person(c: _Ctx) -> None:
    f = _pl_third_past(c)
    # PoliMorf praet:agl (mogł) vs nagl (mógł): 1./2. os. m. używa tematu aglutynacyjnego.
    agl = c.one_input("pl_praet_agl")
    masc = agl or f["on"]
    if not masc.endswith("ł"):
        raise Refusal("input_shape")
    src = "pl_praet_agl" if agl else "catalog_czas_przeszly_p_on"
    out = {
        "ja_m": (masc + "em", src),
        "ty_m": (masc + "eś", src),
        "ja_f": (f["ona"] + "m", "catalog_czas_przeszly_p_ona"),
        "ty_f": (f["ona"] + "ś", "catalog_czas_przeszly_p_ona"),
        "my_mv": (f["oni"] + "śmy", "catalog_czas_przeszly_p_oni"),
        "wy_mv": (f["oni"] + "ście", "catalog_czas_przeszly_p_oni"),
        "my_fv": (f["one"] + "śmy", "catalog_czas_przeszly_p_one"),
        "wy_fv": (f["one"] + "ście", "catalog_czas_przeszly_p_one"),
    }
    for person, (text, slot) in out.items():
        c.emit(f"catalog_czas_przeszly_p_{person}", text, slot)


def _pl_conditional(c: _Ctx) -> None:
    f = _pl_third_past(c)
    plan = {
        "ja_m": ("on", "bym"), "ty_m": ("on", "byś"), "on": ("on", "by"),
        "ja_f": ("ona", "bym"), "ty_f": ("ona", "byś"), "ona": ("ona", "by"),
        "ono": ("ono", "by"),
        "my_mv": ("oni", "byśmy"), "wy_mv": ("oni", "byście"), "oni": ("oni", "by"),
        "my_fv": ("one", "byśmy"), "wy_fv": ("one", "byście"), "one": ("one", "by"),
    }  # fmt: skip
    for person, (base, suffix) in plan.items():
        c.emit(
            f"catalog_tryb_przypuszczajacy_p_{person}",
            f[base] + suffix,
            f"catalog_czas_przeszly_p_{base}",
        )


_PL_PERSONS9 = ("ja", "ty", "on", "ona", "ono", "my", "wy", "oni", "one")
BEDE = ("będę", "będziesz", "będzie", "będzie", "będzie", "będziemy", "będziecie", "będą", "będą")


def _pl_future_imperfective(c: _Ctx) -> None:
    if c.aspect() != "imperf":
        raise Refusal("not_imperfective")
    if any(f"catalog_czas_przyszly_p_{p}" in c.mapped.forms for p in _PL_PERSONS9):
        raise Refusal("source_has_future")
    inf = c.form("catalog_bezokolicznik")
    for person, aux in zip(_PL_PERSONS9, BEDE, strict=True):
        c.emit(f"catalog_czas_przyszly_p_{person}", f"{aux} {inf}", "catalog_bezokolicznik")


def _pl_aspect_absent(c: _Ctx) -> None:
    aspect = c.aspect()
    if aspect != "perf":
        raise Refusal("imperfective_may_have_anterior_participle")
    slots = [f"catalog_czas_terazniejszy_p_{p}" for p in _PL_PERSONS9]
    slots.append("catalog_imieslow_przyszly")
    if any(s in c.mapped.forms or s in c.mapped.conflicts for s in slots):
        raise Refusal("source_has_form")
    c.absent.extend(slots)


# --- de / fr / ja ---------------------------------------------------------------------------

WERDEN = ("werde", "wirst", "wird", "werden", "werdet", "werden")
_DE_PERSONS = ("ich", "du", "er", "wir", "ihr", "sie")


def _de_futur_i(c: _Ctx) -> None:
    inf = c.form("catalog_infinitiv")
    if not inf.endswith("n"):
        raise Refusal("input_shape")
    for person, aux in zip(_DE_PERSONS, WERDEN, strict=True):
        c.emit(f"catalog_futur_i_p_{person}", f"{aux} {inf}", "catalog_infinitiv")


def _fr_gerondif(c: _Ctx) -> None:
    participle = c.form("catalog_participe_present")
    if not participle.endswith("ant"):
        raise Refusal("input_shape")
    c.emit("catalog_gerondif", f"en {participle}", "catalog_participe_present")


# Etap 2 (decyzja 5): zamknięta lista słowo po słowie, zaakceptowana przez właściciela.
FR_ETRE = frozenset(
    "advenir aller arriver décéder devenir échoir intervenir mourir naître partir parvenir "
    "provenir redevenir renaître rester retomber revenir survenir tomber venir".split()
)
# Dwa posiłkowe zależnie od znaczenia/przechodniości: karta nie może zgadywać, decyduje AI.
FR_DUAL = frozenset(
    "accourir apparaître choir convenir déchoir demeurer descendre disparaître éclore entrer "
    "monter paraître passer réapparaître redescendre remonter rentrer reparaître repartir "
    "repasser ressortir ressusciter retourner sortir".split()
)


def _fr_auxiliary_key(lemma: str) -> str:
    return unicodedata.normalize("NFC", lemma).casefold().replace("î", "i").replace("û", "u")


_FR_ETRE_KEYS = frozenset(_fr_auxiliary_key(lemma) for lemma in FR_ETRE)
_FR_DUAL_KEYS = frozenset(_fr_auxiliary_key(lemma) for lemma in FR_DUAL)
_FR_PERSONS = ("je", "tu", "il", "nous", "vous", "ils")
_FR_FINITE_FORMS = (
    "present", "imparfait", "futur_simple", "conditionnel", "passe_simple", "subjonctif_present",
)
FR_AUX = {
    "avoir": {
        "passe_compose": ("ai", "as", "a", "avons", "avez", "ont"),
        "plus_que_parfait": ("avais", "avais", "avait", "avions", "aviez", "avaient"),
    },
    "être": {
        "passe_compose": ("suis", "es", "est", "sommes", "êtes", "sont"),
        "plus_que_parfait": ("étais", "étais", "était", "étions", "étiez", "étaient"),
    },
}


def fr_uses_dual_auxiliary(lemma: str) -> bool:
    return _fr_auxiliary_key(lemma.strip()) in _FR_DUAL_KEYS


def _fr_person_inputs(c: _Ctx) -> tuple[str, ...]:
    inputs = []
    for person in _FR_PERSONS:
        for tense in _FR_FINITE_FORMS:
            slot = f"catalog_{tense}_p_{person}"
            form = c.mapped.forms.get(slot)
            if form is None or form.applicability is False or slot in c.mapped.conflicts:
                continue
            try:
                c.form(slot)
            except Refusal:
                continue
            inputs.append(slot)
            break
        else:
            raise Refusal("person_paradigm_incomplete")
    return tuple(inputs)


def _fr_compound_aux(c: _Ctx) -> None:
    lemma = _fr_auxiliary_key(c.mapped.lemma)
    if lemma.startswith(("se ", "s'", "s’")):
        raise Refusal("pronominal")
    if fr_uses_dual_auxiliary(lemma):
        raise Refusal("dual_auxiliary")
    participle = c.form("catalog_participe_passe")
    if not participle.endswith(("é", "i", "u", "û", "is", "it", "t", "s")):
        raise Refusal("input_shape")
    person_inputs = _fr_person_inputs(c)
    aux = "être" if lemma in _FR_ETRE_KEYS else "avoir"
    for tense, forms in FR_AUX[aux].items():
        for person, a in zip(_FR_PERSONS, forms, strict=True):
            # Zgoda z podmiotem tylko przy être; rodzaj męski (decyzja 5), vous jak liczba mnoga.
            agree = aux == "être" and person in {"nous", "vous", "ils"}
            text = participle + "s" if agree and not participle.endswith(("s", "x")) else participle
            c.emit(
                f"catalog_{tense}_p_{person}", f"{a} {text}",
                "catalog_participe_passe", *person_inputs,
            )


_JA_REFUSED = frozenset(
    {"する", "来る", "くる", "くれる", "下さる", "くださる", "いらっしゃる", "おっしゃる", "なさる"}
)
_JA_E_ROW = dict(zip("うくぐすつぬぶむる", "えけげせてねべめれ", strict=True))


def _ja_imperative(c: _Ctx) -> None:
    lemma = c.mapped.lemma
    if lemma in _JA_REFUSED or lemma.endswith("する"):
        raise Refusal("irregular_or_honorific")
    potential = c.form("catalog_potential")
    if lemma.endswith("る") and potential == lemma[:-1] + "られる":
        c.emit("catalog_imperative", lemma[:-1] + "ろ", "catalog_potential")
        return
    if lemma.endswith("る") and (len(lemma) == 2 or lemma[-2] in "いきぎしちにびみりえけげせてねべめれ"):
        # Godan or ichidan with a ら-less potential (見れる, 食べれる) look the same: AI decides.
        raise Refusal("class_ambiguous")
    if lemma[-1] in _JA_E_ROW and potential == lemma[:-1] + _JA_E_ROW[lemma[-1]] + "る":
        c.emit("catalog_imperative", potential[:-1], "catalog_potential")
    else:
        raise Refusal("class_undetermined")


RULES: dict[str, dict[str, Callable[[_Ctx], None]]] = {
    "es": {"es.haber_compound": _es_haber_compound},
    "en": {
        "en.constructions": _en_constructions,
        "en.conditional_would": _en_conditional_would,
    },
    "pl": {
        "pl.past_person": _pl_past_person,
        "pl.conditional": _pl_conditional,
        "pl.future_imperfective": _pl_future_imperfective,
        "pl.aspect_absent": _pl_aspect_absent,
    },
    "de": {"de.futur_i": _de_futur_i},
    "fr": {"fr.gerondif": _fr_gerondif, "fr.compound_aux": _fr_compound_aux},
    "ja": {"ja.imperative": _ja_imperative},
}


def _valid_output(language: str, lemma: str, text: str) -> bool:
    if not is_real_form(text) or text != text.strip() or "  " in text:
        return False
    allowed = _SCRIPTS.get(language, frozenset({"LATIN"}))
    return _scripts(text) <= allowed and bool(_scripts(lemma) & allowed)


def _provenance(mapped: MappedInflection, inputs: Iterable[str], rule: str) -> tuple:
    out: list[Provenance] = []
    for name in inputs:
        values = [mapped.forms[name]] if name in mapped.forms else mapped.inputs.get(name) or []
        for value in values:
            for p in value.provenance:
                q = Provenance(
                    p.source, p.revision, p.sha256, p.license, p.url,
                    p.attribution, p.license_url, p.entry, rule,
                )  # fmt: skip
                if q not in out:
                    out.append(q)
    return tuple(out)


def apply_rules(
    mapped: MappedInflection, *, approved: Iterable[str] = APPROVED_RULES
) -> RuleResult:
    """Wynik po slotach; forma źródła ma pierwszeństwo, rozjazd jest tylko logowany."""
    result = RuleResult()
    language = mapped.language
    allowed = set(approved)
    category = get_manifest(language).inflection_grids.categories[mapped.pos]
    slots = {s.key: s for s in category.slots}
    for rule, fn in RULES.get(language, {}).items():
        if rule not in allowed or mapped.pos != "verb":
            continue
        ctx = _Ctx(mapped)
        try:
            fn(ctx)
        except Refusal as exc:
            result.refusals[rule] = exc.reason
        for slot in ctx.absent:
            result.absent.setdefault(slot, rule)
        for slot, (text, inputs) in ctx.out.items():
            spec = slots.get(slot)
            if spec is None or category.slot_applicability(spec, {}) is False:
                continue
            if not _valid_output(language, mapped.lemma, text):
                result.refusals.setdefault(rule, "invalid_output")
                continue
            source = mapped.forms.get(slot)
            if source is not None:
                if source.text.strip() != text:
                    result.mismatches.append(rule)
                    logger.info("inflection_rule rule_mismatch lang=%s rule=%s", language, rule)
                continue
            if slot in mapped.conflicts or slot in result.forms:
                continue
            result.forms[slot] = RuleForm(text, rule, inputs, _provenance(mapped, inputs, rule))
    return result

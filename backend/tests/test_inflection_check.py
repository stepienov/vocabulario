"""E-006/F-005/T-001: kontrola odmiany względem siatek F-002 i uzupełnianie tylko braków."""

from __future__ import annotations

import hashlib
import logging
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.core.config import get_settings
from app.lsp import enrichment as enrich_mod
from app.lsp.constants import SUPPORTED_L2_LANGS
from app.lsp.enrichment import (
    fetch_lsp_inflection,
    finish_side_jobs,
    has_required_inflection,
    run_lemma_enrichment,
)
from app.lsp.prompts import (
    build_inflection_gap_prompt_parts,
    build_inflection_prompt_parts,
)
from app.lsp.registry import get_manifest
from app.lsp.sense_binding import cover_ok, groups_from_rejections, parse_mismatches
from app.services import inflection_check as icheck
from app.services import inflection_mapping
from app.services.card_jobs import content_is_complete, content_is_learnable
from app.services.inflection_mapping import MappedForm, MappedInflection, Provenance
from app.services.inflection_rules import HABER
from app.services.inflection_sources import SourceUnavailableError, import_source
from tests.test_enrichment_pipeline import (
    _fake_related,
    _patch_meanings_finish,
    _similar,
)

GRIDS = [
    (code, name)
    for code in SUPPORTED_L2_LANGS
    for name in get_manifest(code).inflection_grids.categories
]


def _category(code: str, name: str):
    return get_manifest(code).inflection_grids.categories[name]


@pytest.mark.parametrize(("code", "name"), GRIDS)
def test_every_grid_reports_complete_partial_missing_and_unknown(code, name):
    category = _category(code, name)
    fields = icheck.category_fields(category)
    if category.state == "invariant":
        result = icheck.check_fields(category, fields, {"bogus": "x"})
        assert result.status == icheck.NOT_APPLICABLE
        assert result.unknown == ("bogus",)
        return

    full = {key: "x" for key in fields}
    assert icheck.check_fields(category, fields, full).status == icheck.COMPLETE

    dropped = next(iter(fields))
    partial = icheck.check_fields(category, fields, {k: v for k, v in full.items() if k != dropped})
    expected = icheck.PARTIAL if len(fields) > 1 else icheck.MISSING
    assert (partial.status, partial.missing) == (expected, (dropped,))

    empty = icheck.check_fields(category, fields, {})
    assert empty.status == icheck.MISSING
    assert set(empty.missing) == set(fields)

    with_unknown = icheck.check_fields(category, fields, {**full, "bogus": "x"})
    assert with_unknown.status == icheck.COMPLETE
    assert with_unknown.unknown == ("bogus",)

    if "paradigm" in category.features and "invariant" in category.features["paradigm"].values:
        invariant = icheck.check_fields(category, fields, {}, features={"paradigm": "invariant"})
        assert invariant.status == icheck.NOT_APPLICABLE


def test_plural_only_noun_does_not_require_singular_but_unknown_feature_does():
    category = _category("pl", "noun")
    fields = icheck.category_fields(category)
    plural_only = {"number_class": "plural_only", "paradigm": "inflecting"}
    known = icheck.check_fields(category, fields, {}, features=plural_only)
    assert "nominative_singular" in known.excluded
    assert "nominative_singular" not in known.missing
    assert "nominative_plural" in known.missing

    unknown = icheck.check_fields(category, fields, {})
    assert "nominative_singular" in unknown.missing
    assert not unknown.excluded


def test_declared_absent_form_differs_from_missing_data():
    category = _category("pl", "noun")
    fields = icheck.category_fields(category)
    values = {k: "x" for k in fields if k != "vocative_singular"}
    assert icheck.check_fields(category, fields, values).missing == ("vocative_singular",)
    declared = icheck.check_fields(category, fields, values, absent={"vocative_singular"})
    assert declared.status == icheck.COMPLETE
    assert declared.absent == ("vocative_singular",)
    assert icheck.check_fields(category, fields, {}, absent=set(fields)).status == icheck.MISSING


# --- przebieg z fałszywym źródłem i LLM ----------------------------------------------------

PROV = Provenance(
    source="unimorph-spa",
    revision="rev",
    sha256="0" * 64,
    license="CC-BY-SA-3.0",
    url="https://example.invalid/spa",
    attribution="UniMorph",
    license_url="https://creativecommons.org/licenses/by-sa/3.0/",
    entry="1",
)


@pytest.fixture
def enabled(monkeypatch, tmp_path):
    settings = get_settings()
    monkeypatch.setattr(settings, "inflection_check_langs", "es,ko,pl")
    monkeypatch.setattr(settings, "inflection_source_index", str(tmp_path / "index.sqlite"))
    return settings


def _fields(code="es"):
    return icheck.verb_fields(get_manifest(code))


def _source(forms: dict[str, str], *, code="es", calls: list | None = None):
    def lookup(index, language, lemma, pos, **kwargs):
        if calls is not None:
            calls.append((language, lemma, pos))
        result = MappedInflection(language, lemma, pos, 1, "conditional")
        for slot, text in forms.items():
            result.forms[slot] = MappedForm(text, [PROV], None)
        return result

    return lookup


def _all_slots(code="es", skip: set[str] = frozenset()) -> dict[str, str]:
    return {
        f.slot: f"form-{f.slot}"
        for f in _fields(code).fields.values()
        if f.slot not in skip
    }


def _profile(code="es"):
    return SimpleNamespace(app_lang="pl", learning_lang=code, cefr_level="A2")


def _llm(answer=None, *, side_effect=None, sense=None):
    llm = SimpleNamespace(
        generate_lsp_inflection=AsyncMock(),
        generate_lsp_inflection_gaps=AsyncMock(return_value=answer, side_effect=side_effect),
        generate_lsp_inflection_sense=AsyncMock(return_value={} if sense is None else sense),
    )
    async def profiles(**kwargs):
        response = llm.generate_lsp_inflection_sense.return_value
        if not isinstance(response, dict) or "meaning_features" not in response:
            return {"uncertain": True}
        return {
            "meaning_features": [
                {**entry, "singular": "singular", "plural": "plural"}
                for entry in response["meaning_features"]
            ]
        }
    llm.generate_lsp_noun_meaning_profiles = AsyncMock(side_effect=profiles)
    return llm


def _requested(llm) -> list[str]:
    return llm.generate_lsp_inflection_gaps.await_args.kwargs["requested"]


def _en_participle_fields() -> list[str]:
    """Past and participle slots. A source table for these is not a meaning decision."""
    return [
        key
        for key, field in _fields("en").fields.items()
        if field.tense in {"past_simple", "present_perfect", "past_perfect"}
        or field.nf == "past_participle"
    ]


def _en_sense_forms(past: str, participle: str) -> dict[str, str]:
    forms = {}
    for key in _en_participle_fields():
        field = _fields("en").fields[key]
        if field.tense == "past_simple":
            forms[key] = past
        elif field.tense == "present_perfect":
            forms[key] = f"{'has' if field.person == 'he_she_it' else 'have'} {participle}"
        elif field.tense == "past_perfect":
            forms[key] = f"had {participle}"
        else:
            forms[key] = participle
    return forms


def _en_source(past: str, participle: str) -> dict[str, str]:
    forms = _all_slots("en")
    for key, value in _en_sense_forms(past, participle).items():
        forms[_fields("en").fields[key].slot] = value
    return forms


@pytest.mark.asyncio
@pytest.mark.parametrize(("code", "name"), [
    (code, name) for code, name in GRIDS
    if name != "verb" and _category(code, name).state != "invariant"
    and _category(code, name).slots
])
async def test_full_ai_nonverb_grids_can_reach_ready(monkeypatch, enabled, code, name):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    category = _category(code, name)
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "forms": {slot.key: f"form-{slot.key}" for slot in category.slots}
    }
    inf = await fetch_lsp_inflection(llm, _profile(code), "lemma", name)
    assert has_required_inflection(
        {"inflection": inf}, pos=name, lemma="lemma", learning_lang=code
    )


@pytest.mark.asyncio
async def test_bad_german_source_paradigm_is_requested_from_ai(monkeypatch, enabled, tmp_path):
    monkeypatch.setattr(enabled, "inflection_check_langs", "de")
    artifact = tmp_path / "german.tsv"
    artifact.write_text(
        "erlöschen\tlöschen\tV;NFIN\t-\n"
        "erlöschen\tlöschte\tV;IND;PST;1;SG\t-\n"
        "erlöschen\tgelöscht\tV;V.PTCP;PST\t-\n",
        encoding="utf-8",
    )
    import_source(
        tmp_path / "index.sqlite",
        "morphynet-deu",
        artifact,
        sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
    )
    llm = _llm({"forms": {"tenses/prateritum/ich": "erlosch"}})
    inf = await fetch_lsp_inflection(llm, _profile("de"), "erlöschen", "verb")
    assert "tenses/prateritum/ich" in _requested(llm)
    assert inf["check"]["source_forms"] == 0
    assert inf["verbs"]["tenses"]["prateritum"]["ich"] == "erlosch"
    assert inf["provenance"]["tenses/prateritum/ich"]["source"] == "ai"


@pytest.mark.asyncio
async def test_ambiguous_spanish_source_conflict_stays_unresolved(
    monkeypatch, enabled, tmp_path
):
    monkeypatch.setitem(inflection_mapping.QUALIFIED_SOURCES, "es", ("unimorph-spa",))
    artifact = tmp_path / "spanish.tsv"
    artifact.write_text(
        "freír\tfrías\tV;SBJV;PRS;2;SG;INFM\n"
        "freír\tfrias\tV;SBJV;PRS;2;SG;INFM\n",
        encoding="utf-8",
    )
    import_source(
        tmp_path / "index.sqlite",
        "unimorph-spa",
        artifact,
        sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
    )
    llm = _llm({"forms": {"tenses/presente_subjuntivo/tú": "frías"}})
    source_lookup = enrich_mod.lookup_mapped_inflection
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}))
    previous = await fetch_lsp_inflection(llm, _profile(), "freír", "verb")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", source_lookup)
    inf = await fetch_lsp_inflection(
        llm, _profile(), "freír", "verb", previous=previous
    )
    conflict_key = "tenses/presente_subjuntivo/tú"
    assert conflict_key in _requested(llm)
    assert conflict_key not in inf["check"].get("unresolved", [])
    assert inf["verbs"]["tenses"]["presente_subjuntivo"]["tú"] == "frías"
    assert inf["provenance"][conflict_key]["source"] == "ai"
    assert inf["provenance"][conflict_key]["arbitrated"] == "source_disagreement"


def test_inflection_gap_prompt_treats_uncertainty_as_missing_not_absent():
    static, dynamic = build_inflection_gap_prompt_parts(
        get_manifest("es"),
        lemma="freír",
        pos="verb",
        app_lang="pl",
        known={"tenses/presente/yo": "frío"},
        requested=[("tenses/presente_subjuntivo/tú", "presente subjuntivo · tú")],
    )
    assert "Preserve them exactly; never" in static
    assert "If uncertain, omit that key" in static
    assert "Rarity, awkwardness, or a usage note is not" in static
    assert "Card meanings (L1): unavailable" in dynamic
    assert "Known forms:" in dynamic
    assert "freír" in dynamic


def test_full_inflection_prompt_requires_exact_person_grid_keys():
    static, _ = build_inflection_prompt_parts(
        get_manifest("pt-br"), lemma="fazer", pos="verb", app_lang="pl"
    )

    assert "Use ONLY the exact person keys from the applicable Person Grid" in static
    assert "Do not invent aliases or" in static
    assert "combine multiple people into one key." in static
    assert "pt_br_5: eu, tu, ele, nós, eles" in static


def test_full_russian_prompt_requests_explicit_aspect_without_guessing():
    static, _ = build_inflection_prompt_parts(
        get_manifest("ru"), lemma="сказать", pos="verb", app_lang="pl"
    )
    assert '"features": {"aspect": "perfective|imperfective|unknown"}' in static
    assert "use unknown when unsure" in static


def test_french_prompts_use_the_approved_compound_agreement():
    manifest = get_manifest("fr")
    _, full = build_inflection_prompt_parts(manifest, lemma="passer", pos="verb", app_lang="pl")
    _, gaps = build_inflection_gap_prompt_parts(
        manifest, lemma="passer", pos="verb", app_lang="pl", known={}, requested=[]
    )
    assert "nous, vous and ils are plural" in full
    assert "nous, vous and ils are plural" in gaps


@pytest.mark.parametrize(
    ("language", "lemma", "guidance"),
    [
        ("fr", "clore", "Larousse marks the imparfait"),
        ("fr", "falloir", "SOURCE DISAGREEMENT"),
        ("ja", "ある", "Teaching materials do not recommend a potential form"),
        ("pl", "móc", "WSJP marks the imperative as unused"),
        ("pl", "pójść", "the imperative of pójść is pójdź, pójdźmy, pójdźcie"),
        ("pl", "potrafić", "prefer the simple future"),
        ("ru", "победить", "Do not invent я побежу/победю"),
    ],
)
def test_prompts_do_not_carry_lemma_exception_lists(language, lemma, guidance):
    manifest = get_manifest(language)
    full_static, full_dynamic = build_inflection_prompt_parts(
        manifest, lemma=lemma, pos="verb", app_lang="pl"
    )
    gap_static, gap_dynamic = build_inflection_gap_prompt_parts(
        manifest,
        lemma=lemma,
        pos="verb",
        app_lang="pl",
        known={},
        requested=[("tenses/example/person", "example")],
    )
    for text in (full_static, full_dynamic, gap_static, gap_dynamic):
        assert guidance not in text


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("language", "lemma", "field_key", "reason"),
    [
        ("fr", "clore", "tenses/imparfait/je", "larousse_inusite"),
        ("fr", "falloir", "non_finite/gerondif", "source_disagreement"),
    ],
)
async def test_known_french_quality_conflicts_remain_unresolved(
    monkeypatch, enabled, language, lemma, field_key, reason
):
    monkeypatch.setattr(enabled, "inflection_check_langs", language)
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code=language))
    llm = _llm({"forms": {field_key: "unsafe-form"}})

    inf = await fetch_lsp_inflection(llm, _profile(language), lemma, "verb")

    assert field_key in _requested(llm)
    assert field_key not in inf["check"].get("unresolved", [])
    assert reason not in inf["check"].get("unresolved_reasons", {}).values()
    assert inf["provenance"][field_key]["source"] == "ai"


@pytest.mark.asyncio
@pytest.mark.parametrize("lemma", ["ある", "有る", "在る"])
async def test_japanese_aru_potential_stays_unresolved_in_source_and_retries(
    monkeypatch, enabled, lemma
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    forms = {slot: "あ" for slot in _all_slots("ja")}
    forms["catalog_potential"] = "あれる"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="ja"))
    llm = _llm({"forms": {"tenses/potential/form": "あれる"}})

    inf = await fetch_lsp_inflection(llm, _profile("ja"), lemma, "verb")
    potential = "tenses/potential/form"
    assert potential not in inf["check"].get("unresolved", [])
    assert potential not in inf["check"]["missing"]
    assert icheck.values_from_verbs(_fields("ja"), inf["verbs"])[potential] == "あれる"
    assert inf["check"]["status"] == icheck.COMPLETE
    llm.generate_lsp_inflection_gaps.assert_not_awaited()

    retried = await fetch_lsp_inflection(llm, _profile("ja"), lemma, "verb", previous=inf)
    assert icheck.values_from_verbs(_fields("ja"), retried["verbs"])[potential] == "あれる"
    llm.generate_lsp_inflection_gaps.assert_not_awaited()

    legacy = {
        "verbs": {"tenses": {"jisho": {"form": "ある"}, "potential": {"form": "あれる"}}},
        "check": {
            "language": "ja",
            "lemma": lemma,
            "pos": "verb",
            "status": icheck.COMPLETE,
            "quality_guard": enrich_mod._QUALITY_GUARD,
        },
        "provenance": {potential: {"source": icheck.AI_SOURCE}},
    }
    assert not has_required_inflection({"inflection": legacy}, pos="verb", lemma=lemma, learning_lang="ja")

    def unavailable(*args, **kwargs):
        raise SourceUnavailableError("test source unavailable")

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", unavailable)
    failed = await fetch_lsp_inflection(llm, _profile("ja"), lemma, "verb", previous=legacy)
    assert failed["check"]["source_error"] is True
    assert potential not in failed["check"].get("unresolved", [])
    llm.generate_lsp_inflection_gaps.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("checked", [True, False])
async def test_unused_polish_moc_imperative_is_excluded_not_absent(
    monkeypatch, enabled, checked
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "pl" if checked else "")
    fields = _fields("pl")
    imperative = {
        key for key, field in fields.fields.items() if field.tense == "tryb_rozkazujacy"
    }
    forms = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    forms.update({
        "tenses/tryb_rozkazujacy/ty": "móż",
        "tenses/tryb_rozkazujacy/my": "móżmy",
        "tenses/tryb_rozkazujacy/wy": "móżcie",
        "non_finite/imieslow_przeszly": "mógł",
        "non_finite/imieslow_przyszly": "mogąc",
    })
    llm = _llm()
    if checked:
        monkeypatch.setattr(
            enrich_mod,
            "lookup_mapped_inflection",
            _source({fields.fields[key].slot: value for key, value in forms.items()}, code="pl"),
        )
    else:
        llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, forms)}

    inf = await fetch_lsp_inflection(llm, _profile("pl"), "móc", "verb")
    values = icheck.values_from_verbs(fields, inf["verbs"])

    assert len(imperative) == 3
    assert values["tenses/tryb_rozkazujacy/ty"] == "móż"
    assert not imperative.intersection(inf["check"].get("excluded", []))
    assert "non_finite/imieslow_przeszly" in inf["check"]["missing"]
    assert "non_finite/imieslow_przeszly" not in inf["check"].get("excluded", [])
    assert inf["check"]["status"] != icheck.COMPLETE
    assert not has_required_inflection({"inflection": inf}, pos="verb", lemma="móc", learning_lang="pl")
    if checked:
        assert "non_finite/imieslow_przeszly" in _requested(llm)

    stale = {"inflection": inf, "conjugation": {"tenses": {"tryb_rozkazujacy": {"ty": "móż"}}}}
    assert not has_required_inflection(stale, pos="verb", lemma="móc", learning_lang="pl")
    stale = {"inflection": inf, "conjugation": {"non_finite": {"imieslow_przeszly": "mógł"}}}
    assert not has_required_inflection(stale, pos="verb", lemma="móc", learning_lang="pl")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("lemma", "gloss", "source_past", "source_participle", "past", "participle"),
    [
        ("lie", "leżeć", "lay", "lain", "lay", "lain"),
        ("lie", "kłamać", "lay", "lain", "lied", "lied"),
        ("hang", "wieszać przedmiot", "hung", "hung", "hung", "hung"),
        ("hang", "powiesić skazanego", "hung", "hung", "hanged", "hanged"),
    ],
)
async def test_sense_dependent_english_forms_use_context_not_unsensed_source(
    monkeypatch, enabled, lemma, gloss, source_past, source_participle, past, participle
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source(_en_source(source_past, source_participle), code="en"),
    )
    expected = _en_sense_forms(past, participle)
    source_forms = _en_sense_forms(source_past, source_participle)
    rejected = [key for key, form in expected.items() if source_forms[key] != form]
    sense = (
        {
            "mismatches": [
                {
                    "meaning": 0,
                    "reject": rejected,
                    "forms": {key: expected[key] for key in rejected},
                }
            ]
        }
        if rejected
        else {}
    )
    llm = _llm(sense=sense)

    inf = await fetch_lsp_inflection(
        llm, _profile("en"), lemma, "verb", meaning_context=[gloss]
    )
    values = icheck.values_from_verbs(_fields("en"), inf["verbs"])
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection_sense.assert_awaited()
    assert gloss in llm.generate_lsp_inflection_sense.await_args.kwargs["prompt_dynamic"]
    assert {key: values[key] for key in expected} == expected
    if rejected:
        assert all(inf["provenance"][key]["source"] == "ai" for key in rejected)
    else:
        assert all(inf["provenance"][key]["source"] != "ai" for key in expected)
    assert inf["check"]["status"] == icheck.COMPLETE
    assert inf["check"].get("unresolved") == []

    content = {"meanings": [{"gloss_l1": gloss}], "inflection": inf, "conjugation": inf["verbs"]}
    assert has_required_inflection(content, pos="verb", lemma=lemma, learning_lang="en")
    content["meanings"] = [{"gloss_l1": "inne znaczenie"}]
    assert not has_required_inflection(content, pos="verb", lemma=lemma, learning_lang="en")


@pytest.mark.asyncio
async def test_english_sense_retry_requires_same_context_and_rejects_null(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(_en_source("lay", "lain")))
    llm = _llm(sense={})
    first = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=["leżeć"]
    )
    same = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", previous=first, meaning_context=["leżeć"]
    )
    assert llm.generate_lsp_inflection_sense.await_count == 1
    assert same["verbs"] == first["verbs"]

    lied = _en_sense_forms("lied", "lied")
    llm.generate_lsp_inflection_sense.return_value = {
        "mismatches": [{"meaning": 0, "reject": list(lied), "forms": lied}]
    }
    changed = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", previous=first, meaning_context=["kłamać"]
    )
    values = icheck.values_from_verbs(_fields("en"), changed["verbs"])
    assert llm.generate_lsp_inflection_sense.await_count == 2
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert values["tenses/past_simple/I"] == "lied"
    assert values["non_finite/past_participle"] == "lied"
    assert changed["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
@pytest.mark.parametrize("context", [None, [], ["leżeć", "kłamać"]])
async def test_english_ambiguous_context_keeps_sense_fields_hidden(monkeypatch, enabled, context):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(_en_source("lay", "lain")))
    llm = _llm({"forms": _en_sense_forms("lay", "lain")})
    inf = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=context
    )
    values = icheck.values_from_verbs(_fields("en"), inf["verbs"])
    assert values["tenses/past_simple/I"] == "lay"
    assert values["non_finite/past_participle"] == "lain"
    assert not inf["check"].get("unresolved")
    assert inf["check"]["status"] == icheck.COMPLETE
    if context:
        llm.generate_lsp_inflection_sense.assert_awaited()
        assert inf["check"]["sense_binding"]["groups"] == [[0, 1]]
    else:
        llm.generate_lsp_inflection_sense.assert_not_awaited()


@pytest.mark.asyncio
async def test_english_source_conflict_does_not_get_resolved_by_ai(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")

    def conflicting(index, language, lemma, pos):
        mapped = _source(_en_source("lay", "lain"))(index, language, lemma, pos)
        mapped.conflicts["catalog_past_participle"] = [
            MappedForm("lain", [PROV], None), MappedForm("lied", [PROV], None)
        ]
        return mapped

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", conflicting)
    llm = _llm({"forms": {"non_finite/past_participle": "lied"}})
    inf = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=["kłamać"]
    )
    assert "non_finite/past_participle" in _requested(llm)
    assert inf["verbs"]["non_finite"]["past_participle"] == "lied"
    assert "non_finite/past_participle" not in inf["check"].get("unresolved", [])
    assert inf["provenance"]["non_finite/past_participle"]["arbitrated"] == "source_disagreement"


@pytest.mark.asyncio
async def test_english_source_error_does_not_restore_stale_sense_forms(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    values = {**_en_sense_forms("lay", "lain"), "tenses/present_simple/I": "lie"}
    previous = {
        "verbs": icheck.verbs_from_values(_fields("en"), values),
        "check": {
            "language": "en", "lemma": "lie", "pos": "verb",
            "category": "verb", "source_mode": "sources",
            "grid_version": get_manifest("en").inflection_grids.version,
        },
        "provenance": {key: {"source": "ai"} for key in values},
    }

    def broken(*args, **kwargs):
        raise SourceUnavailableError("missing index")

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", broken)
    llm = _llm()
    inf = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", previous=previous, meaning_context=["kłamać"]
    )
    kept = icheck.values_from_verbs(_fields("en"), inf["verbs"])
    assert kept["tenses/present_simple/I"] == "lie"
    assert kept["tenses/past_simple/I"] == "lay"
    assert inf["check"]["status"] == icheck.SOURCE_ERROR
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection_sense.assert_not_awaited()


@pytest.mark.asyncio
async def test_full_ai_and_legacy_cache_enforce_english_sense_guard(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("en")
    full = {key: "form" for key in fields.fields}
    full.update(_en_sense_forms("lied", "lied"))
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, full)}
    inf = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=["kłamać"]
    )
    card = {"meanings": [{"gloss_l1": "kłamać"}], "inflection": inf, "conjugation": inf["verbs"]}
    assert has_required_inflection(card, pos="verb", lemma="lie", learning_lang="en")

    saved_binding = inf["check"].pop("sense_binding")
    assert not has_required_inflection(card, pos="verb", lemma="lie", learning_lang="en")
    inf["check"]["sense_binding"] = saved_binding
    card["conjugation"] = {"tenses": {"past_simple": {"I": "lay"}}}
    assert not has_required_inflection(card, pos="verb", lemma="lie", learning_lang="en")

    ambiguous = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=["leżeć", "kłamać"]
    )
    assert ambiguous["check"]["status"] == icheck.COMPLETE
    assert ambiguous["check"]["sense_binding"]["decision"] == "generated"
    assert ambiguous["check"]["sense_binding"]["groups"] == [[0, 1]]


@pytest.mark.asyncio
async def test_full_ai_split_variants_are_reused_or_regenerated_if_corrupt(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("en")
    base = {key: "form" for key in fields.fields}
    lying = {**base, **_en_sense_forms("lay", "lain")}
    fibbing = {**base, **_en_sense_forms("lied", "lied")}
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, lying),
        "variants": [{"meanings": [1], "verbs": icheck.verbs_from_values(fields, fibbing)}],
    }
    glosses = ["leżeć", "kłamać"]
    first = await fetch_lsp_inflection(llm, _profile("en"), "lie", "verb", meaning_context=glosses)
    reused = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", previous=first, meaning_context=glosses
    )
    assert reused["check"]["sense_binding"]["groups"] == [[0], [1]]
    assert reused["inflection_variants"] == first["inflection_variants"]
    assert llm.generate_lsp_inflection.await_count == 1
    corrupted = deepcopy(first)
    corrupted["inflection_variants"][0]["inflection"]["verbs"] = {}
    repaired = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", previous=corrupted, meaning_context=glosses
    )
    assert llm.generate_lsp_inflection.await_count == 2
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, repaired, _profile("en")
    )
    assert has_required_inflection(card, pos="verb", lemma="lie", learning_lang="en")


@pytest.mark.asyncio
async def test_full_ai_noun_variants_cover_noncontiguous_meanings(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm(sense={
        "mismatches": [{
            "meaning": 1, "reject": ["nominative_plural"],
            "forms": {"nominative_plural": "otras"},
        }],
        "meaning_features": [
            {"meaning": index, "gender": "fem"} for index in range(3)
        ],
    })
    llm.generate_lsp_inflection.return_value = {
        "forms": {"nominative_singular": "casa", "nominative_plural": "casas"},
        "features": {"gender": "fem"},
        "variants": [{
            "meanings": [1],
            "forms": {"nominative_singular": "casa", "nominative_plural": "otras"},
            "features": {"gender": "fem"},
        }],
    }
    glosses = ["a", "b", "c"]
    inf = await fetch_lsp_inflection(llm, _profile(), "casa", "noun", meaning_context=glosses)
    assert inf["check"]["sense_binding"]["groups"] == [[0, 2], [1]]
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile()
    )
    assert has_required_inflection(card, pos="noun", lemma="casa", learning_lang="es")


@pytest.mark.asyncio
async def test_full_ai_noun_verifier_corrects_primary_gender_and_forms(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm(sense={
        "mismatches": [
            {"meaning": 0, "reject": ["nominative_singular"],
             "forms": {"nominative_singular": "der Band"}},
            {"meaning": 1, "reject": ["nominative_plural"],
             "forms": {"nominative_plural": "Bänder"}},
        ],
        "meaning_features": [
            {"meaning": 0, "gender": "masc"}, {"meaning": 1, "gender": "neut"},
        ],
    })
    forms = {slot.key: f"form-{slot.key}" for slot in _category("de", "noun").slots}
    forms.update({"nominative_singular": "das Band", "nominative_plural": "Bände"})
    llm.generate_lsp_inflection.return_value = {"forms": forms, "features": {"gender": "neut"}}
    glosses = ["tom", "wstążka"]
    inf = await fetch_lsp_inflection(llm, _profile("de"), "Band", "noun", meaning_context=glosses)
    assert inf["check"]["features"]["gender"] == "masc"
    assert inf["forms"]["nominative_singular"] == "der Band"
    assert inf["inflection_variants"][0]["inflection"]["check"]["features"]["gender"] == "neut"
    assert inf["inflection_variants"][0]["inflection"]["forms"]["nominative_plural"] == "Bänder"
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile("de")
    )
    assert has_required_inflection(card, pos="noun", lemma="Band", learning_lang="de")


@pytest.mark.asyncio
async def test_noun_gender_conflict_between_independent_profile_and_verifier_fails_closed(
    monkeypatch, enabled,
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm(sense={
        "mismatches": [],
        "meaning_features": [
            {"meaning": 0, "gender": "neut"},
            {"meaning": 1, "gender": "neut"},
        ],
    })
    llm.generate_lsp_noun_meaning_profiles.side_effect = None
    llm.generate_lsp_noun_meaning_profiles.return_value = {
        "meaning_features": [
            {"meaning": 0, "gender": "masc", "singular": "der Band", "plural": "die Bände"},
            {"meaning": 1, "gender": "neut", "singular": "das Band", "plural": "die Bänder"},
        ],
    }
    llm.generate_lsp_inflection.return_value = {
        "forms": {slot.key: f"form-{slot.key}" for slot in _category("de", "noun").slots},
        "features": {"gender": "neut"},
    }
    glosses = ["tom książki", "wstążka"]
    inf = await fetch_lsp_inflection(llm, _profile("de"), "Band", "noun", meaning_context=glosses)
    assert inf["check"]["sense_error"]
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile("de")
    )
    assert not has_required_inflection(card, pos="noun", lemma="Band", learning_lang="de")
    assert "der Band" not in llm.generate_lsp_noun_meaning_profiles.await_args.kwargs["prompt_dynamic"]
    assert "der Band" not in llm.generate_lsp_inflection_sense.await_args.kwargs["prompt_dynamic"]


@pytest.mark.asyncio
async def test_full_ai_malformed_noun_variant_fails_closed(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "forms": {"nominative_singular": "casa", "nominative_plural": "casas"},
        "variants": [{"forms": {"nominative_plural": "otras"}}],
    }
    glosses = ["a", "b"]
    inf = await fetch_lsp_inflection(llm, _profile(), "casa", "noun", meaning_context=glosses)
    assert inf["check"]["sense_error"]
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile()
    )
    assert not has_required_inflection(card, pos="noun", lemma="casa", learning_lang="es")


@pytest.mark.asyncio
@pytest.mark.parametrize("lemma", ["passer", "paraitre"])
async def test_french_dual_auxiliary_reuses_only_matching_single_sense(monkeypatch, enabled, lemma):
    monkeypatch.setattr(enabled, "inflection_check_langs", "fr")
    fields = _fields("fr")
    compound_fields = {
        key for key, field in fields.fields.items()
        if field.tense in {"passe_compose", "plus_que_parfait"}
    }
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection", _source(_all_slots("fr"), code="fr")
    )
    second_forms = {key: f"second-{key}" for key in compound_fields}
    llm = _llm(sense={})

    first = await fetch_lsp_inflection(
        llm, _profile("fr"), lemma, "verb", meaning_context=["pierwsze znaczenie"]
    )
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection_sense.assert_awaited_once()
    assert all(first["provenance"][key]["source"] != "ai" for key in compound_fields)
    card = {"meanings": [{"gloss_l1": "pierwsze znaczenie"}], "inflection": first}
    assert has_required_inflection(card, pos="verb", lemma=lemma, learning_lang="fr")

    same = await fetch_lsp_inflection(
        llm, _profile("fr"), lemma, "verb", previous=first, meaning_context=["pierwsze znaczenie"]
    )
    assert llm.generate_lsp_inflection_sense.await_count == 1
    assert icheck.values_from_verbs(fields, same["verbs"]) == icheck.values_from_verbs(
        fields, first["verbs"]
    )

    llm.generate_lsp_inflection_sense.return_value = {
        "mismatches": [{"meaning": 0, "reject": sorted(compound_fields), "forms": second_forms}]
    }
    changed = await fetch_lsp_inflection(
        llm, _profile("fr"), lemma, "verb", previous=first, meaning_context=["drugie znaczenie"]
    )
    assert llm.generate_lsp_inflection_sense.await_count == 2
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert {
        key: value for key, value in icheck.values_from_verbs(fields, changed["verbs"]).items()
        if key in compound_fields
    } == second_forms
    assert all(
        changed["provenance"][key]["arbitrated"] == "sense_mismatch" for key in compound_fields
    )

    llm.generate_lsp_inflection_sense.return_value = {}
    ambiguous = await fetch_lsp_inflection(
        llm,
        _profile("fr"),
        lemma,
        "verb",
        meaning_context=["pierwsze znaczenie", "drugie znaczenie"],
    )
    assert compound_fields <= set(icheck.values_from_verbs(fields, ambiguous["verbs"]))
    assert not ambiguous["check"].get("unresolved")
    assert ambiguous["check"]["sense_binding"]["groups"] == [[0, 1]]
    assert ambiguous["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
async def test_full_french_dual_auxiliary_blocks_ambiguous_and_legacy_sense(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("fr")
    compound_fields = {
        key for key, field in fields.fields.items()
        if field.tense in {"passe_compose", "plus_que_parfait"}
    }
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, {key: "form" for key in fields.fields})
    }
    ambiguous = await fetch_lsp_inflection(
        llm, _profile("fr"), "passer", "verb", meaning_context=["przejść", "przekazać"]
    )
    values = icheck.values_from_verbs(fields, ambiguous["verbs"])
    assert compound_fields <= set(values)
    assert not ambiguous["check"].get("unresolved")
    assert ambiguous["check"]["status"] == icheck.COMPLETE
    assert ambiguous["check"]["sense_binding"]["groups"] == [[0, 1]]
    card = {
        "meanings": [{"gloss_l1": "przejść"}, {"gloss_l1": "przekazać"}],
        "inflection": ambiguous,
    }
    assert has_required_inflection(card, pos="verb", lemma="passer", learning_lang="fr")
    ambiguous["check"].pop("sense_binding")
    assert not has_required_inflection(card, pos="verb", lemma="passer", learning_lang="fr")


@pytest.mark.asyncio
async def test_gramota_absent_future_first_person_is_not_requested(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ru")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code="ru"))
    llm = _llm({"forms": {}})
    field_key = "tenses/budushchee/ya"

    inf = await fetch_lsp_inflection(llm, _profile("ru"), "победить", "verb")

    assert field_key in _requested(llm)
    assert field_key not in inf["check"]["absent"]
    assert field_key in inf["check"]["missing"]
    assert inf["provenance"].get(field_key, {}).get("source") != "gramota.ru"
    present = {key for key in _fields("ru").fields if key.startswith("tenses/nastoyashchee/")}
    assert len(present) == 6
    assert not present.intersection(inf["check"]["excluded"])
    assert present <= set(_requested(llm))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("language", "lemma", "verbs", "blocked", "kept"),
    [
        (
            "fr",
            "clore",
            {
                "tenses": {
                    "present": {"je": "clos"},
                    "imparfait": {"je": "closais", "tu": "closais", "unexpected": "closait"},
                },
                "non_finite": {"infinitif": "clore"},
            },
            {"tenses/imparfait/je", "tenses/imparfait/tu", "tenses/imparfait/unexpected"},
            "tenses/present/je",
        ),
        (
            "fr",
            "falloir",
            {
                "tenses": {"present": {"il": "faut"}},
                "non_finite": {"infinitif": "falloir", "gerondif": "en fallant"},
            },
            {"non_finite/gerondif"},
            "tenses/present/il",
        ),
        (
            "ja",
            "ある",
            {
                "tenses": {
                    "jisho": {"form": "ある"},
                    "potential": {"form": "あれる"},
                },
                "non_finite": {"te": "あって"},
            },
            {"tenses/potential/form"},
            "tenses/jisho/form",
        ),
        (
            "ru",
            "победить",
            {
                "tenses": {
                    "budushchee": {"ya": "побежу", "я": "побежу", "ty": "победишь"},
                    "nastoyashchee": {"ya": "побежу"},
                },
                "non_finite": {"infinitiv": "победить"},
            },
            {"tenses/budushchee/ya", "tenses/budushchee/я", "tenses/nastoyashchee/ya"},
            "tenses/budushchee/ty",
        ),
    ],
)
async def test_full_ai_rejects_known_bad_fields_without_delaying_learning(
    monkeypatch, enabled, language, lemma, verbs, blocked, kept
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}
    profile = _profile(language)

    inf = await fetch_lsp_inflection(llm, profile, lemma, "verb")
    values = icheck.values_from_verbs(_fields(language), inf["verbs"])
    unknown = {key for key in blocked if key not in _fields(language).fields}
    kept_forms = blocked - unknown
    assert kept_forms <= set(values)
    assert not unknown.intersection(values)
    assert kept in values
    assert inf["check"]["status"] == icheck.PARTIAL
    assert not inf["check"].get("unresolved")
    assert inf["provenance"].get("tenses/budushchee/ya", {}).get("source") != "gramota.ru"

    card = enrich_mod.merge_side_jobs(
        {
            "lemma": lemma,
            "pos": "verb",
            "language": language,
            "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        },
        _similar(),
        inf,
        profile,
    )
    assert kept_forms <= set(
        icheck.values_from_verbs(_fields(language), card["conjugation"])
    )
    assert content_is_learnable(card)
    assert not content_is_complete(card, learning_lang=language)
    card["meanings"][0]["examples"] = []
    assert not content_is_learnable(card)


@pytest.mark.asyncio
async def test_pt_br_conflicting_person_aliases_cannot_complete_grid_or_block_learning(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pt-br")
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    missing_key = "tenses/presente/tu"
    values.pop(missing_key)
    verbs = icheck.verbs_from_values(fields, values)
    verbs["tenses"]["presente"]["voce_ele_ela"] = "forma-alias"
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    inflection = await fetch_lsp_inflection(
        llm, _profile("pt-br"), "fazer", "verb"
    )

    assert inflection["check"]["quality_guard"] == enrich_mod._QUALITY_GUARD
    assert inflection["check"]["features"]["regional_variant"] == "pt_br"
    assert inflection["check"]["status"] == icheck.PARTIAL
    assert missing_key in inflection["check"]["missing"]
    assert "tenses/presente/ele" in inflection["check"]["missing"]
    assert (
        inflection["check"]["unresolved_reasons"]["tenses/presente/ele"]
        == "person_alias_conflict"
    )
    assert "tenses/presente/voce_ele_ela" in inflection["check"]["unknown"]
    assert "voce_ele_ela" not in inflection["verbs"]["tenses"]["presente"]

    card = enrich_mod.merge_side_jobs(
        {
            "lemma": "fazer",
            "pos": "verb",
            "language": "pt-br",
            "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        },
        _similar(),
        inflection,
        _profile("pt-br"),
    )
    assert content_is_learnable(card)
    assert not content_is_complete(card, learning_lang="pt-br")

    llm.generate_lsp_inflection_gaps.return_value = {
        "forms": {missing_key: "uzupelniona", "tenses/presente/ele": "arbitrary"}
    }
    retried = await fetch_lsp_inflection(
        llm, _profile("pt-br"), "fazer", "verb", previous=inflection
    )
    assert missing_key in _requested(llm)
    assert "tenses/presente/ele" in _requested(llm)
    assert "tenses/presente/ele" not in retried["check"].get("unresolved_reasons", {})
    assert retried["verbs"]["tenses"]["presente"]["ele"] == "arbitrary"
    assert retried["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": retried}, pos="verb", lemma="fazer", learning_lang="pt-br"
    )


@pytest.mark.asyncio
async def test_pt_br_full_ai_maps_unambiguous_brazilian_person_aliases(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pt-br")
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    verbs = icheck.verbs_from_values(fields, values)

    present = verbs["tenses"]["presente"]
    third_singular = present.pop("ele")
    present["voce_ele_ela"] = third_singular
    present["a_gente"] = third_singular
    present["nos"] = present.pop("nós")
    verbs["tenses"]["preterito_perfeito"]["voces_eles_elas"] = verbs["tenses"][
        "preterito_perfeito"
    ].pop("eles")
    imperative = verbs["tenses"]["imperativo"]
    imperative["voce"] = imperative.pop("você")
    personal_infinitive = verbs["tenses"]["infinitivo_pessoal"]
    personal_infinitive["a_gente"] = personal_infinitive.pop("ele")

    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}
    inflection = await fetch_lsp_inflection(
        llm, _profile("pt-br"), "fazer", "verb"
    )
    card = enrich_mod.merge_side_jobs(
        {
            "lemma": "fazer",
            "pos": "verb",
            "language": "pt-br",
            "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        },
        _similar(),
        inflection,
        _profile("pt-br"),
    )

    assert inflection["check"]["status"] == icheck.COMPLETE
    assert inflection["check"]["unknown"] == []
    assert inflection["verbs"]["tenses"]["presente"]["ele"] == third_singular
    assert inflection["verbs"]["tenses"]["presente"]["nós"] == values[
        "tenses/presente/nós"
    ]
    assert inflection["verbs"]["ui_meta"]["person_labels"]["ele"] == (
        "você/ele/ela/a gente"
    )
    assert inflection["verbs"]["ui_meta"]["person_labels"]["eles"] == (
        "vocês/eles/elas"
    )
    assert has_required_inflection(
        card, pos="verb", lemma="fazer", learning_lang="pt-br"
    )


@pytest.mark.asyncio
async def test_pt_br_full_ai_exact_grid_can_be_ready(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    manifest = get_manifest("pt-br")
    fields = _fields("pt-br")
    assert len(fields.fields) == 41
    assert "tenses/infinitivo_pessoal/tu" in fields.fields
    assert not any("/vós" in key for key in fields.fields)
    assert all(
        "infinitivo_pessoal" in labels for labels in manifest.ui_labels.values()
    )
    verbs = icheck.verbs_from_values(
        fields, {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    )
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    inflection = await fetch_lsp_inflection(
        llm, _profile("pt-br"), "ser", "verb"
    )
    card = enrich_mod.merge_side_jobs(
        {
            "lemma": "ser",
            "pos": "verb",
            "language": "pt-br",
            "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        },
        _similar(),
        inflection,
        _profile("pt-br"),
    )

    assert inflection["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        card, pos="verb", lemma="ser", learning_lang="pt-br"
    )
    assert content_is_complete(card, learning_lang="pt-br")
    corrupted = dict(inflection)
    corrupted["verbs"] = {
        **inflection["verbs"],
        "tenses": {
            key: value for key, value in inflection["verbs"]["tenses"].items() if key != "presente"
        },
    }
    assert not has_required_inflection(
        {"inflection": corrupted}, pos="verb", lemma="ser", learning_lang="pt-br"
    )
    assert not has_required_inflection(
        {"inflection": inflection, "conjugation": corrupted["verbs"]},
        pos="verb",
        lemma="ser",
        learning_lang="pt-br",
    )
    legacy = {"lemma": "ser", "pos": "verb", "conjugation": verbs}
    assert not has_required_inflection(
        legacy, pos="verb", lemma="ser", learning_lang="pt-br"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(("language", "lemma"), [("pt-br", "ser"), ("ru", "читать")])
async def test_full_ai_retry_requests_only_gaps_and_keeps_existing_forms(
    monkeypatch, enabled, language, lemma
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields(language)
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    missing, known = list(values)[:2]
    original = values.pop(missing)
    llm = _llm({"forms": {missing: original, known: "replacement", "unknown": "extra"}})
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    inf = await fetch_lsp_inflection(llm, _profile(language), lemma, "verb")
    assert inf["check"]["status"] == icheck.PARTIAL
    retried = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", previous=inf
    )

    assert _requested(llm) == [missing]
    assert llm.generate_lsp_inflection.await_count == 1
    assert icheck.values_from_verbs(fields, retried["verbs"]) == {**values, missing: original}
    assert retried["provenance"][missing]["source"] == "ai"
    assert retried["check"]["status"] == icheck.COMPLETE
    assert retried["check"]["rejected"] >= 2
    assert has_required_inflection(
        {"inflection": retried}, pos="verb", lemma=lemma, learning_lang=language
    )

    await fetch_lsp_inflection(llm, _profile(language), lemma, "verb", previous=retried)
    assert llm.generate_lsp_inflection_gaps.await_count == 1


@pytest.mark.asyncio
async def test_full_ai_retry_keeps_confirmed_absence_and_failed_retry_is_explicit(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pt-br")
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    missing = next(iter(values))
    values.pop(missing)
    llm = _llm(side_effect=TimeoutError("temporary AI failure"))
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}
    inf = await fetch_lsp_inflection(llm, _profile("pt-br"), "ser", "verb")

    failed = await fetch_lsp_inflection(llm, _profile("pt-br"), "ser", "verb", previous=inf)
    assert failed["check"]["ai_error"] is True
    assert failed["check"]["status"] == icheck.PARTIAL
    assert icheck.values_from_verbs(fields, failed["verbs"]) == values
    assert not has_required_inflection(
        {"inflection": failed}, pos="verb", lemma="ser", learning_lang="pt-br"
    )

    llm.generate_lsp_inflection_gaps.side_effect = None
    llm.generate_lsp_inflection_gaps.return_value = {"forms": {missing: None}}
    retried = await fetch_lsp_inflection(
        llm, _profile("pt-br"), "ser", "verb", previous=failed
    )
    assert missing in retried["check"]["absent"]
    assert retried["provenance"][missing] == {"source": "ai", "absent": True}
    assert retried["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": retried}, pos="verb", lemma="ser", learning_lang="pt-br"
    )
    stale = {**retried, "provenance": {}}
    assert not has_required_inflection(
        {"inflection": stale}, pos="verb", lemma="ser", learning_lang="pt-br"
    )


@pytest.mark.asyncio
async def test_russian_retry_can_confirm_aspect_with_consistent_filled_future(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ru")
    present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
    values = {key: "скажу" for key in fields.fields if key not in present}
    missing = "tenses/budushchee/ya"
    values.pop(missing)
    verbs = icheck.verbs_from_values(fields, values)
    verbs["features"] = {"aspect": "perfective"}
    llm = _llm({"forms": {missing: "скажу"}, "features": {"aspect": "perfective"}})
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    inf = await fetch_lsp_inflection(llm, _profile("ru"), "сказать", "verb")
    assert inf["check"]["status"] == icheck.PARTIAL
    assert "aspect" not in inf["check"]["features"]
    retried = await fetch_lsp_inflection(llm, _profile("ru"), "сказать", "verb", previous=inf)

    assert missing in _requested(llm)
    assert present <= set(_requested(llm))
    assert '"aspect"' in llm.generate_lsp_inflection_gaps.await_args.kwargs["prompt_static"]
    assert retried["check"]["features"]["aspect"] == "perfective"
    assert retried["check"]["feature_sources"]["aspect"] == "ai"
    assert present <= set(retried["check"]["excluded"])
    assert retried["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": retried}, pos="verb", lemma="сказать", learning_lang="ru"
    )


@pytest.mark.asyncio
async def test_russian_retry_cannot_infer_aspect_from_null_present_fields(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ru")
    present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
    values = {key: "скажу" for key in fields.fields if key not in present}
    llm = _llm({"forms": dict.fromkeys(present), "features": {"aspect": "unknown"}})
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    inf = await fetch_lsp_inflection(llm, _profile("ru"), "сказать", "verb")
    retried = await fetch_lsp_inflection(llm, _profile("ru"), "сказать", "verb", previous=inf)
    assert present <= set(retried["check"]["missing"])
    assert not present.intersection(retried["check"]["absent"])
    assert retried["check"]["status"] == icheck.PARTIAL
    assert not has_required_inflection(
        {"inflection": retried}, pos="verb", lemma="сказать", learning_lang="ru"
    )


@pytest.mark.asyncio
async def test_incomplete_full_russian_cannot_be_ready_or_repeat_unbounded_ai(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": {
            "tenses": {"nastoyashchee": {"ya": "читаю"}},
            "non_finite": {"infinitiv": "читать"},
        }
    }
    inf = await fetch_lsp_inflection(llm, _profile("ru"), "читать", "verb")
    card = enrich_mod.merge_side_jobs(
        {
            "lemma": "читать",
            "pos": "verb",
            "language": "ru",
            "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        },
        _similar(),
        inf,
        _profile("ru"),
    )
    assert inf["check"]["status"] == icheck.PARTIAL
    assert "tenses/nastoyashchee/ty" in inf["check"]["missing"]
    assert content_is_learnable(card)
    assert not content_is_complete(card, learning_lang="ru")
    assert not has_required_inflection(
        {"conjugation": inf["verbs"]}, pos="verb", lemma="читать", learning_lang="ru"
    )

    retried = await fetch_lsp_inflection(
        llm, _profile("ru"), "читать", "verb", previous=inf
    )
    assert llm.generate_lsp_inflection.await_count == 1
    assert llm.generate_lsp_inflection_gaps.await_count == 1
    assert retried["check"]["status"] == icheck.PARTIAL


@pytest.mark.asyncio
@pytest.mark.parametrize("aspect", ["perfective", None])
async def test_full_russian_aspect_requires_explicit_consistent_ai_evidence(
    monkeypatch, enabled, aspect
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ru")
    present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
    values = {key: "скажу" for key in fields.fields if key not in present}
    verbs = icheck.verbs_from_values(fields, values)
    if aspect is not None:
        verbs["features"] = {"aspect": aspect}
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    inf = await fetch_lsp_inflection(llm, _profile("ru"), "сказать", "verb")
    if aspect:
        assert inf["check"]["status"] == icheck.COMPLETE
        assert present <= set(inf["check"]["excluded"])
        assert inf["check"]["features"]["aspect"] == "perfective"
        assert inf["check"]["feature_sources"]["aspect"] == "ai"
        assert has_required_inflection(
            {"inflection": inf}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        corrupted = dict(inf)
        corrupted["verbs"] = {
            **inf["verbs"],
            "tenses": {key: value for key, value in inf["verbs"]["tenses"].items() if key != "budushchee"},
        }
        assert not has_required_inflection(
            {"inflection": corrupted}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        contradictory = {
            **inf,
            "verbs": {
                **inf["verbs"],
                "tenses": {**inf["verbs"]["tenses"], "nastoyashchee": {"ya": "скажу"}},
            },
        }
        assert not has_required_inflection(
            {"inflection": contradictory}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        stale = {**inf, "check": {**inf["check"], "feature_sources": {}}}
        assert not has_required_inflection(
            {"inflection": stale}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        stale = {**inf, "check": {**inf["check"], "quality_guard": None}}
        assert not has_required_inflection(
            {"inflection": stale}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        contradictory = {
            **inf,
            "verbs": {
                **inf["verbs"],
                "tenses": {
                    **inf["verbs"]["tenses"],
                    "budushchee": {**inf["verbs"]["tenses"]["budushchee"], "ya": "буду сказать"},
                },
            },
        }
        assert not has_required_inflection(
            {"inflection": contradictory}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        contradictory = {
            **inf,
            "check": {**inf["check"], "absent": ["tenses/budushchee/ya"]},
        }
        assert not has_required_inflection(
            {"inflection": contradictory}, pos="verb", lemma="сказать", learning_lang="ru"
        )
        retry = await fetch_lsp_inflection(
            llm, _profile("ru"), "сказать", "verb", previous=inf
        )
        assert retry["check"]["status"] == icheck.COMPLETE
        assert llm.generate_lsp_inflection.await_count == 1
    else:
        assert inf["check"]["status"] == icheck.PARTIAL
        assert present <= set(inf["check"]["missing"])


@pytest.mark.asyncio
async def test_full_russian_conflicting_aspect_does_not_hide_contradictory_evidence(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ru")
    values = {key: "читаю" for key in fields.fields}
    verbs = icheck.verbs_from_values(fields, values)
    verbs["features"] = {"aspect": "perfective"}
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    inf = await fetch_lsp_inflection(llm, _profile("ru"), "читать", "verb")
    present = {key for key, field in fields.fields.items() if field.tense == "nastoyashchee"}
    assert present <= set(inf["check"]["unresolved"])
    assert not present.intersection(icheck.values_from_verbs(fields, inf["verbs"]))
    assert inf["check"]["status"] == icheck.PARTIAL
    assert not has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="читать", learning_lang="ru"
    )


@pytest.mark.asyncio
async def test_full_russian_known_absence_can_be_complete_but_stale_forms_cannot(
    monkeypatch, enabled
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": {
            "features": {"aspect": "perfective"},
            "tenses": {
                "budushchee": {
                    "ya": "побежу",
                    "ty": "победишь",
                    "on": "победит",
                    "my": "победим",
                    "vy": "победите",
                    "oni": "победят",
                },
                "proshedshee": {
                    "m": "победил", "f": "победила", "n": "победило", "pl": "победили",
                },
                "povelitelnoe": {"ty": "победи", "my": "победим", "vy": "победите"},
            },
            "non_finite": {"infinitiv": "победить", "deeprichastie": "победив"},
        }
    }
    inf = await fetch_lsp_inflection(llm, _profile("ru"), "победить", "verb")
    content = {"inflection": inf}
    assert inf["verbs"]["tenses"]["budushchee"]["ya"] == "побежу"
    assert "tenses/budushchee/ya" not in inf["check"]["absent"]
    assert inf["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(content, pos="verb", lemma="победить", learning_lang="ru")
    assert not has_required_inflection(content, pos="verb", lemma="другой", learning_lang="ru")

    inf["provenance"].pop("tenses/budushchee/ya")
    assert not has_required_inflection(content, pos="verb", lemma="победить", learning_lang="ru")


@pytest.mark.asyncio
async def test_full_french_unresolved_only_retry_reuses_result_without_ai(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("fr")
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, {key: "forme" for key in fields.fields})
    }
    profile = _profile("fr")
    inf = await fetch_lsp_inflection(llm, profile, "clore", "verb")
    assert inf["check"]["status"] == icheck.COMPLETE
    assert not inf["check"].get("unresolved")
    assert inf["verbs"]["tenses"]["imparfait"]["je"] == "forme"
    card = {
        "lemma": "clore",
        "pos": "verb",
        "language": "fr",
        "meanings": [{"examples": [{"l2": "example", "l1": "example"}]}],
        "similar_words": _similar(),
        "inflection": inf,
    }
    retried = await finish_side_jobs(profile, card, llm=llm)
    assert llm.generate_lsp_inflection.await_count == 1
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert retried["inflection"]["check"]["status"] == icheck.COMPLETE
    assert content_is_complete(retried, learning_lang="fr")

    retried["inflection"]["verbs"]["tenses"]["imparfait"]["je"] = "closais"
    assert not has_required_inflection(
        retried, pos="verb", lemma="clore", learning_lang="fr"
    )


@pytest.mark.pg
async def test_unresolved_full_inflection_does_not_create_ready_or_shared_entry(
    pg, monkeypatch, enabled
):
    from sqlalchemy import func, select

    from app.models import LearningCard, LexicalEntry
    from app.services.card_jobs import STATUS_LEARNABLE, _persist_enrichment_result
    from tests.pg_factories import create_card, create_profile, create_user

    async def same_family(db, profile, content, entry):
        return content

    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    monkeypatch.setattr("app.services.card_jobs.sync_word_family", same_family)
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": {
            "tenses": {"present": {"je": "clos"}, "imparfait": {"je": "closais"}},
            "non_finite": {"infinitif": "clore"},
        }
    }
    async with pg() as session:
        user = await create_user(session)
        profile = await create_profile(session, user, "pl", "fr")
        inf = await fetch_lsp_inflection(llm, profile, "clore", "verb")
        content = enrich_mod.merge_side_jobs(
            {
                "lemma": "clore",
                "pos": "verb",
                "language": "fr",
                "meanings": [{"gloss_l1": "zamykać", "examples": [{"l2": "x", "l1": "y"}]}],
            },
            _similar(),
            inf,
            profile,
        )
        card = await create_card(session, profile, "clore", "verb")
        await _persist_enrichment_result(session, card, profile, content, entry=None, notified=True)
        card_id = card.id

    async with pg() as session:
        stored = await session.get(LearningCard, card_id)
        assert stored.enrichment_status == STATUS_LEARNABLE
        assert stored.lexical_entry_id is None
        assert not stored.content["inflection"]["check"].get("unresolved")
        assert stored.content["conjugation"]["tenses"]["imparfait"]["je"] == "closais"
        assert await session.scalar(select(func.count()).select_from(LexicalEntry)) == 0


@pytest.mark.pg
async def test_sense_variants_are_persisted_and_reused_by_another_user(
    pg, monkeypatch, enabled
):
    from app.models import LearningCard
    from app.services.card_jobs import _persist_enrichment_result, hydrate_from_lexical_cache
    from tests.pg_factories import create_card, create_profile, create_user

    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection", _source(_en_source("lay", "lain"), code="en")
    )
    source_forms = _en_sense_forms("lay", "lain")
    alternate_forms = _en_sense_forms("lied", "lied")
    changed = {key: value for key, value in alternate_forms.items() if source_forms[key] != value}
    llm = _llm(sense={
        "mismatches": [{"meaning": 1, "reject": list(changed), "forms": changed}]
    })
    glosses = ["leżeć", "kłamać"]

    async with pg() as db:
        first_user = await create_user(db)
        first_profile = await create_profile(db, first_user, "pl", "en")
        second_user = await create_user(db)
        second_profile = await create_profile(db, second_user, "pl", "en")
        inflection = await fetch_lsp_inflection(
            llm, first_profile, "lie", "verb", meaning_context=glosses
        )
        content = enrich_mod.merge_side_jobs(
            {
                "schema_version": "vocabulario.card.v1",
                "lemma": "lie",
                "pos": "verb",
                "language": "en",
                "meanings": [
                    {"gloss_l1": gloss, "examples": [{"l2": "example", "l1": "przykład"}]}
                    for gloss in glosses
                ],
                "word_family_l2": [],
            },
            _similar(),
            inflection,
            first_profile,
        )
        assert content_is_complete(content, learning_lang="en")
        first = await create_card(db, first_profile, "lie", "verb")
        await _persist_enrichment_result(db, first, first_profile, content, entry=None, notified=True)
        assert first.enrichment_status == "ready"
        assert first.lexical_entry_id is not None
        entry_id, first_id = first.lexical_entry_id, first.id

        def unexpected_lookup(*args, **kwargs):
            raise AssertionError("cache hydration must not consult sources")

        monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", unexpected_lookup)
        second = await create_card(db, second_profile, "lie", "verb")
        assert await hydrate_from_lexical_cache(db, second, second_profile)
        assert second.enrichment_status == "ready"
        assert second.lexical_entry_id == entry_id
        second_id = second.id
        await db.commit()

    async with pg() as db:
        first = await db.get(LearningCard, first_id)
        second = await db.get(LearningCard, second_id)
        assert first.content == second.content
        assert first.content["inflection"]["check"]["sense_binding"]["groups"] == [[0], [1]]
        assert first.content["inflection"]["verbs"]["tenses"]["past_simple"]["I"] == "lay"
        variant = first.content["inflection_variants"][0]
        corrupted = deepcopy(first.content)
        corrupted["inflection_variants"][0]["inflection"]["verbs"] = {}
        assert not has_required_inflection(
            corrupted, pos="verb", lemma="lie", learning_lang="en"
        )
        assert variant["meanings"] == [1]
        assert variant["inflection"]["verbs"]["tenses"]["past_simple"]["I"] == "lied"
        assert variant["inflection"]["verbs"]["non_finite"]["past_participle"] == "lied"
        assert llm.generate_lsp_inflection_sense.await_count == 1
        llm.generate_lsp_inflection_gaps.assert_not_awaited()
        llm.generate_lsp_inflection.assert_not_awaited()


@pytest.mark.asyncio
async def test_known_absence_conflicting_with_source_stays_unresolved(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ru")
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source({
            "catalog_budushchee_p_ya": "побежу",
            "catalog_budushchee_p_ty": "победишь",
            "catalog_nastoyashchee_p_ya": "побежу",
        }, code="ru"),
    )
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("ru"), "победить", "verb")
    values = icheck.values_from_verbs(_fields("ru"), inf["verbs"])
    future = "tenses/budushchee/ya"
    assert future not in inf["check"].get("unresolved", [])
    assert future not in inf["check"]["missing"]
    assert future not in inf["check"]["absent"]
    assert values[future] == "побежу"
    assert "tenses/budushchee/ya" not in _requested(llm)
    assert values["tenses/nastoyashchee/ya"] == "побежу"
    assert "tenses/nastoyashchee/ya" not in _requested(llm)
    assert values["tenses/budushchee/ty"] == "победишь"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("language", "lemma", "verbs", "unsafe", "safe"),
    [
        (
            "fr", "clore",
            {"tenses": {"imparfait": {"je": "closais"}, "present": {"je": "clos"}}},
            "tenses/imparfait/je", "tenses/present/je",
        ),
        (
            "fr", "falloir",
            {"tenses": {"present": {"il": "faut"}}, "non_finite": {"gerondif": "en fallant"}},
            "non_finite/gerondif", "tenses/present/il",
        ),
        (
            "ru", "победить",
            {"tenses": {"budushchee": {"ya": "побежу", "ty": "победишь"}}},
            "tenses/budushchee/ya", "tenses/budushchee/ty",
        ),
    ],
)
async def test_source_error_does_not_restore_known_unresolved_forms(
    monkeypatch, enabled, language, lemma, verbs, unsafe, safe
):
    monkeypatch.setattr(enabled, "inflection_check_langs", language)

    def broken(*args, **kwargs):
        raise SourceUnavailableError("index unavailable")

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", broken)
    old_values = icheck.values_from_verbs(_fields(language), verbs)
    previous = {
        "verbs": verbs,
        "check": {
            "language": language, "lemma": lemma, "pos": "verb",
            "category": "verb", "source_mode": "sources",
            "grid_version": get_manifest(language).inflection_grids.version,
            "absent": [], "unresolved": [unsafe],
        },
        "provenance": {key: {"source": "ai"} for key in old_values},
    }
    llm = _llm()
    inf = await fetch_lsp_inflection(llm, _profile(language), lemma, "verb", previous=previous)
    values = icheck.values_from_verbs(_fields(language), inf["verbs"])
    assert inf["check"]["status"] == icheck.SOURCE_ERROR
    assert not inf["check"].get("unresolved")
    assert unsafe not in inf["check"]["missing"]
    assert unsafe not in inf["check"]["absent"]
    assert values[unsafe] == old_values[unsafe]
    assert values[safe] == old_values[safe]
    llm.generate_lsp_inflection_gaps.assert_not_awaited()


@pytest.mark.asyncio
async def test_complete_source_makes_no_ai_call(monkeypatch, enabled, caplog):
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(_all_slots()))
    llm = _llm()
    with caplog.at_level(logging.INFO, logger="app.services.inflection_check"):
        inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection.assert_not_awaited()
    assert inf["check"]["status"] == icheck.COMPLETE
    assert inf["check"]["source_forms"] == len(_fields().fields)
    assert inf["provenance"]["non_finite/gerundio"] == {"source": "unimorph-spa", "entry": "1"}
    assert inf["sources"]["unimorph-spa"]["license"] == "CC-BY-SA-3.0"
    assert inf["verbs"]["tenses"]["presente"]["yo"] == "form-catalog_presente_p_yo"
    content = {"inflection": inf, "pos": "verb", "lemma": "hablar"}
    assert has_required_inflection(content, pos="verb", lemma="hablar", learning_lang="es")
    line = next(r.getMessage() for r in caplog.records if "inflection_check" in r.getMessage())
    assert "lang=es" in line and "ai_called=False" in line and "hablar" not in line


@pytest.mark.asyncio
async def test_complete_source_rechecks_values_and_provenance(monkeypatch, enabled):
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(_all_slots()))
    inf = await fetch_lsp_inflection(_llm(), _profile(), "hablar", "verb")
    fields = _fields()
    values = icheck.values_from_verbs(fields, inf["verbs"])
    missing = next(iter(values))
    stale = {
        **inf,
        "verbs": icheck.verbs_from_values(
            fields, {key: value for key, value in values.items() if key != missing}
        ),
    }
    assert not has_required_inflection(
        {"inflection": stale}, pos="verb", lemma="hablar", learning_lang="es"
    )
    assert not has_required_inflection(
        {"inflection": {**inf, "provenance": {}}},
        pos="verb", lemma="hablar", learning_lang="es",
    )
    assert not has_required_inflection(
        {"inflection": {**inf, "check": {**inf["check"], "grid_version": -1}}},
        pos="verb", lemma="hablar", learning_lang="es",
    )


@pytest.mark.asyncio
async def test_checked_retry_does_not_promote_unproven_absence_or_obsolete_cache(monkeypatch, enabled):
    missing = "tenses/presente/yo"
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source(_all_slots(skip={"catalog_presente_p_yo"})),
    )
    llm = _llm({"forms": {}})
    first = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    unproven = {
        **first,
        "check": {**first["check"], "absent": [missing]},
        "provenance": {**first["provenance"], missing: {"source": "ai"}},
    }
    retried = await fetch_lsp_inflection(
        llm, _profile(), "hablar", "verb", previous=unproven
    )
    assert _requested(llm) == [missing]
    assert missing in retried["check"]["missing"]
    assert missing not in retried["check"]["absent"]
    assert not has_required_inflection(
        {"inflection": retried}, pos="verb", lemma="hablar", learning_lang="es"
    )

    old = {
        **unproven,
        "check": {**unproven["check"], "grid_version": -1},
        "verbs": icheck.verbs_from_values(_fields(), {missing: "old-form"}),
        "provenance": {missing: {"source": "ai"}},
    }
    retried = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb", previous=old)
    assert _requested(llm) == [missing]
    assert missing not in icheck.values_from_verbs(_fields(), retried["verbs"])


@pytest.mark.asyncio
async def test_partial_asks_only_missing_field_and_keeps_source_forms(monkeypatch, enabled):
    missing_slot = "catalog_presente_p_yo"
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection", _source(_all_slots(skip={missing_slot}))
    )
    llm = _llm(
        {
            "forms": {
                "tenses/presente/yo": "hablo",
                "tenses/presente/tú": "OVERRIDE",
                "tenses/bogus/yo": "x",
            }
        }
    )
    inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert llm.generate_lsp_inflection_gaps.await_count == 1
    assert _requested(llm) == ["tenses/presente/yo"]
    dynamic = llm.generate_lsp_inflection_gaps.await_args.kwargs["prompt_dynamic"]
    assert "tenses/presente/tú: form-catalog_presente_p_tu" in dynamic
    assert inf["verbs"]["tenses"]["presente"]["yo"] == "hablo"
    assert inf["verbs"]["tenses"]["presente"]["tú"] == "form-catalog_presente_p_tu"
    assert inf["provenance"]["tenses/presente/yo"] == {"source": "ai"}
    assert inf["check"]["status"] == icheck.COMPLETE
    assert inf["check"]["rejected"] == 2


@pytest.mark.asyncio
async def test_missing_source_requests_every_required_field(monkeypatch, enabled):
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}))
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert set(_requested(llm)) == set(_fields().fields)
    assert inf["check"]["status"] == icheck.MISSING
    assert not has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="hablar", learning_lang="es"
    )


@pytest.mark.asyncio
async def test_invalid_answer_stays_partial_and_retry_asks_only_rest(monkeypatch, enabled):
    skip = {"catalog_presente_p_yo", "catalog_presente_p_el", "catalog_gerundio"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(_all_slots(skip=skip)))
    llm = _llm(
        {
            "forms": {
                "tenses/presente/yo": "hablo",
                "tenses/presente/él": "—",
                "non_finite/gerundio": None,
            }
        }
    )
    first = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert first["check"]["status"] == icheck.PARTIAL
    assert first["check"]["missing"] == ["tenses/presente/él"]
    assert first["check"]["absent"] == ["non_finite/gerundio"]

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {"tenses/presente/él": "habla"}}
    second = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb", previous=first)
    assert _requested(llm) == ["tenses/presente/él"]
    assert second["check"]["status"] == icheck.COMPLETE
    assert second["verbs"]["tenses"]["presente"]["yo"] == "hablo"
    assert second["check"]["absent"] == ["non_finite/gerundio"]


@pytest.mark.asyncio
async def test_previous_answers_for_other_lemma_are_not_reused(monkeypatch, enabled):
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}))
    llm = _llm({"forms": {k: "x" for k in _fields().fields}})
    old = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    llm.generate_lsp_inflection_gaps.return_value = {"forms": {}}
    new = await fetch_lsp_inflection(llm, _profile(), "comer", "verb", previous=old)
    assert set(_requested(llm)) == set(_fields().fields)
    assert new["verbs"] is None
    assert not has_required_inflection(
        {"inflection": old}, pos="verb", lemma="comer", learning_lang="es"
    )
    assert not has_required_inflection(
        {"inflection": old}, pos="phrase", lemma="hablar", learning_lang="es"
    )


@pytest.mark.asyncio
async def test_source_error_is_explicit_and_skips_ai(monkeypatch, enabled):
    def broken(*args, **kwargs):
        raise SourceUnavailableError("index unavailable")

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", broken)
    llm = _llm()
    inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection.assert_not_awaited()
    assert inf["check"]["status"] == icheck.SOURCE_ERROR
    assert inf["check"]["source_error"] is True
    assert not has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="hablar", learning_lang="es"
    )


@pytest.mark.asyncio
async def test_ai_timeout_keeps_source_forms_with_explicit_error(monkeypatch, enabled):
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source(_all_slots(skip={"catalog_presente_p_yo"})),
    )
    llm = _llm(side_effect=TimeoutError())
    inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert inf["check"]["status"] == icheck.PARTIAL
    assert inf["check"]["ai_error"] is True
    assert inf["verbs"]["tenses"]["presente"]["tú"] == "form-catalog_presente_p_tu"


@pytest.mark.asyncio
async def test_phrase_with_all_forms_declared_absent_is_not_applicable(monkeypatch, enabled):
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}))
    llm = _llm({"forms": {k: None for k in _fields().fields}})
    inf = await fetch_lsp_inflection(llm, _profile(), "a menudo", "phrase")
    assert inf["check"]["status"] == icheck.NOT_APPLICABLE
    assert has_required_inflection(
        {"inflection": inf}, pos="phrase", lemma="a menudo", learning_lang="es"
    )

    verb = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert verb["check"]["status"] == icheck.MISSING


@pytest.mark.asyncio
async def test_slot_without_person_axis_does_not_guess_person_cells(monkeypatch, enabled):
    fields = _fields("ko")
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source({f.slot: "form" for f in fields.fields.values()}, code="ko"),
    )
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("ko"), "하다", "verb")
    requested = set(_requested(llm))
    assert "tenses/present/jeo" in requested
    assert "non_finite/base" not in requested
    assert inf["verbs"]["non_finite"] == {"base": "form"}


@pytest.mark.asyncio
async def test_learnable_before_inflection_complete_and_ready_after(monkeypatch, enabled):
    _patch_meanings_finish(monkeypatch, enrich_mod)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)

    async def similar(*args, **kwargs):
        return _similar()

    monkeypatch.setattr(enrich_mod, "fetch_similar_words", similar)
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source(_all_slots(skip={"catalog_presente_p_yo"})),
    )
    llm = _llm({"forms": {}})
    card = await run_lemma_enrichment(_profile(), "hablar", "verb", llm=llm)
    assert content_is_learnable(card)
    assert not content_is_complete(card, learning_lang="es")
    dynamic = llm.generate_lsp_inflection_gaps.await_args.kwargs["prompt_dynamic"]
    assert "Card meanings (L1); meaning 0 is the primary table:\n  0. mówić" in dynamic
    assert card["conjugation"]["tenses"]["presente"]["tú"] == "form-catalog_presente_p_tu"

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {"tenses/presente/yo": "hablo"}}
    done = await finish_side_jobs(_profile(), card, llm=llm)
    assert _requested(llm) == ["tenses/presente/yo"]
    assert content_is_complete(done, learning_lang="es")
    assert llm.generate_lsp_inflection_gaps.await_count == 2

    again = await finish_side_jobs(_profile(), done, llm=llm)
    assert llm.generate_lsp_inflection_gaps.await_count == 2
    assert again["inflection"]["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
async def test_disabled_source_check_still_checks_full_ai(monkeypatch, enabled):
    calls: list = []
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, calls=calls))
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": {"non_finite": {"infinitiv": "gehen"}}}
    profile = _profile("de")
    inf = await fetch_lsp_inflection(llm, profile, "gehen", "verb")
    assert calls == []
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert inf["check"]["status"] == icheck.PARTIAL
    assert not has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="gehen", learning_lang="de"
    )


FALLBACK_VERBS = [
    ("ar", "كتب"),
    ("de", "gehen"),
    ("en", "walk"),
    ("es", "hablar"),
    ("fr", "parler"),
    ("hi", "करना"),
    ("it", "parlare"),
    ("ja", "食べる"),
    ("ko", "하다"),
    ("pl", "czytać"),
    ("pt-br", "ser"),
    ("pt-pt", "falar"),
    ("ru", "читать"),
    ("tr", "yapmak"),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(("language", "lemma"), FALLBACK_VERBS)
async def test_full_ai_requires_complete_grid_and_retries_only_missing_fields(
    monkeypatch, enabled, language, lemma
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields(language)
    values = {
        key: "する" if language == "ja" else f"form-{index}"
        for index, key in enumerate(fields.fields)
    }
    if language == "pl":
        values["non_finite/imieslow_przeszly"] = "przeczytawszy"
        values["non_finite/imieslow_przyszly"] = "czytając"
    missing, kept = list(values)[:2]
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, {kept: values[kept]})
    }
    first = await fetch_lsp_inflection(llm, _profile(language), lemma, "verb")
    assert first["check"]["status"] == icheck.PARTIAL
    assert not has_required_inflection(
        {"inflection": first}, pos="verb", lemma=lemma, learning_lang=language
    )
    assert not has_required_inflection(
        {"conjugation": first["verbs"]}, pos="verb", lemma=lemma, learning_lang=language
    )

    partial_values = {key: value for key, value in values.items() if key != missing}
    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, partial_values)
    }
    partial = await fetch_lsp_inflection(llm, _profile(language), lemma, "verb")
    llm.generate_lsp_inflection_gaps.return_value = {
        "forms": {missing: values[missing], kept: "replacement"}
    }
    complete = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", previous=partial
    )
    assert _requested(llm) == [missing]
    assert icheck.values_from_verbs(fields, complete["verbs"]) == values
    assert complete["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": complete}, pos="verb", lemma=lemma, learning_lang=language
    )
    assert llm.generate_lsp_inflection.await_count == 2

    stale = {
        **complete,
        "provenance": {
            key: value for key, value in complete["provenance"].items() if key != missing
        },
    }
    assert not has_required_inflection(
        {"inflection": stale}, pos="verb", lemma=lemma, learning_lang=language
    )
    repaired = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", previous=stale
    )
    assert _requested(llm) == [missing]
    assert has_required_inflection(
        {"inflection": repaired}, pos="verb", lemma=lemma, learning_lang=language
    )
    assert not has_required_inflection(
        {"inflection": complete, "conjugation": {"tenses": {}}},
        pos="verb",
        lemma=lemma,
        learning_lang=language,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(("language", "lemma"), [("en", "lie"), ("fr", "passer")])
async def test_full_ai_does_not_reuse_forms_after_meaning_changes(
    monkeypatch, enabled, language, lemma
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields(language)
    values = {key: f"old-{index}" for index, key in enumerate(fields.fields)}
    replacement = {key: f"new-{index}" for index, key in enumerate(fields.fields)}
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}
    first = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", meaning_context=["first meaning"]
    )
    same = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", previous=first, meaning_context=["first meaning"]
    )
    assert same["check"]["status"] == icheck.COMPLETE
    assert llm.generate_lsp_inflection.await_count == 1
    llm.generate_lsp_inflection_gaps.assert_not_awaited()

    llm.generate_lsp_inflection.return_value = {
        "verbs": icheck.verbs_from_values(fields, replacement)
    }
    changed = await fetch_lsp_inflection(
        llm, _profile(language), lemma, "verb", previous=first, meaning_context=["second meaning"]
    )
    assert llm.generate_lsp_inflection.await_count == 2
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert icheck.values_from_verbs(fields, changed["verbs"]) == replacement
    assert changed["check"]["sense_binding"]["glosses"] == ["second meaning"]
    assert changed["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
async def test_full_ai_japanese_requests_readings_for_existing_forms_only(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ja")
    values = {key: "する" for key in fields.fields}
    values["tenses/jisho/form"] = "食べる"
    values.update((key, "食べます") for key in values if key.startswith("tenses/masu/"))
    values["tenses/te/form"] = values["non_finite/te"] = "食べて"
    llm = _llm({
        "forms": {
            "tenses/jisho/form": "たべる",
            "tenses/masu/watashi": "たべます",
            "tenses/te/form": "たべて",
        }
    })
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    assert first["check"]["status"] == icheck.PARTIAL
    assert first["verbs"]["tenses"]["masu"]["watashi"] == "食べます"
    assert not has_required_inflection(
        {"inflection": first}, pos="verb", lemma="食べる", learning_lang="ja"
    )

    complete = await fetch_lsp_inflection(
        llm, _profile("ja"), "食べる", "verb", previous=first
    )
    assert set(_requested(llm)) == {
        "tenses/jisho/form", "tenses/masu/watashi", "tenses/te/form"
    }
    assert complete["verbs"]["tenses"]["masu"]["karera"] == "食べます（たべます）"
    assert complete["verbs"]["non_finite"]["te"] == "食べて（たべて）"
    assert complete["provenance"]["tenses/masu/karera"]["reading_source"] == "ai"
    assert complete["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": complete}, pos="verb", lemma="食べる", learning_lang="ja"
    )
    stale = {
        **complete,
        "verbs": {
            **complete["verbs"],
            "tenses": {**complete["verbs"]["tenses"], "jisho": {"form": "食べる"}},
        },
    }
    assert not has_required_inflection(
        {"inflection": stale}, pos="verb", lemma="食べる", learning_lang="ja"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_form", ["taberu", "食べる（taberu）", "食べる（たべます）"])
async def test_full_ai_rejects_malformed_japanese_forms(monkeypatch, enabled, bad_form):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("ja")
    values = {key: "する" for key in fields.fields}
    values["tenses/jisho/form"] = bad_form
    llm = _llm({"forms": {"tenses/jisho/form": "食べる"}})
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}
    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    assert "tenses/jisho/form" in first["check"]["missing"]
    assert "tenses/jisho/form" not in icheck.values_from_verbs(fields, first["verbs"])

    invalid_retry = await fetch_lsp_inflection(
        llm, _profile("ja"), "食べる", "verb", previous=first
    )
    assert "tenses/jisho/form" in invalid_retry["check"]["missing"]
    llm.generate_lsp_inflection_gaps.return_value = {"forms": {"tenses/jisho/form": "食べる（たべる）"}}
    complete = await fetch_lsp_inflection(
        llm, _profile("ja"), "食べる", "verb", previous=invalid_retry
    )
    assert complete["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
@pytest.mark.parametrize("checked", [True, False])
async def test_japanese_conflicting_same_slot_forms_do_not_complete(monkeypatch, enabled, checked):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja" if checked else "")
    fields = _fields("ja")
    values = {key: "する" for key in fields.fields}
    values["tenses/masu/anata"] = "たべます"
    llm = _llm({"forms": values})
    if checked:
        monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code="ja"))
    else:
        llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    first = await fetch_lsp_inflection(llm, _profile("ja"), "する", "verb")
    masu = {key for key, field in fields.fields.items() if field.slot == "catalog_masu"}
    assert masu.issubset(first["check"]["missing"])
    assert not masu.intersection(icheck.values_from_verbs(fields, first["verbs"]))
    assert not has_required_inflection({"inflection": first}, pos="verb", lemma="する", learning_lang="ja")

    llm.generate_lsp_inflection_gaps.return_value = {"forms": dict.fromkeys(masu, "する")}
    complete = await fetch_lsp_inflection(
        llm, _profile("ja"), "する", "verb", previous=first
    )
    assert set(_requested(llm)) == masu
    assert complete["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection({"inflection": complete}, pos="verb", lemma="する", learning_lang="ja")

    stale_values = icheck.values_from_verbs(fields, complete["verbs"])
    stale_values["tenses/masu/anata"] = "たべます"
    stale = {**complete, "verbs": icheck.verbs_from_values(fields, stale_values)}
    assert not has_required_inflection({"inflection": stale}, pos="verb", lemma="する", learning_lang="ja")


@pytest.mark.asyncio
async def test_japanese_conflicting_cached_readings_restore_source_form(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    fields = _fields("ja")
    forms = {field.slot: "する" for field in fields.fields.values()}
    forms["catalog_masu"] = "食べます"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="ja"))
    llm = _llm({"forms": {"tenses/masu/watashi": "たべます"}})
    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    stale_values = icheck.values_from_verbs(fields, first["verbs"])
    stale_values["tenses/masu/anata"] = "食べます（くべます）"
    stale = {**first, "verbs": icheck.verbs_from_values(fields, stale_values)}

    retried = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb", previous=stale)
    assert _requested(llm) == ["tenses/masu/watashi"]
    assert retried["check"]["status"] == icheck.COMPLETE
    assert icheck.values_from_verbs(fields, retried["verbs"])["tenses/masu/anata"] == "食べます（たべます）"
    assert retried["provenance"]["tenses/masu/anata"]["source"] == PROV.source


def test_japanese_same_slot_accepts_equivalent_kana_and_written_forms():
    fields = _fields("ja")
    values = {
        "tenses/te/form": "食べて（たべて）",
        "non_finite/te": "タベテ",
    }
    assert not icheck.japanese_conflicting_fields(fields, values)


@pytest.mark.asyncio
@pytest.mark.parametrize("pos", ["phrase", "construction"])
async def test_full_ai_phrase_requires_explicit_absences_for_not_applicable(monkeypatch, enabled, pos):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("es")
    llm = _llm({"forms": dict.fromkeys(fields.fields)})
    llm.generate_lsp_inflection.return_value = {}
    first = await fetch_lsp_inflection(llm, _profile(), "a menudo", pos)
    assert first["check"]["status"] == icheck.MISSING
    assert not has_required_inflection(
        {"inflection": first}, pos=pos, lemma="a menudo", learning_lang="es"
    )
    assert not has_required_inflection(
        {"inflection_status": "not_applicable"}, pos=pos, lemma="a menudo", learning_lang="es"
    )
    complete = await fetch_lsp_inflection(llm, _profile(), "a menudo", pos, previous=first)
    assert complete["check"]["status"] == icheck.NOT_APPLICABLE
    assert has_required_inflection(
        {"inflection": complete}, pos=pos, lemma="a menudo", learning_lang="es"
    )
    assert not has_required_inflection(
        {"inflection": {**complete, "provenance": {}}},
        pos=pos,
        lemma="a menudo",
        learning_lang="es",
    )


@pytest.mark.asyncio
async def test_full_ai_failure_is_explicit_and_can_retry_gaps(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    llm = _llm({"forms": {}})
    llm.generate_lsp_inflection.side_effect = TimeoutError("AI unavailable")
    failed = await fetch_lsp_inflection(llm, _profile("de"), "gehen", "verb")
    assert failed["check"]["status"] == icheck.MISSING
    assert failed["check"]["ai_error"] is True
    assert not has_required_inflection(
        {"inflection": failed}, pos="verb", lemma="gehen", learning_lang="de"
    )
    retried = await fetch_lsp_inflection(
        llm, _profile("de"), "gehen", "verb", previous=failed
    )
    assert set(_requested(llm)) == set(_fields("de").fields)
    assert retried["check"]["status"] == icheck.MISSING


@pytest.mark.asyncio
async def test_full_ai_does_not_reuse_previous_grid_version(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("de")
    llm = _llm({"forms": {}})
    old_values = {key: "old-form" for key in fields.fields}
    new_values = {key: "new-form" for key in fields.fields}
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, old_values)}
    first = await fetch_lsp_inflection(llm, _profile("de"), "gehen", "verb")
    stale = {**first, "check": {**first["check"], "grid_version": -1}}
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, new_values)}
    refreshed = await fetch_lsp_inflection(
        llm, _profile("de"), "gehen", "verb", previous=stale
    )
    assert llm.generate_lsp_inflection.await_count == 2
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert icheck.values_from_verbs(fields, refreshed["verbs"]) == new_values
    assert refreshed["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
async def test_polish_full_ai_rejects_wrong_participle_and_retries(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pl")
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    values.update({
        "non_finite/imieslow_przeszly": "czytany",
        "non_finite/imieslow_przyszly": "czytając",
    })
    llm = _llm({"forms": {"non_finite/imieslow_przeszly": "czytany"}})
    llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    first = await fetch_lsp_inflection(llm, _profile("pl"), "czytać", "verb")
    key = "non_finite/imieslow_przeszly"
    assert first["check"]["missing"] == [key]
    assert key not in icheck.values_from_verbs(fields, first["verbs"])
    assert not has_required_inflection({"inflection": first}, pos="verb", lemma="czytać", learning_lang="pl")

    retry = await fetch_lsp_inflection(llm, _profile("pl"), "czytać", "verb", previous=first)
    assert _requested(llm) == [key]
    assert retry["check"]["missing"] == [key]
    assert retry["check"]["rejected"] >= 1

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {key: None}}
    complete = await fetch_lsp_inflection(llm, _profile("pl"), "czytać", "verb", previous=retry)
    assert complete["check"]["status"] == icheck.COMPLETE
    assert key in complete["check"]["absent"]
    assert has_required_inflection({"inflection": complete}, pos="verb", lemma="czytać", learning_lang="pl")

    stale = {
        **complete,
        "verbs": icheck.verbs_from_values(fields, values),
        "check": {**complete["check"], "absent": []},
        "provenance": {**complete["provenance"], key: {"source": "ai"}},
    }
    assert not has_required_inflection({"inflection": stale}, pos="verb", lemma="czytać", learning_lang="pl")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("lemma", "present", "future", "fabricated"),
    [
        ("czytać", "czytam", "będę czytać", "czytawszy"),
        ("czytać", "czytam", "będę czytał", "czytawszy"),
        ("pisać", "piszę", "będę pisać", "pisawszy"),
    ],
)
async def test_polish_full_ai_does_not_accept_unverified_imperfective_anterior(
    monkeypatch, enabled, lemma, present, future, fabricated
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pl")
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    key = "non_finite/imieslow_przeszly"
    values.update({
        "tenses/czas_terazniejszy/ja": present,
        "tenses/czas_przyszly/ja": future,
        key: fabricated,
        "non_finite/imieslow_przyszly": "czytając",
    })
    verbs = icheck.verbs_from_values(fields, values)
    verbs["features"] = {"aspect": "imperfective"}
    llm = _llm({"forms": {key: None}})
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    first = await fetch_lsp_inflection(llm, _profile("pl"), lemma, "verb")
    assert key in first["check"]["absent"]
    assert key not in first["check"]["missing"]
    assert key not in icheck.values_from_verbs(fields, first["verbs"])
    assert first["provenance"][key]["rule"] == "pl_imperfective_no_anterior"
    assert first["check"]["status"] == icheck.COMPLETE
    assert first["verbs"]["tenses"]["czas_przyszly"]["ja"] == future
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert has_required_inflection({"inflection": first}, pos="verb", lemma=lemma, learning_lang="pl")


@pytest.mark.asyncio
async def test_source_aspect_keeps_imperfective_analytic_future(monkeypatch, enabled):
    fields = _fields("pl")
    forms = _all_slots("pl")
    forms.pop(fields.fields["tenses/czas_terazniejszy/ja"].slot)
    forms["catalog_imieslow_przyszly"] = "pisząc"
    for field in fields.fields.values():
        if field.tense == "czas_przyszly":
            forms[field.slot] = "będę pisać"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="pl"))

    async def fill(**kwargs):
        return {
            "forms": {key: "piszę" for key in kwargs["requested"]},
            "features": {"aspect": "imperfective"},
        }

    llm = _llm(side_effect=fill, sense={})
    inf = await fetch_lsp_inflection(llm, _profile("pl"), "pisać", "verb", meaning_context=["write"])
    card = {"meanings": [{"gloss_l1": "write"}], "inflection": inf}
    assert inf["verbs"]["tenses"]["czas_przyszly"]["ja"] == "będę pisać"
    assert "tenses/czas_przyszly/ja" not in inf["check"]["excluded"]
    assert has_required_inflection(card, pos="verb", lemma="pisać", learning_lang="pl")


@pytest.mark.asyncio
async def test_polish_source_aspect_rejects_unverified_ai_anterior(monkeypatch, enabled):
    fields = _fields("pl")
    forms = {field.slot: f"form-{index}" for index, field in enumerate(fields.fields.values())}
    forms.pop("catalog_imieslow_przeszly")
    forms["catalog_imieslow_przyszly"] = "pisząc"

    def lookup(index, language, lemma, pos):
        mapped = _source(forms, code="pl")(index, language, lemma, pos)
        mapped.inputs["pl_aspect"] = [MappedForm("imperf", [PROV], None)]
        return mapped

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", lookup)
    key = "non_finite/imieslow_przeszly"
    llm = _llm({"forms": {key: "pisawszy"}})
    inflection = await fetch_lsp_inflection(llm, _profile("pl"), "pisać", "verb")
    assert key in inflection["check"]["absent"]
    assert key not in inflection["check"]["missing"]
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert key not in icheck.values_from_verbs(fields, inflection["verbs"])
    assert inflection["provenance"][key]["rule"] == "pl_imperfective_no_anterior"
    assert has_required_inflection(
        {"inflection": inflection}, pos="verb", lemma="pisać", learning_lang="pl"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(("lemma", "future"), [("napisać", "napiszę"), ("umyć się", "umyję się")])
async def test_polish_full_ai_perfective_requires_consistent_aspect(monkeypatch, enabled, lemma, future):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pl")
    values = {
        key: f"form-{index}"
        for index, (key, field) in enumerate(fields.fields.items())
        if field.tense != "czas_terazniejszy"
    }
    for key, field in fields.fields.items():
        if field.tense == "czas_przyszly":
            values[key] = future
    values.update({
        "non_finite/imieslow_przeszly": "napisawszy",
        "non_finite/imieslow_przyszly": "pisząc",
    })
    verbs = icheck.verbs_from_values(fields, values)
    verbs["features"] = {"aspect": "perfective"}
    key = "non_finite/imieslow_przyszly"
    llm = _llm({"forms": {key: None}})
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    first = await fetch_lsp_inflection(llm, _profile("pl"), lemma, "verb")
    present = {key for key, field in fields.fields.items() if field.tense == "czas_terazniejszy"}
    assert present.issubset(first["check"]["excluded"])
    assert first["check"]["missing"] == [key]
    assert key not in icheck.values_from_verbs(fields, first["verbs"])
    complete = await fetch_lsp_inflection(llm, _profile("pl"), lemma, "verb", previous=first)
    assert _requested(llm) == [key]
    assert has_required_inflection({"inflection": complete}, pos="verb", lemma=lemma, learning_lang="pl")
    stale_values = icheck.values_from_verbs(fields, complete["verbs"])
    stale_values[key] = "pisząc"
    stale = {
        **complete,
        "verbs": icheck.verbs_from_values(fields, stale_values),
        "check": {**complete["check"], "absent": []},
        "provenance": {**complete["provenance"], key: {"source": "ai"}},
    }
    assert not has_required_inflection({"inflection": stale}, pos="verb", lemma=lemma, learning_lang="pl")

    verbs["tenses"]["czas_terazniejszy"] = {"ja": "contradiction"}
    contradictory = await fetch_lsp_inflection(llm, _profile("pl"), lemma, "verb")
    assert present.issubset(contradictory["check"]["unresolved"])
    assert not has_required_inflection(
        {"inflection": contradictory}, pos="verb", lemma=lemma, learning_lang="pl"
    )


@pytest.mark.asyncio
async def test_polish_go_rejects_imperfective_imperatives_and_retries(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "")
    fields = _fields("pl")
    values = {
        key: f"form-{index}"
        for index, (key, field) in enumerate(fields.fields.items())
        if field.tense != "czas_terazniejszy" and field.nf != "imieslow_przyszly"
    }
    values.update({
        "non_finite/imieslow_przeszly": "poszedłszy",
        "tenses/tryb_rozkazujacy/ty": "pójdź (idź)",
        "tenses/tryb_rozkazujacy/my": "idźmy",
        "tenses/tryb_rozkazujacy/wy": "pójdźcie/idźcie",
    })
    verbs = icheck.verbs_from_values(fields, values)
    verbs["features"] = {"aspect": "perfective"}
    imperative = {
        "tenses/tryb_rozkazujacy/ty": "pójdź",
        "tenses/tryb_rozkazujacy/my": "pójdźmy",
        "tenses/tryb_rozkazujacy/wy": "pójdźcie",
    }
    contemporary = "non_finite/imieslow_przyszly"
    llm = _llm({"forms": {**dict.fromkeys(imperative), contemporary: None}})
    llm.generate_lsp_inflection.return_value = {"verbs": verbs}

    first = await fetch_lsp_inflection(llm, _profile("pl"), "pójść", "verb")
    kept = icheck.values_from_verbs(fields, first["verbs"])
    assert set(imperative) <= set(kept)
    assert contemporary in first["check"]["missing"]
    assert not set(imperative) & set(first["check"]["missing"])

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {contemporary: None}}
    complete = await fetch_lsp_inflection(llm, _profile("pl"), "pójść", "verb", previous=first)
    assert _requested(llm) == [contemporary]
    assert contemporary in complete["check"]["absent"]
    assert complete["provenance"][contemporary]["source"] == icheck.AI_SOURCE
    assert has_required_inflection({"inflection": complete}, pos="verb", lemma="pójść", learning_lang="pl")
    stale = {
        **complete,
        "provenance": {
            key: value
            for key, value in complete["provenance"].items()
            if key != "tenses/tryb_rozkazujacy/ty"
        },
    }
    assert not has_required_inflection({"inflection": stale}, pos="verb", lemma="pójść", learning_lang="pl")


@pytest.mark.asyncio
async def test_polish_go_source_conflict_stays_unresolved(monkeypatch, enabled):
    fields = _fields("pl")
    key = "tenses/tryb_rozkazujacy/ty"
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source({fields.fields[key].slot: "idź"}, code="pl"),
    )
    llm = _llm({"forms": {key: "pójdź"}})

    inflection = await fetch_lsp_inflection(llm, _profile("pl"), "pójść", "verb")
    assert key not in inflection["check"].get("unresolved", [])
    assert icheck.values_from_verbs(fields, inflection["verbs"])[key] == "idź"
    assert key not in _requested(llm)
    assert inflection["provenance"][key]["source"] != icheck.AI_SOURCE
    assert not has_required_inflection(
        {"inflection": inflection}, pos="verb", lemma="pójść", learning_lang="pl"
    )


@pytest.mark.asyncio
async def test_polish_go_source_mode_rejects_wrong_ai_form_and_null(monkeypatch, enabled):
    fields = _fields("pl")
    key = "tenses/tryb_rozkazujacy/ty"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code="pl"))
    llm = _llm({"forms": {key: "idź"}})

    first = await fetch_lsp_inflection(llm, _profile("pl"), "pójść", "verb")
    assert icheck.values_from_verbs(fields, first["verbs"])[key] == "idź"
    assert key not in first["check"]["missing"]
    assert first["provenance"][key]["source"] == icheck.AI_SOURCE

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {key: None}}
    empty = await fetch_lsp_inflection(llm, _profile("pl"), "iść", "verb")
    assert key in empty["check"]["absent"]
    assert empty["provenance"][key]["absent"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("checked", [True, False])
@pytest.mark.parametrize("pos", ["verb", "phrase", "construction"])
async def test_polish_potrafic_hides_disputed_participles_and_compound_future(
    monkeypatch, enabled, checked, pos
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "pl" if checked else "")
    fields = _fields("pl")
    future = {
        f"tenses/czas_przyszly/{person}": form
        for person, form in {
            "ja": "potrafię", "ty": "potrafisz", "on": "potrafi", "ona": "potrafi",
            "ono": "potrafi", "my": "potrafimy", "wy": "potraficie",
            "oni": "potrafią", "one": "potrafią",
        }.items()
    }
    disputed = {"non_finite/imieslow_przeszly", "non_finite/imieslow_przyszly"}
    values = {key: f"form-{index}" for index, key in enumerate(fields.fields)}
    values.update(dict.fromkeys(future, "będę potrafić"))
    values["tenses/czas_przyszly/ja"] = "potrafię (będę potrafić)"
    values.update({
        "non_finite/imieslow_przeszly": "potrafiwszy",
        "non_finite/imieslow_przyszly": "potrafiąc",
    })
    llm = _llm({"forms": {**future, **dict.fromkeys(disputed, "potrafiąc")}})
    if checked:
        source = {
            fields.fields[key].slot: value
            for key, value in values.items()
            if key not in future
        }
        monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(source, code="pl"))
    else:
        llm.generate_lsp_inflection.return_value = {"verbs": icheck.verbs_from_values(fields, values)}

    first = await fetch_lsp_inflection(llm, _profile("pl"), "potrafić", pos)
    inflection = (
        first if checked
        else await fetch_lsp_inflection(llm, _profile("pl"), "potrafić", pos, previous=first)
    )
    result = icheck.values_from_verbs(fields, inflection["verbs"])
    assert result["non_finite/imieslow_przeszly"] == "potrafiwszy"
    assert result["non_finite/imieslow_przyszly"] == "potrafiąc"
    assert not disputed & set(inflection["check"].get("unresolved") or [])
    assert not disputed & set(inflection["check"]["absent"])
    assert inflection["check"]["status"] == icheck.COMPLETE
    assert has_required_inflection(
        {"inflection": inflection}, pos=pos, lemma="potrafić", learning_lang="pl"
    )
    stale_values = dict(result)
    stale_values["non_finite/imieslow_przyszly"] = "potrafiący"
    stale = {**inflection, "verbs": icheck.verbs_from_values(fields, stale_values)}
    assert not has_required_inflection(
        {"inflection": stale}, pos=pos, lemma="potrafić", learning_lang="pl"
    )


def test_polish_imperfective_anterior_rule_has_no_lemma_exception():
    values = {"non_finite/imieslow_przeszly": "potrafiwszy"}
    absent: set[str] = set()
    provenance: dict[str, dict] = {}
    enrich_mod._apply_polish_anterior_rule(values, absent, provenance, imperfective=True)
    assert "non_finite/imieslow_przeszly" not in values
    assert "non_finite/imieslow_przeszly" in absent
    assert provenance["non_finite/imieslow_przeszly"]["rule"] == "pl_imperfective_no_anterior"


@pytest.mark.asyncio
async def test_polish_invalid_source_participle_remains_unresolved(monkeypatch, enabled):
    fields = _fields("pl")
    forms = {field.slot: f"form-{index}" for index, field in enumerate(fields.fields.values())}
    forms["catalog_imieslow_przeszly"] = "czytany"
    forms["catalog_imieslow_przyszly"] = "czytając"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="pl"))
    llm = _llm()

    inflection = await fetch_lsp_inflection(llm, _profile("pl"), "czytać", "verb")
    key = "non_finite/imieslow_przeszly"
    assert key in _requested(llm)
    assert key not in icheck.values_from_verbs(fields, inflection["verbs"])
    assert key in inflection["check"]["missing"]
    assert key not in inflection["check"].get("unresolved", [])
    assert not has_required_inflection(
        {"inflection": inflection}, pos="verb", lemma="czytać", learning_lang="pl"
    )


@pytest.mark.parametrize(
    ("field", "form", "valid"),
    [
        ("imieslow_przeszly", "potrafiwszy", True),
        ("imieslow_przeszly", "umywszy się", True),
        ("imieslow_przeszly", "czytany", False),
        ("imieslow_przyszly", "czytając", True),
        ("imieslow_przyszly", "czytany", False),
    ],
)
def test_polish_adverbial_form_shape(field, form, valid):
    spec = _fields("pl").fields[f"non_finite/{field}"]
    assert icheck.polish_adverbial_form_valid(spec, form) is valid


# --- E-006/F-004/T-005: reguły przed AI ----------------------------------------------------

COMPOUND = {
    f.slot
    for f in _fields().fields.values()
    if any(f.slot.startswith(f"catalog_{tense}_p_") for tense in HABER)
}


def _with_inputs(forms: dict[str, str], inputs: dict[str, list[str]], *, code: str):
    def lookup(index, language, lemma, pos, **kwargs):
        result = _source(forms, code=code)(index, language, lemma, pos)
        result.inputs = {k: [MappedForm(v, [PROV], None) for v in vs] for k, vs in inputs.items()}
        return result

    return lookup


@pytest.mark.asyncio
async def test_rule_forms_fill_fields_without_ai_and_keep_input_provenance(
    monkeypatch, enabled, caplog
):
    forms = {**_all_slots(skip=COMPOUND), "catalog_participio": "hablado"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms))
    llm = _llm()
    with caplog.at_level(logging.INFO, logger="app.services.inflection_check"):
        inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert inf["check"]["status"] == icheck.COMPLETE
    assert inf["check"]["rule_forms"] == len(COMPOUND) == 24
    assert inf["check"]["ai_forms"] == 0
    assert inf["verbs"]["tenses"]["preterito_perfecto"]["yo"] == "he hablado"
    assert inf["provenance"]["tenses/futuro_perfecto/tú"] == {
        "source": "rule",
        "rule": "es.haber_compound",
        "inputs": ["catalog_participio"],
        "input_sources": [{"source": "unimorph-spa", "entry": "1"}],
    }
    line = next(r.getMessage() for r in caplog.records if "inflection_check" in r.getMessage())
    assert "rule_forms=24" in line and "ai_called=False" in line


@pytest.mark.asyncio
async def test_rule_refusal_leaves_compound_fields_to_ai(monkeypatch, enabled):
    forms = {**_all_slots(skip=COMPOUND), "catalog_participio": "hablando"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms))
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile(), "hablar", "verb")
    assert {_fields().fields[k].slot for k in _requested(llm)} == COMPOUND
    assert inf["check"]["rule_refusals"] == 1 and inf["check"]["rule_forms"] == 0


@pytest.mark.asyncio
async def test_rule_absent_fields_are_not_requested_from_ai(monkeypatch, enabled):
    lookup = _with_inputs({"catalog_bezokolicznik": "napisać"}, {"pl_aspect": ["perf"]}, code="pl")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", lookup)
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("pl"), "napisać", "verb")
    requested = set(_requested(llm))
    assert "tenses/czas_terazniejszy/ja" not in requested
    assert "non_finite/imieslow_przyszly" not in requested
    assert "tenses/czas_przyszly/ja" in requested
    assert "tenses/czas_terazniejszy/ja" in inf["check"]["absent"]
    assert inf["provenance"]["non_finite/imieslow_przyszly"] == {
        "source": "rule",
        "rule": "pl.aspect_absent",
        "absent": True,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("masu_reading", "expected_reading"),
    [
        ("たべます", "たべます"),
        ("食べます（たべます）", "たべます"),
        ("食べます(たべます)", "たべます"),
        ("ﾀﾍﾞﾏｽ", "ﾀﾍﾞﾏｽ"),
    ],
)
async def test_japanese_masu_form_fills_every_person_field(
    monkeypatch, enabled, masu_reading, expected_reading
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    lookup = _source(
        {
            "catalog_jisho": "食べる",
            "catalog_masu": "食べます",
            "catalog_te": "食べて",
            "catalog_ta": "食べた",
            "catalog_nai": "食べない",
            "catalog_potential": "食べられる",
        },
        code="ja",
    )
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", lookup)
    llm = _llm(
        {
            "forms": {
                "tenses/jisho/form": "たべる",
                "tenses/masu/watashi": masu_reading,
                "tenses/te/form": "たべて",
                "tenses/ta/form": "たべた",
                "tenses/nai/form": "たべない",
                "tenses/imperative/form": "たべろ",
            }
        }
    )
    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    requested = set(_requested(llm))
    assert {k for k in requested if k.startswith("tenses/masu/")} == {"tenses/masu/watashi"}
    assert "non_finite/te" not in requested
    assert "tenses/imperative/form" in requested
    assert first["verbs"]["tenses"]["masu"]["karera"] == f"食べます（{expected_reading}）"
    assert first["verbs"]["non_finite"]["te"] == "食べて（たべて）"
    assert first["verbs"]["tenses"]["imperative"]["form"] == "食べろ（たべろ）"
    assert first["provenance"]["tenses/masu/karera"] == {
        "source": "unimorph-spa", "entry": "1", "reading_source": "ai"
    }
    assert first["provenance"]["tenses/imperative/form"]["source"] == "rule"
    assert first["check"]["ai_readings"] == 13
    assert first["check"]["missing"] == ["tenses/potential/form"]
    assert first["check"]["status"] == icheck.PARTIAL
    assert "tenses/potential/form: 食べられる" in llm.generate_lsp_inflection_gaps.await_args.kwargs[
        "prompt_dynamic"
    ]

    llm.generate_lsp_inflection_gaps.return_value = {
        "forms": {"tenses/potential/form": "たべられる"}
    }
    second = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb", previous=first)
    assert _requested(llm) == ["tenses/potential/form"]
    assert second["check"]["status"] == icheck.COMPLETE
    assert second["check"]["ai_readings"] == 14
    assert second["verbs"]["tenses"]["potential"]["form"] == "食べられる（たべられる）"
    await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb", previous=second)
    assert llm.generate_lsp_inflection_gaps.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer",
    [None, "食べました（たべました）", "tabemasu", "食べます", "食べます（食べます）", "たべる", "べます"],
)
async def test_bad_japanese_reading_keeps_source_but_does_not_complete(
    monkeypatch, enabled, answer
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    lookup = _source({"catalog_jisho": "たべる", "catalog_masu": "食べます"}, code="ja")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", lookup)
    llm = _llm({"forms": {"tenses/masu/watashi": answer}})
    inf = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    assert inf["verbs"]["tenses"]["masu"]["watashi"] == "食べます"
    assert "tenses/masu/watashi" in inf["check"]["missing"]
    assert "tenses/masu/watashi" not in inf["check"]["absent"]
    assert inf["check"]["rejected"] >= 1
    assert inf["check"]["status"] == icheck.PARTIAL
    assert not has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="食べる", learning_lang="ja"
    )


@pytest.mark.parametrize(
    "answer", ["来い", "koi（こい）", "来い（koi）", "来い（こい） extra", "来い（きます）", "来い（い）"]
)
@pytest.mark.asyncio
async def test_invalid_japanese_ai_form_is_not_reused(monkeypatch, enabled, answer):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code="ja"))
    llm = _llm({"forms": {}})
    previous = {
        "check": {
            "language": "ja", "lemma": "来る", "pos": "verb",
            "category": "verb", "source_mode": "sources",
            "grid_version": get_manifest("ja").inflection_grids.version,
        },
        "verbs": {"tenses": {"imperative": {"form": answer}}},
        "provenance": {"tenses/imperative/form": {"source": "ai"}},
    }
    inf = await fetch_lsp_inflection(llm, _profile("ja"), "来る", "verb", previous=previous)
    assert "tenses/imperative/form" in _requested(llm)
    assert "tenses/imperative/form" in inf["check"]["missing"]
    assert inf["verbs"] is None


@pytest.mark.asyncio
async def test_japanese_reading_retry_requires_same_source_form_and_identity(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source({"catalog_jisho": "食べる", "catalog_masu": "食べます"}, code="ja"),
    )
    llm = _llm(
        {"forms": {"tenses/jisho/form": "たべる", "tenses/masu/watashi": "たべます"}}
    )
    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source({"catalog_jisho": "食べる", "catalog_masu": "食べました"}, code="ja"),
    )
    llm.generate_lsp_inflection_gaps.return_value = {"forms": {}}
    changed = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb", previous=first)
    assert "tenses/jisho/form" not in _requested(llm)
    assert "tenses/masu/watashi" in _requested(llm)
    assert changed["verbs"]["tenses"]["masu"]["watashi"] == "食べました"
    assert "reading_source" not in changed["provenance"]["tenses/masu/watashi"]

    await fetch_lsp_inflection(llm, _profile("ja"), "別の言葉", "verb", previous=first)
    assert "tenses/jisho/form" in _requested(llm)


@pytest.mark.asyncio
async def test_japanese_source_error_keeps_reading_gaps_explicit(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    forms = {f.slot: "する" for f in _fields("ja").fields.values()}
    forms["catalog_masu"] = "食べます"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="ja"))
    llm = _llm({"forms": {}})
    first = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    first["verbs"]["tenses"]["imperative"]["form"] = "来い"
    first["provenance"]["tenses/imperative/form"] = {"source": "ai"}

    def broken(*args, **kwargs):
        raise SourceUnavailableError("index unavailable")

    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", broken)
    second = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb", previous=first)
    assert llm.generate_lsp_inflection_gaps.await_count == 1
    assert second["check"]["status"] == icheck.SOURCE_ERROR
    assert "tenses/masu/watashi" in second["check"]["missing"]
    assert "tenses/imperative/form" in second["check"]["missing"]
    assert "imperative" not in second["verbs"]["tenses"]
    assert second["verbs"]["tenses"]["masu"]["watashi"] == "食べます"


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["食べる（taberu）", "taberu"])
async def test_malformed_japanese_source_cannot_be_completed_by_appending_reading(
    monkeypatch, enabled, surface
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection", _source({"catalog_jisho": surface}, code="ja")
    )
    llm = _llm({"forms": {"tenses/jisho/form": "たべる"}})
    inf = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    assert inf["verbs"]["tenses"]["jisho"]["form"] == surface
    assert "tenses/jisho/form" in inf["check"]["missing"]
    assert inf["check"]["rejected"] >= 1


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer", ["来い", "koi（こい）", "来い（koi）", "来い（こい） extra", "来い（きます）", "来い（い）"]
)
async def test_japanese_ai_form_with_kanji_requires_kana_reading(monkeypatch, enabled, answer):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, code="ja"))
    llm = _llm({"forms": {"tenses/imperative/form": answer}})
    first = await fetch_lsp_inflection(llm, _profile("ja"), "来る", "verb")
    assert "tenses/imperative/form" in first["check"]["missing"]
    assert first["check"]["rejected"] >= 1
    assert "tenses/imperative/form" not in first["provenance"]

    llm.generate_lsp_inflection_gaps.return_value = {
        "forms": {"tenses/imperative/form": "来い（こい）"}
    }
    second = await fetch_lsp_inflection(llm, _profile("ja"), "来る", "verb", previous=first)
    assert second["verbs"]["tenses"]["imperative"]["form"] == "来い（こい）"
    assert second["provenance"]["tenses/imperative/form"]["source"] == "ai"


@pytest.mark.asyncio
async def test_kana_only_source_needs_no_reading_call(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    forms = {f.slot: "する" for f in _fields("ja").fields.values()}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="ja"))
    llm = _llm()
    inf = await fetch_lsp_inflection(llm, _profile("ja"), "する", "verb")
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert inf["check"]["status"] == icheck.COMPLETE


@pytest.mark.asyncio
async def test_japanese_missing_reading_delays_ready_but_not_learning(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    _patch_meanings_finish(monkeypatch, enrich_mod)
    monkeypatch.setattr(enrich_mod, "_fetch_related_part", _fake_related)

    async def similar(*args, **kwargs):
        return _similar()

    monkeypatch.setattr(enrich_mod, "fetch_similar_words", similar)
    forms = {f.slot: "する" for f in _fields("ja").fields.values()}
    forms["catalog_masu"] = "食べます"
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="ja"))
    llm = _llm({"forms": {}})
    card = await run_lemma_enrichment(_profile("ja"), "食べる", "verb", llm=llm)
    assert content_is_learnable(card)
    assert not content_is_complete(card, learning_lang="ja")

    llm.generate_lsp_inflection_gaps.return_value = {"forms": {"tenses/masu/watashi": "たべます"}}
    done = await finish_side_jobs(_profile("ja"), card, llm=llm)
    assert _requested(llm) == ["tenses/masu/watashi"]
    assert done["inflection"]["verbs"]["tenses"]["masu"]["karera"] == "食べます（たべます）"
    assert content_is_complete(done, learning_lang="ja")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("lemma", "participle", "present"),
    [
        ("paraître", "paru", ("parais", "parais", "paraît", "paraissons", "paraissez", "paraissent")),
        ("paraitre", "paru", ("parais", "parais", "parait", "paraissons", "paraissez", "paraissent")),
        (
            "ressusciter", "ressuscité",
            ("ressuscite", "ressuscites", "ressuscite", "ressuscitons", "ressuscitez", "ressuscitent"),
        ),
    ],
)
async def test_french_dual_auxiliary_keeps_compound_fields_for_ai(
    monkeypatch, enabled, lemma, participle, present
):
    monkeypatch.setattr(enabled, "inflection_check_langs", "fr")
    forms = {
        "catalog_participe_passe": participle,
        **{
            f"catalog_present_p_{person}": form
            for person, form in zip(("je", "tu", "il", "nous", "vous", "ils"), present, strict=True)
        },
    }
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source(forms, code="fr"),
    )
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(
        llm, _profile("fr"), lemma, "verb", meaning_context=["przejść"]
    )
    compound_fields = {
        key for key in _fields("fr").fields
        if key.startswith(("tenses/passe_compose/", "tenses/plus_que_parfait/"))
    }
    assert len(compound_fields) == 12
    assert compound_fields <= set(_requested(llm))
    assert not compound_fields.intersection(inf["provenance"])
    assert inf["check"]["rule_forms"] == 0


@pytest.mark.asyncio
async def test_french_defective_verb_keeps_compound_fields_for_ai(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "fr")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source({"catalog_participe_passe": "fallu", "catalog_imparfait_p_il": "fallait"}, code="fr"),
    )
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("fr"), "falloir", "verb")
    compound_fields = {
        key for key in _fields("fr").fields
        if key.startswith(("tenses/passe_compose/", "tenses/plus_que_parfait/"))
    }
    assert len(compound_fields) == 12
    assert compound_fields <= set(_requested(llm))
    assert not compound_fields.intersection(inf["provenance"])


@pytest.mark.asyncio
@pytest.mark.parametrize("lemma", ["naître", "naitre"])
async def test_french_compounds_are_filled_before_ai(monkeypatch, enabled, lemma):
    monkeypatch.setattr(enabled, "inflection_check_langs", "fr")
    forms = {
        "catalog_participe_passe": "né",
        "catalog_present_p_je": "nais",
        "catalog_present_p_tu": "nais",
        "catalog_present_p_il": "naît" if lemma == "naître" else "nait",
        "catalog_present_p_nous": "naissons",
        "catalog_present_p_vous": "naissez",
        "catalog_present_p_ils": "naissent",
    }
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="fr"))
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("fr"), lemma, "verb")
    compound_fields = {
        key for key in _fields("fr").fields
        if key.startswith(("tenses/passe_compose/", "tenses/plus_que_parfait/"))
    }
    assert len(compound_fields) == 12
    assert not compound_fields.intersection(_requested(llm))
    assert inf["check"]["rule_forms"] == 12
    assert inf["verbs"]["tenses"]["passe_compose"]["je"] == "suis né"
    assert inf["verbs"]["tenses"]["passe_compose"]["nous"] == "sommes nés"
    provenance = inf["provenance"]["tenses/passe_compose/je"]
    assert provenance["source"] == "rule" and provenance["rule"] == "fr.compound_aux"
    assert set(provenance["inputs"]) == set(forms)


@pytest.mark.asyncio
async def test_principal_parts_do_not_make_a_partial_grid_ready(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "en")
    fields = _fields("en")
    forms = {
        field.slot: ("lay" if field.tense == "past_simple" else "lain")
        for field in fields.fields.values()
        if field.tense == "past_simple" or field.nf == "past_participle"
    }
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="en"))
    llm = _llm(sense={})

    inf = await fetch_lsp_inflection(
        llm, _profile("en"), "lie", "verb", meaning_context=["leżeć"]
    )

    values = icheck.values_from_verbs(fields, inf["verbs"])
    assert values["tenses/past_simple/I"] == "lay"
    assert values["non_finite/past_participle"] == "lain"
    assert inf["check"]["status"] == icheck.PARTIAL
    assert "tenses/present_simple/I" in _requested(llm)
    llm.generate_lsp_inflection_sense.assert_not_awaited()
    assert not has_required_inflection(
        {"meanings": [{"gloss_l1": "leżeć"}], "inflection": inf},
        pos="verb",
        lemma="lie",
        learning_lang="en",
    )


@pytest.mark.asyncio
async def test_rule_composed_forms_are_not_independent_evidence(monkeypatch, enabled):
    forms = {**_all_slots(skip=COMPOUND), "catalog_participio": "hablado"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms))
    llm = _llm(sense={})

    inf = await fetch_lsp_inflection(
        llm, _profile(), "hablar", "verb", meaning_context=["mówić"]
    )

    independent = inf["check"]["independent_forms"]
    rule_keys = [
        key for key, entry in inf["provenance"].items() if entry.get("source") == "rule"
    ]
    assert rule_keys
    assert not set(rule_keys) & set(independent)
    assert "non_finite/participio" in independent or any(
        value == "hablado" for value in independent.values()
    )
    prompt = llm.generate_lsp_inflection_sense.await_args.kwargs["prompt_dynamic"]
    assert "he hablado" in prompt
    assert "hablado" in prompt


def test_sense_groups_preserve_noncontiguous_indexes_and_distinct_replacements():
    assert cover_ok([[0, 2], [1]], 3)
    assert not cover_ok([[0, 2], [1, 2]], 3)
    assert groups_from_rejections(
        3, {1: {"plural": "Bänder"}, 2: {"plural": "Bands"}}
    ) == [[0], [1], [2]]
    assert groups_from_rejections(3, {1: {"plural": "Bänder"}}) == [[0, 2], [1]]
    assert groups_from_rejections(
        2, {}, {0: {"gender": "masc"}, 1: {"gender": "neut"}}
    ) == [[0], [1]]


def test_sense_uncertainty_or_malformed_response_cannot_accept_a_table():
    for raw in ({"uncertain": True}, {"other": "unexpected"}, {
        "mismatches": [{"meaning": 0, "reject": ["x"], "forms": {"x": "a", "y": "b"}}]
    }):
        assert parse_mismatches(raw, gloss_count=1, independent_keys={"x"}) is None


@pytest.mark.parametrize(("language", "key"), [
    ("pl", "tenses/czas_przyszly/ja"),
    ("ru", "tenses/budushchee/ya"),
])
def test_imperfective_analytic_future_is_checked_and_required(language, key):
    fields = _fields(language)
    category = _category(language, "verb")
    feature = {"aspect": "imperfective"}
    slot_map = fields.slot_map(feature)
    missing = icheck.check_fields(category, slot_map, {}, features=feature)
    assert key in missing.missing
    result = icheck.check_fields(category, slot_map, {key: "future"}, features=feature)
    assert key in result.filled
    assert key not in result.excluded


@pytest.mark.asyncio
async def test_ai_filled_verb_forms_are_checked_for_each_meaning(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "fr")
    fields = _fields("fr")
    compound = "tenses/passe_compose/je"
    source = {
        field.slot: f"source-{field.slot}"
        for key, field in fields.fields.items()
        if key != compound
    }
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(source, code="fr"))

    async def fill(**kwargs):
        return {"forms": {key: "suis passé" if key == compound else f"ai-{key}"
                          for key in kwargs["requested"]}}

    llm = _llm(side_effect=fill, sense={
        "mismatches": [{"meaning": 1, "reject": [compound], "forms": {compound: "ai passé"}}]
    })
    glosses = ["przejść", "zdać egzamin"]
    inf = await fetch_lsp_inflection(llm, _profile("fr"), "passer", "verb", meaning_context=glosses)
    prompt = llm.generate_lsp_inflection_sense.await_args.kwargs["prompt_dynamic"]
    assert f"{compound}: suis passé" in prompt
    assert inf["check"]["sense_binding"]["groups"] == [[0], [1]]
    variant = inf["inflection_variants"][0]["inflection"]
    assert icheck.values_from_verbs(fields, variant["verbs"])[compound] == "ai passé"
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile("fr")
    )
    assert has_required_inflection(card, pos="verb", lemma="passer", learning_lang="fr")


@pytest.mark.asyncio
async def test_ai_filled_noun_forms_split_by_actual_replacement(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "de")
    monkeypatch.setattr(
        enrich_mod, "lookup_mapped_inflection",
        _source({"nominative_singular": "Band"}, code="de")
    )
    plural = "nominative_plural"

    async def fill(**kwargs):
        return {"forms": {key: "Bände" if key == plural else f"ai-{key}"
                          for key in kwargs["requested"]}}

    llm = _llm(side_effect=fill, sense={"mismatches": [
        {"meaning": 1, "reject": [plural], "forms": {plural: "Bänder"}},
        {"meaning": 2, "reject": [plural], "forms": {plural: "Bands"}},
    ], "meaning_features": [
        {"meaning": 0, "gender": "masc"},
        {"meaning": 1, "gender": "neut"},
        {"meaning": 2, "gender": "fem"},
    ]})
    glosses = ["tom książki", "wstążka", "zespół muzyczny"]
    inf = await fetch_lsp_inflection(llm, _profile("de"), "Band", "noun", meaning_context=glosses)
    assert f"{plural}: Bände" in llm.generate_lsp_inflection_sense.await_args.kwargs["prompt_dynamic"]
    assert inf["check"]["sense_binding"]["groups"] == [[0], [1], [2]]
    assert [v["inflection"]["forms"][plural] for v in inf["inflection_variants"]] == ["Bänder", "Bands"]
    assert inf["check"]["features"]["gender"] == "masc"
    assert [v["inflection"]["check"]["features"]["gender"] for v in inf["inflection_variants"]] == ["neut", "fem"]
    card = enrich_mod.merge_side_jobs(
        {"meanings": [{"gloss_l1": gloss} for gloss in glosses]}, None, inf, _profile("de")
    )
    assert has_required_inflection(card, pos="noun", lemma="Band", learning_lang="de")
    card["inflection_variants"][0]["inflection"]["forms"].pop(plural)
    assert not has_required_inflection(card, pos="noun", lemma="Band", learning_lang="de")


@pytest.mark.asyncio
async def test_noun_missing_per_meaning_gender_does_not_become_ready(monkeypatch, enabled):
    forms = {"nominative_singular": "casa", "nominative_plural": "casas"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms))
    llm = _llm(sense={"mismatches": []})
    inf = await fetch_lsp_inflection(llm, _profile(), "casa", "noun", meaning_context=["dom"])
    assert inf["check"]["sense_error"]
    assert not has_required_inflection(
        {"meanings": [{"gloss_l1": "dom"}], "inflection": inf},
        pos="noun", lemma="casa", learning_lang="es",
    )


@pytest.mark.asyncio
async def test_noun_source_table_is_ready_only_after_sense_binding(monkeypatch, enabled):
    forms = {"nominative_singular": "casa", "nominative_plural": "casas"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms))
    llm = _llm(sense={"mismatches": [], "meaning_features": [{"meaning": 0, "gender": "fem"}]})

    inf = await fetch_lsp_inflection(
        llm, _profile(), "casa", "noun", meaning_context=["dom"]
    )

    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    llm.generate_lsp_inflection_sense.assert_awaited()
    assert inf["nouns"] == {"nominative_singular": "casa", "nominative_plural": "casas"}
    assert inf["check"]["status"] == icheck.COMPLETE
    card = {"meanings": [{"gloss_l1": "dom"}], "inflection": inf}
    assert has_required_inflection(card, pos="noun", lemma="casa", learning_lang="es")
    inf["check"].pop("sense_binding")
    assert not has_required_inflection(card, pos="noun", lemma="casa", learning_lang="es")


@pytest.mark.asyncio
async def test_brazilian_portuguese_source_noun_keeps_regional_feature(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "pt-br")
    forms = {"nominative_singular": "casa", "nominative_plural": "casas"}
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source(forms, code="pt-br"))
    llm = _llm(sense={"mismatches": [], "meaning_features": [{"meaning": 0, "gender": "fem"}]})
    inf = await fetch_lsp_inflection(llm, _profile("pt-br"), "casa", "noun", meaning_context=["dom"])
    card = {"meanings": [{"gloss_l1": "dom"}], "inflection": inf}
    assert inf["check"]["features"]["regional_variant"] == "pt_br"
    assert has_required_inflection(card, pos="noun", lemma="casa", learning_lang="pt-br")


@pytest.mark.asyncio
async def test_arabic_ungendered_dual_does_not_complete_gendered_slots(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ar")
    monkeypatch.setattr(
        enrich_mod,
        "lookup_mapped_inflection",
        _source({"catalog_perfect_p_p_3du": "كتبا"}, code="ar"),
    )
    llm = _llm({"forms": {}})

    inf = await fetch_lsp_inflection(llm, _profile("ar"), "كتب", "verb")

    assert inf["verbs"]["tenses"]["perfect"]["3du"] == "كتبا"
    requested = set(_requested(llm))
    assert "tenses/perfect/3du_m" in requested
    assert "tenses/perfect/3du_f" in requested
    assert "tenses/perfect/3du" not in requested
    assert inf["check"]["status"] != icheck.COMPLETE
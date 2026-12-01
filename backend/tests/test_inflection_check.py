"""E-006/F-005/T-001: kontrola odmiany względem siatek F-002 i uzupełnianie tylko braków."""

from __future__ import annotations

import logging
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
from app.lsp.registry import get_manifest
from app.services import inflection_check as icheck
from app.services.card_jobs import content_is_complete, content_is_learnable
from app.services.inflection_mapping import MappedForm, MappedInflection, Provenance
from app.services.inflection_rules import HABER
from app.services.inflection_sources import SourceUnavailableError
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


def _llm(answer=None, *, side_effect=None):
    return SimpleNamespace(
        generate_lsp_inflection=AsyncMock(),
        generate_lsp_inflection_gaps=AsyncMock(return_value=answer, side_effect=side_effect),
    )


def _requested(llm) -> list[str]:
    return llm.generate_lsp_inflection_gaps.await_args.kwargs["requested"]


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
async def test_disabled_language_keeps_old_full_prompt(monkeypatch, enabled):
    calls: list = []
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", _source({}, calls=calls))
    llm = _llm()
    llm.generate_lsp_inflection.return_value = {"verbs": {"non_finite": {"infinitiv": "gehen"}}}
    profile = _profile("de")
    inf = await fetch_lsp_inflection(llm, profile, "gehen", "verb")
    assert calls == []
    llm.generate_lsp_inflection_gaps.assert_not_awaited()
    assert "check" not in inf
    assert has_required_inflection(
        {"inflection": inf}, pos="verb", lemma="gehen", learning_lang="de"
    )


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
async def test_japanese_masu_form_fills_every_person_field(monkeypatch, enabled):
    monkeypatch.setattr(enabled, "inflection_check_langs", "ja")
    lookup = _source({"catalog_masu": "食べます", "catalog_potential": "食べられる"}, code="ja")
    monkeypatch.setattr(enrich_mod, "lookup_mapped_inflection", lookup)
    llm = _llm({"forms": {}})
    inf = await fetch_lsp_inflection(llm, _profile("ja"), "食べる", "verb")
    requested = set(_requested(llm))
    assert not {k for k in requested if k.startswith("tenses/masu/")}
    assert "tenses/imperative/form" not in requested
    assert inf["verbs"]["tenses"]["masu"]["karera"] == "食べます"
    assert inf["verbs"]["tenses"]["imperative"]["form"] == "食べろ"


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
    inf = await fetch_lsp_inflection(llm, _profile("fr"), lemma, "verb")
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
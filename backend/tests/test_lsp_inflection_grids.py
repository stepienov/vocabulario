"""Tests for the independent, versioned inflection-grid contract."""

import asyncio
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError

from app.api.v1.meta import get_lsp_manifest
from app.lsp.constants import SUPPORTED_L2_LANGS
from app.lsp.loader import parse_manifest_yaml
from app.lsp.models import InflectionGrids, LanguageManifest
from app.lsp.registry import get_manifest

_SYNC_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "lsp_sync.py"
_SYNC_SPEC = spec_from_file_location("lsp_sync_for_tests", _SYNC_SCRIPT)
assert _SYNC_SPEC is not None and _SYNC_SPEC.loader is not None
_SYNC_MODULE = module_from_spec(_SYNC_SPEC)
_SYNC_SPEC.loader.exec_module(_SYNC_MODULE)
audit_manifest = _SYNC_MODULE.audit_manifest


def dimension(label, **values):
    return {"label": label, "values": values}


def grids_with(category, value):
    categories = {
        key: {"state": "invariant"}
        for key in ("verb", "noun", "adj", "adv", "pron", "det", "num")
    }
    categories[category] = value
    return {"version": 1, "categories": categories}


def polish_noun():
    return {
        "state": "conditional",
        "axes": {
            "case": dimension("Case", nominative="Nominative", genitive="Genitive"),
            "number": dimension("Number", singular="Singular", plural="Plural"),
        },
        "features": {
            "number_class": dimension(
                "Number class",
                singular_only="Singular only",
                plural_only="Plural only",
                both="Both",
            )
        },
        "slots": [
            {
                "key": "genitive_singular",
                "label": "Genitive singular",
                "axes": {"case": "genitive", "number": "singular"},
                "kind": "synthetic",
                "when": [{"feature": "number_class", "one_of": ["singular_only", "both"]}],
            },
            {
                "key": "nominative_plural",
                "label": "Nominative plural",
                "axes": {"case": "nominative", "number": "plural"},
                "kind": "synthetic",
                "when": [{"feature": "number_class", "one_of": ["plural_only", "both"]}],
            },
        ],
    }


def test_manifest_grid_round_trip_preserves_legacy_contract():
    original = get_manifest("pl")
    raw = original.model_dump()
    raw["inflection_grids"] = grids_with("noun", polish_noun())
    parsed = LanguageManifest.model_validate(raw)
    restored = LanguageManifest.model_validate_json(parsed.model_dump_json())
    assert restored.inflection_grids == parsed.inflection_grids
    assert restored.as_language_pack_dict() == original.as_language_pack_dict()
    assert restored.tense_keys() == original.tense_keys()


def test_existing_lsp_endpoint_does_not_expose_unreleased_grid(monkeypatch):
    raw = get_manifest("pl").model_dump()
    raw["inflection_grids"] = grids_with("noun", polish_noun())
    manifest = LanguageManifest.model_validate(raw)
    monkeypatch.setattr("app.api.v1.meta.get_manifest", lambda _: manifest)
    response = asyncio.run(get_lsp_manifest("pl"))
    assert "inflection_grids" not in response
    assert response["verbs"] is not None


@pytest.mark.parametrize(
    ("category", "value"),
    [
        ("noun", polish_noun()),
        (
            "adj",
            {
                "state": "grid",
                "axes": {
                    "case": dimension("Case", nominative="Nominative"),
                    "number": dimension("Number", singular="Singular"),
                    "gender": dimension("Gender", masculine="Masculine"),
                    "declension": dimension("Declension", strong="Strong", weak="Weak"),
                },
                "slots": [
                    {
                        "key": "nominative_singular_masculine_strong",
                        "label": "Nominative singular masculine, strong",
                        "axes": {
                            "case": "nominative",
                            "number": "singular",
                            "gender": "masculine",
                            "declension": "strong",
                        },
                        "kind": "synthetic",
                    }
                ],
            },
        ),
        (
            "adj",
            {
                "state": "conditional",
                "features": {"class": dimension("Class", i="i", na="na")},
                "slots": [
                    {
                        "key": "i_past",
                        "label": "i past",
                        "kind": "synthetic",
                        "when": [{"feature": "class", "one_of": ["i"]}],
                    },
                    {
                        "key": "na_past",
                        "label": "na past",
                        "kind": "construction",
                        "when": [{"feature": "class", "one_of": ["na"]}],
                    },
                ],
            },
        ),
        ("verb", {"state": "invariant"}),
    ],
)
def test_grid_examples_can_be_represented(category, value):
    grids = InflectionGrids.model_validate(grids_with(category, value))
    assert grids.categories[category].state == value["state"]


def test_unknown_word_feature_is_not_treated_as_invariant():
    category = InflectionGrids.model_validate(
        grids_with("noun", polish_noun())
    ).categories["noun"]
    slot = next(slot for slot in category.slots if slot.key == "genitive_singular")

    assert category.slot_applicability(slot, {}) is None
    assert category.slot_applicability(slot, {"number_class": "singular_only"}) is True
    assert category.slot_applicability(slot, {"number_class": "plural_only"}) is False
    assert category.slot_applicability(slot, {"number_class": "unclassified"}) is None


def test_conditional_and_conditions_preserve_unknown_until_decidable():
    category = get_manifest("en").inflection_grids.categories["noun"]
    plural = next(slot for slot in category.slots if slot.key == "plural")

    assert category.slot_applicability(plural, {}) is None
    assert category.slot_applicability(plural, {"countability": "countable"}) is None
    assert category.slot_applicability(plural, {"countability": "uncountable"}) is False
    assert category.slot_applicability(
        plural, {
            "countability": "countable",
            "plural_class": "irregular",
            "number_class": "singular_plural",
        }
    ) is True
    assert category.slot_applicability(
        plural, {"number_class": "singular_only"}
    ) is False


def test_invariant_category_cannot_expose_slots():
    invariant = InflectionGrids.model_validate(
        grids_with("verb", {"state": "invariant"})
    ).categories["verb"]

    assert invariant.state == "invariant"
    assert invariant.slots == []


@pytest.mark.parametrize("code", sorted(SUPPORTED_L2_LANGS))
def test_all_language_manifests_define_all_grid_categories(code):
    manifest = get_manifest(code)
    assert manifest.inflection_grids is not None
    assert set(manifest.inflection_grids.categories) == {
        "verb", "noun", "adj", "adv", "pron", "det", "num"
    }
    assert audit_manifest(code, manifest) == []


@pytest.mark.parametrize("code", sorted(SUPPORTED_L2_LANGS))
def test_unknown_classification_stays_unknown_in_conditional_manifest_slots(code):
    grids = get_manifest(code).inflection_grids
    assert grids is not None
    for category in grids.categories.values():
        if category.state != "conditional":
            continue
        conditioned = next(slot for slot in category.slots if slot.when)
        assert category.slot_applicability(conditioned, {}) is None


@pytest.mark.parametrize(
    "source",
    [
        "code: pl\ncode: ru\n",
        "code: pl\nnested:\n  key: first\n  key: second\n",
    ],
)
def test_yaml_loader_rejects_duplicate_keys(source):
    with pytest.raises(yaml.YAMLError, match="duplicate mapping key"):
        parse_manifest_yaml(source)


def test_language_specific_grids_cover_required_non_cartesian_cases():
    polish = get_manifest("pl").inflection_grids.categories["noun"]
    assert set(polish.axes["case"].values) == {
        "nom", "gen", "dat", "acc", "ins", "loc", "voc"
    }
    assert set(polish.axes["number"].values) == {"singular", "plural"}
    assert {
        (slot.axes["case"], slot.axes["number"])
        for slot in polish.slots
    } == {
        (case, number)
        for case in polish.axes["case"].values
        for number in polish.axes["number"].values
    }

    german_adj = get_manifest("de").inflection_grids.categories["adj"]
    assert set(german_adj.axes["declension"].values) == {"strong", "weak", "mixed"}

    english = get_manifest("en").inflection_grids.categories
    assert set(english["noun"].features["plural_class"].values) == {
        "regular", "irregular"
    }
    assert set(english["adj"].features["gradation"].values) == {
        "regular", "irregular", "non_gradable"
    }

    arabic_noun = get_manifest("ar").inflection_grids.categories["noun"]
    assert "dual" in arabic_noun.axes["number"].values
    assert {"nom", "gen", "acc"} == set(arabic_noun.axes["case"].values)
    hindi_noun = get_manifest("hi").inflection_grids.categories["noun"]
    assert {"direct", "oblique", "vocative"} == set(hindi_noun.axes["case"].values)
    hindi_adj = get_manifest("hi").inflection_grids.categories["adj"]
    assert {"singular", "plural"} == set(hindi_adj.axes["number"].values)
    assert {"masc", "fem"} == set(hindi_adj.axes["gender"].values)

    turkish_noun = get_manifest("tr").inflection_grids.categories["noun"]
    assert set(turkish_noun.axes["possessor"].values) == {
        "first_singular",
        "second_singular",
        "third_singular",
        "first_plural",
        "second_plural",
        "third_plural",
    }
    japanese_adj = get_manifest("ja").inflection_grids.categories["adj"]
    assert {"i", "na", "invariant"} == set(japanese_adj.features["class"].values)
    korean_adj = get_manifest("ko").inflection_grids.categories["adj"]
    assert {"plain", "polite", "formal"} == set(
        korean_adj.axes["speech_level"].values
    )

    for code in ("zh", "vi"):
        assert get_manifest(code).inflection_grids.categories["verb"].state == "invariant"
    for code, variant in (("pt-br", "pt_br"), ("pt-pt", "pt_pt")):
        verb = get_manifest(code).inflection_grids.categories["verb"]
        assert "catalog_infinitivo_pessoal_p_eu" in {slot.key for slot in verb.slots}
        assert variant in verb.features["regional_variant"].values


def grid_slot(code, category, key):
    grid = get_manifest(code).inflection_grids.categories[category]
    return grid, next(slot for slot in grid.slots if slot.key == key)


def test_real_lexical_restrictions_and_absent_forms():
    grid, singular = grid_slot("pl", "noun", "genitive_singular")
    _, plural = grid_slot("pl", "noun", "genitive_plural")
    features = {"paradigm": "inflecting", "number_class": "plural_only"}
    assert grid.slot_applicability(singular, features) is False
    assert grid.slot_applicability(plural, features) is True
    assert grid.slot_applicability(plural, {"number_class": "plural_only"}) is None

    grid, present = grid_slot("pl", "verb", "catalog_czas_terazniejszy_p_ja")
    assert grid.slot_applicability(
        present, {"allows_czas_terazniejszy": "yes", "aspect": "perfective"}
    ) is False
    grid, future = grid_slot("pl", "verb", "future_analytic_p_ja")
    assert future.kind == "construction"
    assert grid.slot_applicability(
        future, {
            "aspect": "imperfective",
            "has_person_p_ja": "yes",
            "has_cell_future_analytic_p_ja": "yes",
        }
    ) is True
    assert grid.slot_applicability(future, {"aspect": "perfective"}) is False

    grid, dual = grid_slot("ar", "noun", "nominative_dual")
    assert grid.slot_applicability(
        dual, {"paradigm": "inflecting", "dual_class": "unavailable"}
    ) is False
    assert grid.slot_applicability(dual, {"paradigm": "inflecting"}) is None

    grid, agreement = grid_slot("de", "adj", "agreement_nom_sg_masc_mixed")
    assert grid.slot_applicability(
        agreement, {"paradigm": "inflecting", "has_agreement_sg_masc": "no"}
    ) is False
    assert grid.slot_applicability(
        agreement, {"paradigm": "inflecting", "has_agreement_sg_masc": "yes"}
    ) is True


def test_irregular_comparison_and_lexical_class_conditions():
    grid, synthetic = grid_slot("en", "adj", "comparative_synthetic")
    _, analytic = grid_slot("en", "adj", "comparative_analytic")
    irregular = {"gradation": "irregular", "comparison_style": "synthetic"}
    assert grid.slot_applicability(synthetic, irregular) is True
    assert grid.slot_applicability(analytic, irregular) is False
    assert grid.slot_applicability(synthetic, {"gradation": "non_gradable"}) is False
    assert grid.slot_applicability(synthetic, {"gradation": "irregular"}) is None
    assert analytic.kind == "construction"

    grid, na_past = grid_slot("ja", "adj", "na_past")
    assert grid.slot_applicability(na_past, {"class": "na"}) is True
    assert grid.slot_applicability(na_past, {"class": "i"}) is False
    assert na_past.kind == "construction"

    grid, pron_object = grid_slot("en", "pron", "function_object")
    assert grid.slot_applicability(pron_object, {"lexical_class": "personal"}) is None
    assert grid.slot_applicability(
        pron_object, {"lexical_class": "personal", "has_function_object": "yes"}
    ) is True
    assert grid.slot_applicability(
        pron_object, {"lexical_class": "demonstrative", "has_function_object": "yes"}
    ) is True
    assert grid.slot_applicability(
        pron_object, {"lexical_class": "reflexive", "has_function_object": "no"}
    ) is False

    grid, short = grid_slot("ru", "adj", "short_sg_fem")
    assert grid.slot_applicability(short, {"has_short_sg_fem": "no"}) is False


def test_personless_verbs_and_regional_personal_infinitive():
    for code in ("ja", "ko"):
        verb = get_manifest(code).inflection_grids.categories["verb"]
        assert "person" not in verb.axes
        assert all("person" not in slot.axes for slot in verb.slots)
    grid, infinitive = grid_slot("pt-pt", "verb", "catalog_infinitivo_pessoal_p_eu")
    assert grid.slot_applicability(
        infinitive,
        {
            "allows_infinitivo_pessoal": "yes",
            "regional_variant": "pt_pt",
            "has_person_p_eu": "yes",
            "has_cell_catalog_infinitivo_pessoal_p_eu": "yes",
        },
    ) is True
    assert grid.slot_applicability(
        infinitive, {"allows_infinitivo_pessoal": "yes", "regional_variant": "pt_br"}
    ) is False
    assert grid.slot_applicability(
        infinitive,
        {
            "allows_infinitivo_pessoal": "yes",
            "regional_variant": "pt_pt",
            "has_person_p_eu": "yes",
            "has_cell_catalog_infinitivo_pessoal_p_eu": "no",
        },
    ) is False
    grid, agreement = grid_slot("hi", "verb", "aspect_perfective_sg_fem")
    assert agreement.kind == "construction"
    assert grid.slot_applicability(agreement, {}) is None
    assert grid.slot_applicability(agreement, {"has_aspect_perfective_sg_fem": "no"}) is False
    _, potential = grid_slot("ja", "verb", "potential")
    assert potential.axes == {"form": "potential"}
    turkish, negative = grid_slot("tr", "verb", "negative_simdi_zaman_p_ben")
    assert turkish.slot_applicability(
        negative,
        {"allows_simdi_zaman": "yes", "has_person_p_ben": "yes", "has_negative_simdi_zaman": "no"},
    ) is False
    _, clitic = grid_slot("fr", "pron", "stress_clitic")
    assert clitic.axes == {"stress": "clitic"}
    grid, indirect = grid_slot("es", "pron", "clitic_indirect")
    assert grid.slot_applicability(
        indirect, {"lexical_class": "personal", "has_clitic_indirect": "yes"}
    ) is True
    assert grid.slot_applicability(
        indirect, {"lexical_class": "personal", "has_clitic_indirect": "no"}
    ) is False
    grid, masculine_genitive = grid_slot("pl", "pron", "case_gen_sg_masc")
    assert grid.slot_applicability(
        masculine_genitive,
        {"lexical_class": "personal", "has_case_gen_sg_masc": "no"},
    ) is False


@pytest.mark.parametrize("code", sorted(SUPPORTED_L2_LANGS - {"ja", "ko", "vi", "zh"}))
def test_finite_slots_have_only_their_own_person_gate(code):
    verb = get_manifest(code).inflection_grids.categories["verb"]
    for cell in verb.slots:
        person = cell.axes.get("person")
        if person is not None:
            assert [
                condition.feature for condition in cell.when
                if condition.feature.startswith("has_person_")
            ] == ["has_person_" + person]


def test_sync_audit_rejects_missing_regional_variant_metadata():
    manifest = get_manifest("pt-br").model_copy(deep=True)
    manifest.inflection_grids.categories["verb"].features.pop("regional_variant")

    assert any("regional_variant" in error for error in audit_manifest("pt-br", manifest))


def test_sync_audit_detects_missing_or_misaddressed_catalog_cell():
    manifest = get_manifest("pl").model_copy(deep=True)
    verb = manifest.inflection_grids.categories["verb"]
    cell = next(slot for slot in verb.slots if slot.key == "catalog_czas_terazniejszy_p_ja")
    cell.axes["person"] = "p_ty"
    assert any("błędne osie slotu" in error for error in audit_manifest("pl", manifest))
    verb.slots.remove(cell)
    assert any("brak slotów" in error for error in audit_manifest("pl", manifest))


def test_sync_detects_android_legacy_key_mismatch(monkeypatch, capsys):
    extract = _SYNC_MODULE.extract_android_tense_keys

    def missing_polish_tense(code):
        keys = extract(code)
        if code == "pl":
            keys.discard("czas_terazniejszy")
        return keys

    monkeypatch.setattr(_SYNC_MODULE, "extract_android_tense_keys", missing_polish_tense)
    assert _SYNC_MODULE.main() == 1
    assert "pl: tylko w LSP: ['czas_terazniejszy']" in capsys.readouterr().out


@pytest.mark.parametrize(
    "error",
    [
        "missing_category",
        "duplicate_slot",
        "bad_state",
        "bad_axis",
        "bad_value",
        "bad_feature",
        "bad_feature_value",
        "unconditional_conditional",
        "invariant_with_slots",
    ],
)
def test_invalid_grids_are_rejected(error):
    raw = grids_with("noun", polish_noun())
    noun = raw["categories"]["noun"]
    if error == "missing_category":
        del raw["categories"]["num"]
    elif error == "duplicate_slot":
        noun["slots"].append(deepcopy(noun["slots"][0]))
    elif error == "bad_state":
        noun["state"] = "missing"
    elif error == "bad_axis":
        noun["slots"][0]["axes"]["gender"] = "masculine"
    elif error == "bad_value":
        noun["slots"][0]["axes"]["case"] = "invalid"
    elif error == "bad_feature":
        noun["slots"][0]["when"][0]["feature"] = "unknown"
    elif error == "bad_feature_value":
        noun["slots"][0]["when"][0]["one_of"] = ["unknown"]
    elif error == "unconditional_conditional":
        for slot in noun["slots"]:
            slot["when"] = []
    elif error == "invariant_with_slots":
        noun["state"] = "invariant"
    with pytest.raises(ValidationError):
        InflectionGrids.model_validate(raw)

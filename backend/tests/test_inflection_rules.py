"""E-006/F-004/T-005: formy składane regułą, odmowy i pierwszeństwo źródła."""

from __future__ import annotations

import pytest

from app.services.inflection_mapping import MappedForm, MappedInflection, Provenance
from app.services.inflection_rules import APPROVED_RULES, apply_rules

PROV = Provenance(
    source="src",
    revision="rev",
    sha256="0" * 64,
    license="CC-BY-SA-4.0",
    url="https://example.invalid",
    attribution="Source",
    license_url="https://creativecommons.org/licenses/by-sa/4.0/",
    entry="7",
)


def mapped(language, lemma, forms, *, inputs=None, conflicts=()):
    result = MappedInflection(language, lemma, "verb", 1, "conditional")
    result.forms = {slot: MappedForm(text, [PROV], None) for slot, text in forms.items()}
    result.conflicts = {slot: [] for slot in conflicts}
    result.inputs = {
        name: [MappedForm(v, [PROV], None) for v in values] for name, values in (inputs or {}).items()
    }
    return result


def texts(result):
    return {slot: form.text for slot, form in result.forms.items()}


@pytest.mark.parametrize(("participle", "lemma"), [("hablado", "hablar"), ("hecho", "hacer")])
def test_spanish_compound_tenses_use_fixed_haber_and_source_participle(participle, lemma):
    result = apply_rules(mapped("es", lemma, {"catalog_participio": participle}))
    out = texts(result)
    assert out["catalog_preterito_perfecto_p_yo"] == f"he {participle}"
    assert out["catalog_preterito_pluscuamperfecto_p_ellos"] == f"habían {participle}"
    assert out["catalog_futuro_perfecto_p_vosotros"] == f"habréis {participle}"
    assert out["catalog_condicional_compuesto_p_tu"] == f"habrías {participle}"
    form = result.forms["catalog_preterito_perfecto_p_el"]
    assert form.rule == "es.haber_compound" and form.inputs == ("catalog_participio",)
    assert form.provenance[0].rule == "es.haber_compound" and form.provenance[0].entry == "7"
    assert not result.refusals


@pytest.mark.parametrize(
    ("forms", "conflicts", "reason"),
    [
        ({}, (), "input_missing"),
        ({"catalog_participio": "hablando"}, (), "input_shape"),
        ({"catalog_participio": "hablado"}, ("catalog_participio",), "input_conflict"),
    ],
)
def test_spanish_refusal_leaves_every_compound_field_for_ai(forms, conflicts, reason):
    result = apply_rules(mapped("es", "hablar", forms, conflicts=conflicts))
    assert result.forms == {} and result.refusals == {"es.haber_compound": reason}


def test_source_form_wins_and_mismatch_is_only_reported():
    result = apply_rules(
        mapped(
            "es",
            "hablar",
            {"catalog_participio": "hablado", "catalog_preterito_perfecto_p_yo": "he habladx"},
        )
    )
    assert "catalog_preterito_perfecto_p_yo" not in result.forms
    assert result.mismatches == ["es.haber_compound"]
    assert texts(result)["catalog_preterito_perfecto_p_tu"] == "has hablado"


def test_only_approved_rules_run():
    forms = {"catalog_participio": "hablado"}
    assert apply_rules(mapped("es", "hablar", forms), approved=set()).forms == {}
    assert "fr.compound_aux" not in APPROVED_RULES


def test_english_constructions_conditionals_and_stative_refusal():
    forms = {
        "catalog_base_form": "take",
        "catalog_ing_form": "taking",
        "catalog_past_participle": "taken",
    }
    out = texts(apply_rules(mapped("en", "take", forms)))
    assert out["catalog_present_continuous_p_i"] == "am taking"
    assert out["catalog_past_continuous_p_they"] == "were taking"
    assert out["catalog_present_perfect_p_he_she_it"] == "has taken"
    assert out["catalog_future_will_p_we"] == "will take"
    assert out["catalog_going_to_p_he_she_it"] == "is going to take"
    assert out["catalog_conditionals_p_you"] == "would take"

    know = {**forms, "catalog_base_form": "know", "catalog_past_participle": "known"}
    result = apply_rules(mapped("en", "know", know))
    assert result.refusals["en.constructions"] == "stative_continuous"
    assert "catalog_present_continuous_p_i" not in result.forms
    assert texts(result)["catalog_present_perfect_p_i"] == "have known"

    assert apply_rules(mapped("en", "be", {"catalog_base_form": "be"})).forms == {}
    odd = apply_rules(mapped("en", "take", {"catalog_base_form": "took"}))
    assert odd.forms == {} and odd.refusals["en.constructions"] == "noncanonical_base"


def test_output_in_foreign_script_is_rejected():
    result = apply_rules(mapped("en", "tаke", {"catalog_base_form": "tаke"}))  # Cyrillic а
    assert result.forms == {} and result.refusals["en.conditional_would"] == "invalid_output"


PL_PAST = {"on": "robił", "ona": "robiła", "ono": "robiło", "oni": "robili", "one": "robiły"}


def _pl(lemma, past, **extra):
    forms = {f"catalog_czas_przeszly_p_{p}": t for p, t in past.items()}
    return mapped("pl", lemma, {**forms, **extra.pop("forms", {})}, **extra)


def test_polish_past_persons_and_conditional_from_third_person_forms():
    out = texts(apply_rules(_pl("robić", PL_PAST)))
    assert out["catalog_czas_przeszly_p_ja_m"] == "robiłem"
    assert out["catalog_czas_przeszly_p_ty_f"] == "robiłaś"
    assert out["catalog_czas_przeszly_p_my_mv"] == "robiliśmy"
    assert out["catalog_czas_przeszly_p_wy_fv"] == "robiłyście"
    assert out["catalog_tryb_przypuszczajacy_p_ja_f"] == "robiłabym"
    assert out["catalog_tryb_przypuszczajacy_p_oni"] == "robiliby"
    assert out["catalog_tryb_przypuszczajacy_p_wy_mv"] == "robilibyście"


def test_polish_agl_stem_only_changes_first_and_second_person_masculine():
    past = {"on": "mógł", "ona": "mogła", "ono": "mogło", "oni": "mogli", "one": "mogły"}
    out = texts(apply_rules(_pl("móc", past, inputs={"pl_praet_agl": ["mogł"]})))
    assert out["catalog_czas_przeszly_p_ja_m"] == "mogłem"
    assert out["catalog_czas_przeszly_p_ty_m"] == "mogłeś"
    assert out["catalog_tryb_przypuszczajacy_p_ja_m"] == "mógłbym"
    bad = apply_rules(_pl("móc", {**past, "oni": "mogły"}))
    assert bad.refusals["pl.past_person"] == "input_shape" and bad.forms == {}


def test_polish_imperfective_future_and_perfective_absent_present():
    imperf = apply_rules(
        mapped("pl", "pisać", {"catalog_bezokolicznik": "pisać"}, inputs={"pl_aspect": ["imperf"]})
    )
    assert texts(imperf)["catalog_czas_przyszly_p_ja"] == "będę pisać"
    assert texts(imperf)["catalog_czas_przyszly_p_one"] == "będą pisać"
    assert imperf.absent == {"catalog_imieslow_przeszly": "pl.aspect_absent"}

    perf = apply_rules(
        mapped("pl", "napisać", {"catalog_bezokolicznik": "napisać"}, inputs={"pl_aspect": ["perf"]})
    )
    assert not any(s.startswith("catalog_czas_przyszly") for s in perf.forms)
    assert perf.refusals["pl.future_imperfective"] == "not_imperfective"
    assert "catalog_czas_terazniejszy_p_ty" in perf.absent
    assert "catalog_imieslow_przyszly" in perf.absent

    both = apply_rules(
        mapped("pl", "anulować", {"catalog_bezokolicznik": "anulować"}, inputs={"pl_aspect": ["imperf.perf"]})
    )
    assert both.forms == {} and both.absent == {}
    assert both.refusals["pl.aspect_absent"] == "aspect_ambiguous_or_missing"

    present = apply_rules(
        mapped(
            "pl",
            "napisać",
            {"catalog_czas_terazniejszy_p_ty": "piszesz"},
            inputs={"pl_aspect": ["perf"]},
        )
    )
    assert present.absent == {} and present.refusals["pl.aspect_absent"] == "source_has_form"


def test_german_future_and_french_gerondif():
    de = texts(apply_rules(mapped("de", "machen", {"catalog_infinitiv": "machen"})))
    assert de["catalog_futur_i_p_ich"] == "werde machen"
    assert de["catalog_futur_i_p_du"] == "wirst machen"
    fr = apply_rules(mapped("fr", "parler", {"catalog_participe_present": "parlant"}))
    assert texts(fr)["catalog_gerondif"] == "en parlant"
    bad = apply_rules(mapped("fr", "parler", {"catalog_participe_present": "parlé"}))
    assert bad.forms == {} and bad.refusals["fr.gerondif"] == "input_shape"


@pytest.mark.parametrize(
    ("lemma", "potential", "expected"),
    [
        ("食べる", "食べられる", "食べろ"),
        ("見る", "見られる", "見ろ"),
        ("書く", "書ける", "書け"),
        ("頑張る", "頑張れる", "頑張れ"),
        ("泳ぐ", "泳げる", "泳げ"),
        ("帰る", "帰れる", None),
        ("起きる", "起きれる", None),
        ("着る", "着れる", None),
        ("する", "できる", None),
        ("勉強する", "勉強できる", None),
    ],
)
def test_japanese_imperative_from_potential_refuses_ambiguous_classes(lemma, potential, expected):
    result = apply_rules(mapped("ja", lemma, {"catalog_potential": potential}))
    assert texts(result).get("catalog_imperative") == expected
    if expected is None:
        assert "ja.imperative" in result.refusals


FR_ON = APPROVED_RULES | {"fr.compound_aux"}


def test_french_compound_tenses_pick_auxiliary_from_closed_lists():
    voir = texts(apply_rules(mapped("fr", "voir", {"catalog_participe_passe": "vu"}), approved=FR_ON))
    assert voir["catalog_passe_compose_p_je"] == "ai vu"
    assert voir["catalog_plus_que_parfait_p_ils"] == "avaient vu"
    naitre = texts(apply_rules(mapped("fr", "naître", {"catalog_participe_passe": "né"}), approved=FR_ON))
    assert naitre["catalog_passe_compose_p_je"] == "suis né"
    assert naitre["catalog_passe_compose_p_nous"] == "sommes nés"
    assert naitre["catalog_plus_que_parfait_p_vous"] == "étiez nés"
    # prévenir is not on the être list even though venir is.
    prevenir = apply_rules(mapped("fr", "prévenir", {"catalog_participe_passe": "prévenu"}), approved=FR_ON)
    assert texts(prevenir)["catalog_passe_compose_p_il"] == "a prévenu"


@pytest.mark.parametrize(
    ("lemma", "reason"), [("passer", "dual_auxiliary"), ("se lever", "pronominal")]
)
def test_french_compound_refuses_dual_auxiliary_and_pronominal(lemma, reason):
    result = apply_rules(mapped("fr", lemma, {"catalog_participe_passe": "passé"}), approved=FR_ON)
    assert result.forms == {} and result.refusals["fr.compound_aux"] == reason
    off = apply_rules(mapped("fr", "voir", {"catalog_participe_passe": "vu"}))
    assert off.forms == {}
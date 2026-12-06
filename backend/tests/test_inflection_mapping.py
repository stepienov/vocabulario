"""Source mapping preserves slot identity, gaps, conflicts and licensing evidence."""

import gzip
import hashlib
import sqlite3

import pytest

from app.lsp.constants import SUPPORTED_L2_LANGS
from app.lsp.registry import get_manifest
from app.services.inflection_mapping import (
    lookup_mapped_inflection,
    mapping_coverage,
)
from app.services.inflection_rules import apply_rules
from app.services.inflection_sources import (
    SourceDataError,
    SourceUnavailableError,
    import_source,
    lookup_source,
)


def load(tmp_path, source, content, index=None):
    artifact = tmp_path / f"{source}.data"
    if source == "polimorf":
        artifact.write_bytes(gzip.compress(content.encode("utf-8")))
    else:
        artifact.write_text(content, encoding="utf-8")
    index = index or tmp_path / "index.sqlite"
    import_source(index, source, artifact, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest())
    return index


@pytest.mark.parametrize(
    ("source", "language", "pos", "lemma", "content", "slot", "expected"),
    [
        ("morphynet-eng", "en", "noun", "mouse", "mouse\tmice\tN|PL\t-\n", "plural", "mice"),
        (
            "morphynet-eng",
            "en",
            "adj",
            "good",
            "good\tbetter\tADJ|CMPR\tgood|er\n",
            "comparative_synthetic",
            "better",
        ),
        (
            "morphynet-deu",
            "de",
            "verb",
            "gehen",
            "gehen\tging\tV;IND;PST;1;SG\t-\n",
            "catalog_prateritum_p_ich",
            "ging",
        ),
        (
            "morphynet-deu",
            "de",
            "noun",
            "Haus",
            "Haus\tHäuser\tN;NOM;PL;NEUT\t-\n",
            "nominative_plural",
            "Häuser",
        ),
        (
            "morphynet-fra",
            "fr",
            "noun",
            "cheval",
            "cheval\tchevaux\tN;MASC|PL\t-\n",
            "nominative_plural",
            "chevaux",
        ),
        (
            "morphynet-fra",
            "fr",
            "verb",
            "manger",
            "manger\tmangeons\tV|IND;PRS;1;PL\t-\n",
            "catalog_present_p_nous",
            "mangeons",
        ),
        (
            "unimorph-spa",
            "es",
            "verb",
            "ir",
            "ir\tfui\tV;IND;PST;PFV;1;SG\n",
            "catalog_preterito_indefinido_p_yo",
            "fui",
        ),
        (
            "unimorph-spa-seg1",
            "es",
            "verb",
            "tener",
            "tener\ttengo\tV|IND;PRS;1;SG\ttener|o\n",
            "catalog_presente_p_yo",
            "tengo",
        ),
        (
            "unimorph-spa",
            "es",
            "adj",
            "bueno",
            "bueno\tbuena\tADJ;FEM;SG\n",
            "agreement_sg_fem",
            "buena",
        ),
        ("unimorph-jpn", "ja", "verb", "行く", "行く\t行った\tV;PST;PFV\n", "catalog_ta", "行った"),
        (
            "polimorf",
            "pl",
            "noun",
            "kot",
            "kota\tkot\tsubst:sg:gen:m2\tpospolita\n",
            "genitive_singular",
            "kota",
        ),
        (
            "polimorf",
            "pl",
            "verb",
            "czytać",
            "czytasz\tczytać\tfin:sg:sec:imperf\t\n",
            "catalog_czas_terazniejszy_p_ty",
            "czytasz",
        ),
        (
            "polimorf",
            "pl",
            "adv",
            "dobrze",
            "lepiej\tdobrze\tadv:com\t\n",
            "comparative_synthetic",
            "lepiej",
        ),
        (
            "morphit-ud",
            "it",
            "noun",
            "uomo",
            "uomini\tuomo\tNOUN\tGender=Masc|Number=Plur\n",
            "nominative_plural",
            "uomini",
        ),
        (
            "morphit-ud",
            "it",
            "verb",
            "andare",
            "andai\tandare\tVERB\tMood=Ind|Number=Sing|Person=1|Tense=Past|VerbForm=Fin\n",
            "catalog_passato_remoto_p_io",
            "andai",
        ),
        (
            "morphit-ud",
            "it",
            "det",
            "il",
            "la\til\tDET\tDefinite=Def|Gender=Fem|Number=Sing|PronType=Art\n",
            "agreement_sg_fem",
            "la",
        ),
        (
            "morphynet-deu",
            "de",
            "adj",
            "gut",
            "gut\tbesser\tADJ;CMPR\t-\n",
            "comparative_synthetic",
            "besser",
        ),
        (
            "morphynet-fra",
            "fr",
            "adj",
            "beau",
            "beau\tbelles\tADJ;FEM;PL\t-\n",
            "agreement_pl_fem",
            "belles",
        ),
        (
            "unimorph-spa",
            "es",
            "noun",
            "casa",
            "casa\tcasas\tN;FEM;PL\n",
            "nominative_plural",
            "casas",
        ),
        (
            "polimorf",
            "pl",
            "adj",
            "dobry",
            "dobrego\tdobry\tadj:sg:gen:m1.m2.m3:pos\tpospolita\n",
            "agreement_gen_sg_masc",
            "dobrego",
        ),
        (
            "morphit-ud",
            "it",
            "adj",
            "bello",
            "bella\tbello\tADJ\tGender=Fem|Number=Sing\n",
            "agreement_sg_fem",
            "bella",
        ),
        ("morphit-ud", "it", "adv", "bene", "bene\tbene\tADV\t_\n", "positive", "bene"),
        (
            "morphit-ud",
            "it",
            "pron",
            "io",
            "io\tio\tPRON\tNumber=Sing|Person=1|PronType=Prs\n",
            "number_singular",
            "io",
        ),
        ("morphit-ud", "it", "num", "due", "due\tdue\tNUM\tNumType=Card\n", "cardinal", "due"),
    ],
)
def test_each_selected_source_maps_observed_shape_to_exact_slot(
    tmp_path, source, language, pos, lemma, content, slot, expected, monkeypatch
):
    index = load(tmp_path, source, content)
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: pytest.fail("network lookup"))
    result = lookup_mapped_inflection(index, language, lemma, pos, source_ids=[source])
    assert result.forms[slot].text == expected
    evidence = result.forms[slot].provenance[0]
    assert (
        evidence.source == source
        and evidence.sha256
        and evidence.attribution
        and evidence.license_url
    )
    expected_applicability = True if slot == "positive" else None
    assert result.forms[slot].applicability is expected_applicability
    assert set(result.forms).issubset(
        {s.key for s in get_manifest(language).inflection_grids.categories[pos].slots}
    )
    absent = lookup_mapped_inflection(
        index, language, "vocabulariozzsyntheticnotaword", pos, source_ids=[source]
    )
    assert absent.forms == {} and absent.unavailable_slots


def test_regular_and_irregular_forms_do_not_use_segmentation_as_surface(tmp_path):
    index = load(
        tmp_path,
        "morphynet-eng",
        "good\tbetter\tADJ|CMPR\tgood|er\nsmall\tsmaller\tADJ|CMPR\tsmall|er\n",
    )
    for lemma, expected in [("good", "better"), ("small", "smaller")]:
        result = lookup_mapped_inflection(index, "en", lemma, "adj")
        assert result.forms["comparative_synthetic"].text == expected
        assert "comparative_analytic" not in result.forms


@pytest.mark.parametrize(
    ("lemma", "past", "polite", "te"),
    [
        ("行く", "行った", "行きました", "行って"),
        ("書く", "書いた", "書きました", "書いて"),
        ("泳ぐ", "泳いだ", "泳ぎました", "泳いで"),
    ],
)
def test_japanese_te_rule_uses_only_plain_past_and_keeps_input_provenance(
    tmp_path, lemma, past, polite, te
):
    index = load(
        tmp_path,
        "unimorph-jpn",
        f"{lemma}\t{past}\tV;PST;PFV\n{lemma}\t{polite}\tV;PST;PFV;POL;FOREG\n",
    )
    result = lookup_mapped_inflection(index, "ja", lemma, "verb")
    assert result.forms["catalog_te"].text == te
    assert result.forms["catalog_te"].provenance[0].rule == "ja_plain_past_to_te"
    assert result.forms["catalog_ta"].text == past
    assert result.issues


def test_english_constructions_require_bases_and_confirmed_word_features(tmp_path):
    index = load(
        tmp_path,
        "morphynet-eng",
        "go\tgo\tV;NFIN;IMP+SBJV\t-\ngo\tgoing\tV|V.PTCP;PRS\t-\ngo\tgone\tV;V.PTCP;PST\t-\n",
    )
    unknown = lookup_mapped_inflection(index, "en", "go", "verb")
    assert "catalog_present_perfect_p_he_she_it" not in unknown.forms
    category = get_manifest("en").inflection_grids.categories["verb"]
    features = {"paradigm": "inflecting"}
    slot = next(s for s in category.slots if s.key == "catalog_present_perfect_p_he_she_it")
    features.update({c.feature: c.one_of[0] for c in slot.when})
    result = lookup_mapped_inflection(index, "en", "go", "verb", features=features)
    assert result.forms[slot.key].text == "has gone"
    assert result.forms[slot.key].provenance[0].rule == "en_present_perfect"
    assert not result.forms[slot.key].applicability is None
    missing = load(tmp_path, "morphynet-eng", "go\tgo\tV;NFIN;IMP+SBJV\t-\n")
    assert (
        slot.key
        not in lookup_mapped_inflection(missing, "en", "go", "verb", features=features).forms
    )


def test_explicitly_inapplicable_slot_is_not_filled_and_unknown_is_not_invariant(tmp_path):
    index = load(tmp_path, "morphynet-eng", "mouse\tmice\tN|PL\t-\n")
    unknown = lookup_mapped_inflection(index, "en", "mouse", "noun")
    assert unknown.forms["plural"].applicability is None
    result = lookup_mapped_inflection(
        index, "en", "mouse", "noun", features={"number_class": "singular_only"}
    )
    assert "plural" not in result.forms and "plural" not in result.unavailable_slots
    assert result.category_state == "conditional"


def test_german_homographs_require_gender_and_variants_are_not_guessed(tmp_path):
    index = load(
        tmp_path,
        "german-nouns",
        "lemma,pos,genus,nominativ plural,nominativ plural 1,dativ singular*\n"
        "Band,Substantiv,m,Bände,,Bande\nBand,Substantiv,f,Bands,,\n",
    )
    unknown = lookup_mapped_inflection(index, "de", "Band", "noun", source_ids=["german-nouns"])
    assert not unknown.forms and all(i.reason == "ambiguous_homograph" for i in unknown.issues)
    result = lookup_mapped_inflection(
        index, "de", "Band", "noun", features={"gender": "masc"}, source_ids=["german-nouns"]
    )
    assert result.forms["nominative_plural"].text == "Bände"
    assert "dative_singular" not in result.forms
    assert any(i.reason == "unverified_variant" for i in result.issues)


def test_conflicting_sources_are_reported_without_overwriting_or_mixing(tmp_path):
    index = load(
        tmp_path, "german-nouns", "lemma,pos,genus,nominativ plural\nHaus,Substantiv,n,Häuser\n"
    )
    load(tmp_path, "morphynet-deu", "Haus\twrong\tN;NOM;PL;NEUT\t-\n", index)
    result = lookup_mapped_inflection(index, "de", "Haus", "noun")
    assert "nominative_plural" not in result.forms
    assert {v.text for v in result.conflicts["nominative_plural"]} == {"Häuser", "wrong"}
    assert "nominative_plural" in result.unavailable_slots
    load(tmp_path, "morphynet-deu", "Haus\tHäuser\tN;NOM;PL;NEUT\t-\n", index)
    result = lookup_mapped_inflection(index, "de", "Haus", "noun")
    assert len(result.forms["nominative_plural"].provenance) == 2


def test_unknown_tags_lost_ud_clitics_and_source_metadata_do_not_become_forms(tmp_path, caplog):
    index = load(
        tmp_path, "morphynet-eng", "go\tcountable\tN;PL\t-\nmouse\tmice\tN;PL;MYSTERY\t-\n"
    )
    assert not lookup_mapped_inflection(index, "en", "go", "noun").forms
    assert not lookup_mapped_inflection(index, "en", "mouse", "noun").forms
    assert "diagnostics" in caplog.text
    index = load(
        tmp_path,
        "morphit-ud",
        "andando\tandare\tVERB\tVerbForm=Ger\nandandoci\tandare\tVERB\tVerbForm=Ger\n",
    )
    result = lookup_mapped_inflection(index, "it", "andare", "verb")
    gerund = result.forms["catalog_gerundio"]
    assert gerund.text == "andando" and gerund.provenance[0].rule == "it_variant_filter"
    assert "catalog_gerundio" not in result.conflicts


@pytest.mark.parametrize("language", sorted(SUPPORTED_L2_LANGS))
def test_all_16_languages_and_seven_categories_have_explicit_sources_or_gaps(tmp_path, language):
    coverage = mapping_coverage()
    assert set(coverage) == SUPPORTED_L2_LANGS
    assert set(coverage[language]) == {"verb", "noun", "adj", "adv", "pron", "det", "num"}
    for pos, info in coverage[language].items():
        if not info["sources"]:
            result = lookup_mapped_inflection(
                tmp_path / "nonexistent.sqlite", language, "sample", pos
            )
            assert not result.forms
            assert result.unavailable_slots == list(info["slots"])
        assert set(info["supported_slots"]).issubset(info["slots"])


def test_unqualified_sources_regional_variants_and_failures_cannot_be_silent(tmp_path):
    for language, source in [
        ("en", "unimorph-eng"),
        ("pt-br", "unimorph-por"),
        ("pt-pt", "unimorph-por"),
    ]:
        with pytest.raises(SourceDataError, match="qualified"):
            lookup_mapped_inflection(
                tmp_path / "missing.sqlite", language, "sample", "verb", source_ids=[source]
            )
    with pytest.raises(SourceUnavailableError):
        lookup_mapped_inflection(tmp_path / "missing.sqlite", "en", "sample", "noun")
    with pytest.raises(SourceDataError):
        lookup_mapped_inflection(tmp_path / "missing.sqlite", "not-a-language", "sample", "noun")
    with pytest.raises(SourceDataError):
        lookup_mapped_inflection(
            tmp_path / "missing.sqlite",
            "en",
            "sample",
            "noun",
            features={"number_class": "unknown"},
        )


def test_new_importers_rollback_and_preserve_notices_on_invalid_update(tmp_path):
    for source, content in [
        ("morphynet-eng", "mouse\tmice\tN|PL\t-\n"),
        ("morphit-ud", "uomini\tuomo\tNOUN\tNumber=Plur|Gender=Masc\n"),
        ("polimorf", "kota\tkot\tsubst:sg:gen:m2\tpospolita\n"),
    ]:
        index = load(tmp_path, source, content)
        language, lemma = {
            "morphynet-eng": ("en", "mouse"),
            "morphit-ud": ("it", "uomo"),
            "polimorf": ("pl", "kot"),
        }[source]
        before = lookup_source(index, source, language, lemma, "noun")
        with pytest.raises(SourceDataError):
            load(tmp_path, source, "broken\n", index)
        assert lookup_source(index, source, language, lemma, "noun") == before
        assert before["attribution"] and before["license_url"]


def test_mapping_rejects_stale_versions_missing_notices_and_invalid_payload_shape(tmp_path):
    index = load(tmp_path, "morphynet-eng", "mouse\tmice\tN|PL\t-\n")
    with sqlite3.connect(index) as db:
        db.execute("UPDATE sources SET revision = 'unreviewed'")
    with pytest.raises(SourceUnavailableError, match="version"):
        lookup_mapped_inflection(index, "en", "mouse", "noun")
    index = load(tmp_path, "morphynet-eng", "mouse\tmice\tN|PL\t-\n")
    with sqlite3.connect(index) as db:
        db.execute("UPDATE sources SET attribution = ''")
    with pytest.raises(SourceUnavailableError, match="notices"):
        lookup_mapped_inflection(index, "en", "mouse", "noun")
    index = load(tmp_path, "morphynet-eng", "mouse\tmice\tN|PL\t-\n")
    with sqlite3.connect(index) as db:
        db.execute("UPDATE forms SET payload = '[]'")
    with pytest.raises(SourceUnavailableError, match="payload"):
        lookup_mapped_inflection(index, "en", "mouse", "noun")


@pytest.mark.parametrize("field,value", [("url", "https://example.invalid"), ("language", "de")])
def test_mapping_rejects_wrong_source_identity(tmp_path, field, value):
    index = load(tmp_path, "morphynet-eng", "mouse\tmice\tN|PL\t-\n")
    with sqlite3.connect(index) as db:
        db.execute(f"UPDATE sources SET {field} = ?", (value,))
    with pytest.raises(SourceUnavailableError):
        lookup_mapped_inflection(index, "en", "mouse", "noun")


def test_polish_syncretism_pronouns_numerals_and_third_person_past(tmp_path):
    index = load(
        tmp_path,
        "polimorf",
        "mnie\tja\tppron12:sg:gen.acc:m1.m2.m3:pri:akc\tpospolita\n"
        "dwóch\tdwa\tnum:pl:gen:m1.m2.m3:rec\tpospolita\n"
        "czytała\tczytać\tpraet:sg:f:imperf\tpospolita\n",
    )
    pron = lookup_mapped_inflection(index, "pl", "ja", "pron")
    assert pron.forms["case_gen"].text == "mnie"
    assert pron.forms["case_acc_sg_masc"].text == "mnie"
    numeral = lookup_mapped_inflection(index, "pl", "dwa", "num")
    assert numeral.forms["agreement_pl_personal_gen"].text == "dwóch"
    assert numeral.forms["agreement_pl_nonpersonal_gen"].text == "dwóch"
    past = lookup_mapped_inflection(index, "pl", "czytać", "verb")
    assert past.forms["catalog_czas_przeszly_p_ona"].text == "czytała"
    assert "catalog_czas_przeszly_p_ja_f" not in past.forms


def test_polish_aspect_and_unknown_modifiers_do_not_change_word_identity(tmp_path):
    index = load(
        tmp_path,
        "polimorf",
        "czytasz\tczytać\tfin:sg:sec:imperf\tpospolita\n"
        "fake\tczytać\tfin:sg:sec:imperf:UNKNOWN\tpospolita\n",
    )
    result = lookup_mapped_inflection(
        index, "pl", "czytać", "verb", features={"aspect": "perfective"}
    )
    assert "catalog_czas_terazniejszy_p_ty" not in result.forms
    result = lookup_mapped_inflection(index, "pl", "czytać", "verb")
    assert result.forms["catalog_czas_terazniejszy_p_ty"].text == "czytasz"
    assert result.issues


def test_contradictory_known_tags_are_not_a_successful_form(tmp_path):
    index = load(tmp_path, "unimorph-spa", "ir\tfake\tV;IND;PRS;PST;PFV;1;SG\n")
    result = lookup_mapped_inflection(index, "es", "ir", "verb", source_ids=("unimorph-spa",))
    assert not result.forms and result.issues[0].reason == "contradictory_tags"


@pytest.mark.parametrize(
    ("form", "person", "expected", "needed"),
    [
        ("present_continuous", "p_i", "am going", "gerund"),
        ("past_continuous", "p_they", "were going", "gerund"),
        ("present_perfect", "p_he_she_it", "has gone", "participle"),
        ("past_perfect", "p_you", "had gone", "participle"),
        ("future_will", "p_we", "will go", "base"),
        ("going_to", "p_he_she_it", "is going to go", "base"),
        ("future_continuous", "p_i", "will be going", "gerund"),
        ("future_perfect", "p_you", "will have gone", "participle"),
        ("present_perfect_continuous", "p_he_she_it", "has been going", "gerund"),
        ("past_perfect_continuous", "p_we", "had been going", "gerund"),
        ("future_perfect_continuous", "p_they", "will have been going", "gerund"),
    ],
)
def test_each_english_construction_requires_its_input_and_keeps_rule(
    tmp_path, form, person, expected, needed
):
    inputs = {
        "base": "go\tgo\tV;NFIN;IMP+SBJV\t-\n",
        "gerund": "go\tgoing\tV;V.PTCP;PRS\t-\n",
        "participle": "go\tgone\tV;V.PTCP;PST\t-\n",
    }
    category = get_manifest("en").inflection_grids.categories["verb"]
    key = f"catalog_{form}_{person}"
    slot = next(s for s in category.slots if s.key == key)
    features = {"paradigm": "inflecting", **{c.feature: c.one_of[0] for c in slot.when}}
    index = load(tmp_path, "morphynet-eng", "".join(inputs.values()))
    result = lookup_mapped_inflection(index, "en", "go", "verb", features=features)
    assert result.forms[key].text == expected
    assert result.forms[key].provenance[0].rule == f"en_{form}"
    load(tmp_path, "morphynet-eng", "".join(v for k, v in inputs.items() if k != needed), index)
    assert key not in lookup_mapped_inflection(index, "en", "go", "verb", features=features).forms


def test_optional_polish_pronoun_stress_and_unknown_prepositional_tag(tmp_path):
    index = load(
        tmp_path,
        "polimorf",
        "ja\tja\tppron12:sg:nom:m1.m2.m3.f.n1.n2:pri\tpospolita\n"
        "fake\tja\tppron12:sg:gen:m1:pri:UNKNOWN\tpospolita\n",
    )
    result = lookup_mapped_inflection(index, "pl", "ja", "pron")
    assert result.forms["case_nom"].text == "ja"
    assert result.forms["number_singular"].text == "ja"
    assert "case_gen" not in result.forms and result.issues


@pytest.mark.parametrize(
    "record",
    [
        "walk\tdoes not walk\tV;IND;PRS;3;SG;NEG\t-\n",
        "walk\twalk\tV;SBJV;PRS;3;SG\t-\n",
        "walk\tto walk\tV;NFIN\t-\n",
    ],
)
def test_english_known_but_incompatible_tags_cannot_fill_positive_or_bare_forms(tmp_path, record):
    index = load(tmp_path, "morphynet-eng", record)
    result = lookup_mapped_inflection(index, "en", "walk", "verb")
    assert not result.forms and result.issues and result.unavailable_slots


@pytest.mark.parametrize(
    ("lemma", "content", "slot", "expected"),
    [
        # Decision 1: -ra (LGSPEC1) is the card form; -se (LGSPEC2) is never a second candidate.
        (
            "hacer",
            "hacer\thiciera\tV;SBJV;PST;LGSPEC1;1;SG\nhacer\thiciese\tV;SBJV;PST;LGSPEC2;1;SG\n",
            "catalog_imperfecto_subjuntivo_p_yo",
            "hiciera",
        ),
        ("hacer", "hacer\thiciere\tV;SBJV;FUT;1;SG\n", "catalog_futuro_subjuntivo_p_yo", "hiciere"),
        (
            "tener",
            "tener\ttienes\tV;IND;PRS;2;SG\ntener\ttenés\tV;IND;PRS;2;SG\n",
            "catalog_presente_p_tu",
            "tienes",
        ),
        (
            "tener",
            "tener\ttengas\tV;SBJV;PRS;2;SG\ntener\ttengás\tV;SBJV;PRS;2;SG\n",
            "catalog_presente_subjuntivo_p_tu",
            "tengas",
        ),
        (
            "hablar",
            "hablar\thabla\tV;IMP;2;SG\nhablar\thablá\tV;IMP;2;SG\n",
            "catalog_imperativo_afirmativo_p_tu",
            "habla",
        ),
    ],
)
def test_spanish_subjunctive_specs_and_voseo_variants_resolve_to_card_form(
    tmp_path, lemma, content, slot, expected
):
    index = load(tmp_path, "unimorph-spa", content)
    result = lookup_mapped_inflection(index, "es", lemma, "verb", source_ids=["unimorph-spa"])
    assert result.forms[slot].text == expected and slot not in result.conflicts
    assert "hiciese" not in {f.text for f in result.forms.values()}


def test_spanish_unknown_tu_variant_pair_stays_a_conflict(tmp_path):
    content = "tener\ttienes\tV;IND;PRS;2;SG\ntener\ttenes\tV;IND;PRS;2;SG\n"
    index = load(tmp_path, "unimorph-spa", content)
    result = lookup_mapped_inflection(index, "es", "tener", "verb", source_ids=["unimorph-spa"])
    assert "catalog_presente_p_tu" in result.conflicts


def test_spanish_accent_difference_does_not_prove_voseo(tmp_path):
    content = (
        "freír\tfrías\tV;SBJV;PRS;2;SG;INFM\n"
        "freír\tfrias\tV;SBJV;PRS;2;SG;INFM\n"
    )
    index = load(tmp_path, "unimorph-spa", content)
    result = lookup_mapped_inflection(index, "es", "freír", "verb", source_ids=["unimorph-spa"])
    assert "catalog_presente_subjuntivo_p_tu" in result.conflicts
    assert "catalog_presente_subjuntivo_p_tu" not in result.forms


@pytest.mark.parametrize(
    ("lemma", "content"),
    [
        (
            "erlöschen",
            (
                "erlöschen\tlöschen\tV;NFIN\t-\n"
                "erlöschen\tlöschte\tV;IND;PST;1;SG\t-\n"
                "erlöschen\tgelöscht\tV;V.PTCP;PST\t-\n"
            ),
        ),
        (
            "verdanken",
            (
                "verdanken\tverdanken\tV;NFIN\t-\n"
                "verdanken\tverbüßen\tV;NFIN\t-\n"
                "verdanken\tverdanke\tV;IND;PRS;1;SG\t-\n"
            ),
        ),
    ],
)
def test_german_noncanonical_infinitive_rejects_the_source_paradigm(tmp_path, lemma, content):
    result = lookup_mapped_inflection(load(tmp_path, "morphynet-deu", content), "de", lemma, "verb")
    assert not result.forms
    assert any(issue.reason == "noncanonical_infinitive" for issue in result.issues)


def test_german_negative_infinitive_does_not_discard_valid_paradigm(tmp_path):
    content = (
        "gehen\tgehen\tV;NFIN\t-\n"
        "gehen\tnicht gehen\tV;NFIN;NEG\t-\n"
        "gehen\tging\tV;IND;PST;1;SG\t-\n"
    )
    result = lookup_mapped_inflection(load(tmp_path, "morphynet-deu", content), "de", "gehen", "verb")
    assert result.forms["catalog_prateritum_p_ich"].text == "ging"


def test_italian_variants_drop_clitics_apocope_and_present_participle(tmp_path):
    index = load(
        tmp_path,
        "morphit-ud",
        "vengono\tvenire\tVERB\tMood=Ind|Number=Plur|Person=3|Tense=Pres|VerbForm=Fin\n"
        "vengon\tvenire\tVERB\tMood=Ind|Number=Plur|Person=3|Tense=Pres|VerbForm=Fin\n"
        "veniente\tvenire\tVERB\tNumber=Sing|Tense=Pres|VerbForm=Part\n"
        "venendo\tvenire\tVERB\tVerbForm=Ger\n",
    )
    result = lookup_mapped_inflection(index, "it", "venire", "verb")
    assert result.forms["catalog_presente_p_loro"].text == "vengono"
    assert result.forms["catalog_gerundio"].text == "venendo"
    assert "catalog_gerundio" not in result.conflicts


@pytest.mark.parametrize(
    ("pair", "expected"), [(("mach", "mache"), "mache"), (("rechne", "rechn"), "rechne")]
)
def test_german_du_imperative_prefers_long_form_only_for_e_pair(tmp_path, pair, expected):
    content = "".join(f"machen\t{p}\tV;IMP;2;SG\t-\n" for p in pair)
    result = lookup_mapped_inflection(load(tmp_path, "morphynet-deu", content), "de", "machen", "verb")
    assert result.forms["catalog_imperativ_p_du"].text == expected
    assert result.forms["catalog_imperativ_p_du"].provenance[0].rule == "de_imperativ_du_long"
    other = "machen\tmach\tV;IMP;2;SG\t-\nmachen\tmachet\tV;IMP;2;SG\t-\n"
    result = lookup_mapped_inflection(load(tmp_path, "morphynet-deu", other), "de", "machen", "verb")
    assert "catalog_imperativ_p_du" in result.conflicts


def test_polish_agl_stem_participles_and_aspect_are_rule_inputs(tmp_path):
    index = load(
        tmp_path,
        "polimorf",
        "mógł\tmóc\tpraet:sg:m1.m2.m3:imperf:nagl\tpospolita\n"
        "mogł\tmóc\tpraet:sg:m1.m2.m3:imperf:agl\tpospolita\n"
        "mogąc\tmóc\tpcon:imperf\tpospolita\n"
        "zrobiwszy\tzrobić\tpant:perf\tpospolita\n"
        "zrobił\tzrobić\tpraet:sg:m1.m2.m3:perf\tpospolita\n",
    )
    moc = lookup_mapped_inflection(index, "pl", "móc", "verb")
    assert moc.forms["catalog_czas_przeszly_p_on"].text == "mógł"
    assert "catalog_czas_przeszly_p_on" not in moc.conflicts
    assert [f.text for f in moc.inputs["pl_praet_agl"]] == ["mogł"]
    assert {f.text for f in moc.inputs["pl_aspect"]} == {"imperf"}
    assert moc.forms["catalog_imieslow_przyszly"].text == "mogąc"
    zrobic = lookup_mapped_inflection(index, "pl", "zrobić", "verb")
    assert zrobic.forms["catalog_imieslow_przeszly"].text == "zrobiwszy"
    assert {f.text for f in zrobic.inputs["pl_aspect"]} == {"perf"}


def test_french_compound_rule_requires_person_evidence_from_index(tmp_path):
    index = load(
        tmp_path,
        "morphynet-fra",
        "falloir\tfallu\tV|V.PTCP;PST\t-\n"
        "falloir\tfallait\tV|IND;PST;IPFV;3;SG\t-\n"
        "naître\tné\tV|V.PTCP;PST\t-\n"
        "naître\tnais\tV|IND;PRS;1;SG\t-\n"
        "naître\tnais\tV|IND;PRS;2;SG\t-\n"
        "naître\tnaît\tV|IND;PRS;3;SG\t-\n"
        "naître\tnaissons\tV|IND;PRS;1;PL\t-\n"
        "naître\tnaissez\tV|IND;PRS;2;PL\t-\n"
        "naître\tnaissent\tV|IND;PRS;3;PL\t-\n",
    )
    falloir = lookup_mapped_inflection(index, "fr", "falloir", "verb")
    refused = apply_rules(falloir, approved={"fr.compound_aux"})
    assert not refused.forms
    assert refused.refusals["fr.compound_aux"] == "person_paradigm_incomplete"

    naitre = lookup_mapped_inflection(index, "fr", "naître", "verb")
    result = apply_rules(naitre, approved={"fr.compound_aux"})
    assert result.forms["catalog_passe_compose_p_je"].text == "suis né"
    assert result.forms["catalog_passe_compose_p_nous"].text == "sommes nés"
    assert len(result.forms["catalog_passe_compose_p_je"].inputs) == 7
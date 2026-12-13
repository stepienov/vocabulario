"""Offline source imports remain atomic and keep source identity."""

import hashlib
import sqlite3

import pytest

from app.services.inflection_sources import (
    SOURCES,
    SourceDataError,
    SourceUnavailableError,
    import_source,
    lookup_source,
)


def load(tmp_path, content, source="unimorph-eng"):
    artifact = tmp_path / "artifact"
    artifact.write_text(content, encoding="utf-8")
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    index = tmp_path / "index.sqlite"
    count = import_source(index, source, artifact, sha256=digest)
    return index, artifact, count


@pytest.mark.parametrize("source", [s for s, src in SOURCES.items() if src.format == "unimorph"])
def test_each_unimorph_source_is_available_offline_with_provenance(tmp_path, source, monkeypatch):
    index, _, count = load(tmp_path, "sample\tsamples\tN;PL\nsample\tsampled\tV;PST\n", source)
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **kw: pytest.fail("network lookup"))
    result = lookup_source(index, source, SOURCES[source].language, "sample", "noun")
    assert count == 2
    assert [entry["data"]["form"] for entry in result["entries"]] == ["samples"]
    assert result["revision"] == SOURCES[source].revision
    assert result["license"] == SOURCES[source].license
    assert result["sha256"]
    assert lookup_source(index, source, SOURCES[source].language, "absent", "noun")["entries"] == []


def test_german_homographs_keep_rows_and_raw_attributes(tmp_path):
    index, _, _ = load(
        tmp_path,
        "lemma,pos,genus,nominativ plural\nBand,Substantiv,n,Bänder\nBand,Substantiv,m,Bände\n",
        "german-nouns",
    )
    result = lookup_source(index, "german-nouns", "de", "Band", "noun")
    assert [entry["data"]["genus"] for entry in result["entries"]] == ["n", "m"]
    assert len({entry["id"] for entry in result["entries"]}) == 2
    assert lookup_source(index, "german-nouns", "de", "Band", "verb")["entries"] == []


def test_malformed_german_update_preserves_committed_data(tmp_path):
    index, artifact, _ = load(
        tmp_path,
        "lemma,pos,genus,nominativ plural\nBand,Substantiv,n,Bänder\n",
        "german-nouns",
    )
    before = lookup_source(index, "german-nouns", "de", "Band", "noun")
    artifact.write_text("lemma,pos,genus,nominativ plural\nBand,Substantiv\n", encoding="utf-8")
    with pytest.raises(SourceDataError):
        import_source(
            index,
            "german-nouns",
            artifact,
            sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
        )
    assert lookup_source(index, "german-nouns", "de", "Band", "noun") == before


def test_reimport_and_update_replace_only_selected_source(tmp_path):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    import_source(
        index, "unimorph-spa", artifact, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest()
    )
    load(tmp_path, "sample\tnew\tN;PL\n")
    load(tmp_path, "sample\tnew\tN;PL\n")
    assert len(lookup_source(index, "unimorph-eng", "en", "sample", "noun")["entries"]) == 1
    assert (
        lookup_source(index, "unimorph-spa", "es", "sample", "noun")["entries"][0]["data"]["form"]
        == "old"
    )


@pytest.mark.parametrize("content", ["sample\tnew\tN;PL\nbroken\n", "", "x\tx\tUNKNOWN\n"])
def test_failed_update_rolls_back_rows_and_metadata(tmp_path, content):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    before = lookup_source(index, "unimorph-eng", "en", "sample", "noun")
    artifact.write_text(content, encoding="utf-8")
    with pytest.raises(SourceDataError):
        import_source(
            index,
            "unimorph-eng",
            artifact,
            sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
        )
    assert lookup_source(index, "unimorph-eng", "en", "sample", "noun") == before


def test_bad_checksum_does_not_change_existing_source(tmp_path):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    before = lookup_source(index, "unimorph-eng", "en", "sample", "noun")
    with pytest.raises(SourceDataError, match="checksum"):
        import_source(index, "unimorph-eng", artifact, sha256="0" * 64)
    assert lookup_source(index, "unimorph-eng", "en", "sample", "noun") == before


def test_pronoun_tag_on_verb_does_not_change_headword_pos(tmp_path):
    index, _, _ = load(tmp_path, "sample\tsampleme\tV;DAT;PRO;1;SG\n")
    assert lookup_source(index, "unimorph-eng", "en", "sample", "verb")["entries"]
    assert not lookup_source(index, "unimorph-eng", "en", "sample", "pron")["entries"]


def test_portuguese_participles_preserve_verb_identity(tmp_path):
    index, _, _ = load(tmp_path, "sample\tsampled\tV.PTCP;FEM;SG;PST\n", "unimorph-por")
    result = lookup_source(index, "unimorph-por", "pt-pt", "sample", "verb")
    assert result["entries"][0]["data"]["tags"] == "V.PTCP;FEM;SG;PST"


def test_empty_source_forms_are_excluded_and_reported(tmp_path, caplog):
    index, _, count = load(tmp_path, "sample\t\tN;PL\nsample\tsamples\tN;PL\n")
    assert count == 1
    assert "excluded 1 empty source forms" in caplog.text
    assert len(lookup_source(index, "unimorph-eng", "en", "sample", "noun")["entries"]) == 1


def test_import_verifies_private_snapshot_not_mutated_input(tmp_path, monkeypatch):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    from app.services import inflection_sources

    original = inflection_sources._rows

    def mutate_input(snapshot, source):
        artifact.write_text("sample\tchanged\tN;PL\n", encoding="utf-8")
        yield from original(snapshot, source)

    monkeypatch.setattr(inflection_sources, "_rows", mutate_input)
    import_source(
        index,
        "unimorph-eng",
        artifact,
        sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
    )
    assert (
        lookup_source(index, "unimorph-eng", "en", "sample", "noun")["entries"][0]["data"]["form"]
        == "old"
    )


def test_corrupt_payload_is_an_error(tmp_path):
    index, _, _ = load(tmp_path, "sample\told\tN;PL\n")
    with sqlite3.connect(index) as db:
        db.execute("UPDATE forms SET payload = 'invalid JSON'")
    with pytest.raises(SourceUnavailableError, match="corrupt"):
        lookup_source(index, "unimorph-eng", "en", "sample", "noun")


def test_missing_unloaded_and_corrupt_index_are_errors_not_word_absence(tmp_path):
    with pytest.raises(SourceUnavailableError):
        lookup_source(tmp_path / "absent", "unimorph-eng", "en", "sample", "noun")
    index, _, _ = load(tmp_path, "sample\tsamples\tN;PL\n")
    with pytest.raises(SourceUnavailableError):
        lookup_source(index, "unimorph-spa", "es", "sample", "noun")
    index.write_bytes(b"not a database")
    with pytest.raises(SourceUnavailableError):
        lookup_source(index, "unimorph-eng", "en", "sample", "noun")


def test_portuguese_variant_is_not_claimed_and_lemmas_preserve_accents(tmp_path):
    index, _, _ = load(tmp_path, "ônibus\tônibus\tN;PL\n", "unimorph-por")
    for language in ("pt-br", "pt-pt"):
        result = lookup_source(index, "unimorph-por", language, "o\u0302nibus", "noun")
        assert result["variant"] is None
        assert result["entries"]
    assert lookup_source(index, "unimorph-por", "pt-br", "onibus", "noun")["entries"] == []
    with pytest.raises(SourceDataError):
        lookup_source(index, "unimorph-por", "es", "ônibus", "noun")


def test_interrupted_generator_rolls_back(tmp_path, monkeypatch):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    before = lookup_source(index, "unimorph-eng", "en", "sample", "noun")

    def interrupted(*args):
        yield "sample", "noun", "2", '{"form":"new"}'
        raise KeyboardInterrupt()

    monkeypatch.setattr("app.services.inflection_sources._rows", interrupted)
    with pytest.raises(KeyboardInterrupt):
        import_source(
            index,
            "unimorph-eng",
            artifact,
            sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
        )
    assert lookup_source(index, "unimorph-eng", "en", "sample", "noun") == before


def test_reader_during_update_sees_only_committed_source(tmp_path, monkeypatch):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")

    def concurrent(*args):
        result = lookup_source(index, "unimorph-eng", "en", "sample", "noun")
        assert result["entries"][0]["data"]["form"] == "old"
        yield "sample", "noun", "2", '{"form":"new"}'

    monkeypatch.setattr("app.services.inflection_sources._rows", concurrent)
    import_source(
        index, "unimorph-eng", artifact, sha256=hashlib.sha256(artifact.read_bytes()).hexdigest()
    )
    assert (
        lookup_source(index, "unimorph-eng", "en", "sample", "noun")["entries"][0]["data"]["form"]
        == "new"
    )


def test_metadata_and_forms_share_one_read_snapshot(tmp_path, monkeypatch):
    index, artifact, _ = load(tmp_path, "sample\told\tN;PL\n")
    before = lookup_source(index, "unimorph-eng", "en", "sample", "noun")
    with sqlite3.connect(index) as db:
        db.execute("PRAGMA journal_mode=WAL")
    artifact.write_text("sample\tnew\tN;PL\n", encoding="utf-8")
    checksum = hashlib.sha256(artifact.read_bytes()).hexdigest()
    original_connect = sqlite3.connect
    updated = []

    def connect(*args, **kwargs):
        db = original_connect(*args, **kwargs)
        if kwargs.get("uri"):

            def update_between_reads(statement):
                if statement.startswith("SELECT entry, payload") and not updated:
                    import_source(index, "unimorph-eng", artifact, sha256=checksum)
                    updated.append(True)

            db.set_trace_callback(update_between_reads)
        return db

    monkeypatch.setattr(sqlite3, "connect", connect)
    assert lookup_source(index, "unimorph-eng", "en", "sample", "noun") == before
    assert updated
    assert lookup_source(index, "unimorph-eng", "en", "sample", "noun")["sha256"] == checksum

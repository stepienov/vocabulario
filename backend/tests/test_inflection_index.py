"""E-006/F-004/T-003: index build swaps atomically and readiness reports index problems."""

import hashlib
import os
import time

import pytest

from app.core import readiness
from app.core.config import Settings
from app.services import inflection_index as ii
from app.services.inflection_sources import SourceDataError

ARTIFACTS = {
    "unimorph-jpn": "食べる\t食べた\tV;PST\n食べる\t食べます\tV;PRS;POL\n",
    "unimorph-spa": "comer\tcomí\tV;IND;PST;1;SG;PFV\n",
}
SHA = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in ARTIFACTS.items()}


def fetch_from(contents):
    calls = []

    def fetch(url, target):
        source_id = next(s for s in contents if ii.SOURCES[s].url == url)
        calls.append(source_id)
        target.write_bytes(contents[source_id].encode())

    fetch.calls = calls
    return fetch


def build(target, contents=ARTIFACTS, **kwargs):
    return ii.build_index(
        target, sources=tuple(ARTIFACTS), fetch=fetch_from(contents), sha256=SHA,
        expected_rows={"unimorph-jpn": 2, "unimorph-spa": 1}, **kwargs,
    )


def test_every_qualified_source_has_a_pinned_artifact():
    assert set(ii.required_sources()) == set(ii.PINNED_SHA256) == set(ii.PINNED_ROWS)
    assert ii.required_sources(["es"]) == ("unimorph-spa", "unimorph-spa-seg1", "unimorph-spa-seg2")
    assert ii.required_sources(["ru", "pt-br"]) == ()


def test_build_downloads_verifies_and_swaps_in_a_complete_index(tmp_path):
    target = tmp_path / "data" / "inflection.sqlite"
    assert build(target) == {"unimorph-jpn": 2, "unimorph-spa": 1}
    assert ii.verify_index(target, ARTIFACTS, sha256=SHA, deep=True) == []
    assert [p.name for p in target.parent.iterdir()] == ["inflection.sqlite"]


def test_build_uses_local_artifacts_without_download(tmp_path):
    artifacts = tmp_path / "artifacts"
    artifacts.mkdir()
    for source_id, content in ARTIFACTS.items():
        (artifacts / source_id).write_bytes(content.encode())
    fetch = fetch_from({})
    ii.build_index(
        tmp_path / "i.sqlite", sources=tuple(ARTIFACTS), artifacts=artifacts, fetch=fetch, sha256=SHA,
        expected_rows=None,
    )
    assert fetch.calls == []


@pytest.mark.parametrize(
    "contents",
    [
        {**ARTIFACTS, "unimorph-spa": "tampered\tx\tV;PST\n"},
        {**ARTIFACTS, "unimorph-spa": None},
    ],
)
def test_failed_rebuild_keeps_the_previous_index(tmp_path, contents):
    target = tmp_path / "inflection.sqlite"
    build(target)
    before = target.read_bytes()

    def fetch(url, path):
        source_id = next(s for s in ARTIFACTS if ii.SOURCES[s].url == url)
        if contents[source_id] is None:
            raise OSError("connection reset")
        path.write_bytes(contents[source_id].encode())

    with pytest.raises((SourceDataError, OSError)):
        ii.build_index(target, sources=tuple(ARTIFACTS), fetch=fetch, sha256=SHA)
    assert target.read_bytes() == before
    assert [p.name for p in tmp_path.iterdir()] == ["inflection.sqlite"]


def test_build_rejects_unexpected_row_counts(tmp_path):
    target = tmp_path / "inflection.sqlite"
    with pytest.raises(SourceDataError, match="failed verification"):
        ii.build_index(
            target, sources=tuple(ARTIFACTS), fetch=fetch_from(ARTIFACTS), sha256=SHA,
            expected_rows={"unimorph-jpn": 3},
        )
    assert not target.exists()


def test_verify_names_missing_mismatched_and_unreadable_indexes(tmp_path):
    target = tmp_path / "inflection.sqlite"
    assert ii.verify_index(target, ["unimorph-jpn"]) == ["index missing"]
    build(target)
    assert ii.verify_index(target, ["unimorph-jpn"]) == ["unimorph-jpn: revision or checksum mismatch"]
    assert ii.verify_index(target, ["polimorf"], sha256=SHA) == ["polimorf: not imported"]
    garbage = tmp_path / "garbage.sqlite"
    garbage.write_bytes(b"not a database" * 100)
    assert ii.verify_index(garbage, ["unimorph-jpn"], sha256=SHA) == ["index unreadable (DatabaseError)"]


def test_readiness_problem_is_cached_until_the_file_changes(tmp_path, monkeypatch):
    monkeypatch.setattr(ii, "PINNED_SHA256", SHA)
    monkeypatch.setattr(ii, "_ready_cache", None)
    target = tmp_path / "inflection.sqlite"
    langs = frozenset({"ja"})
    assert ii.readiness_problem(frozenset(), None) is None
    assert ii.readiness_problem(langs, None) == "inflection index not configured"
    assert ii.readiness_problem(langs, target) == "inflection index missing"
    build(target)
    assert ii.readiness_problem(langs, target) is None
    calls = []
    monkeypatch.setattr(ii, "verify_index", lambda *a, **k: calls.append(a) or [])
    assert ii.readiness_problem(langs, target) is None
    assert calls == []
    target.write_bytes(b"x" * 10)
    os.utime(target, ns=(time.time_ns(), time.time_ns() + 1_000_000))
    assert ii.readiness_problem(langs, target) is None
    assert len(calls) == 1


def test_cli_verify_fails_for_a_missing_index(tmp_path, capsys):
    assert ii.main(["verify", "--index", str(tmp_path / "none.sqlite"), "--langs", "ja"]) == 1
    assert "index missing" in capsys.readouterr().out


async def test_ready_is_503_when_enabled_check_has_no_index(tmp_path, monkeypatch, caplog):
    from httpx import ASGITransport, AsyncClient

    from app.main import create_app

    monkeypatch.setattr(ii, "_ready_cache", None)
    monkeypatch.setattr(readiness, "_schema_ready", True)
    monkeypatch.setattr(readiness, "_last_failure", None)
    missing = tmp_path / "secret-dir" / "inflection.sqlite"
    settings = Settings(
        _env_file=None, inflection_check_langs="ja", inflection_source_index=str(missing)
    )
    monkeypatch.setattr(readiness, "get_settings", lambda: settings)
    async with AsyncClient(transport=ASGITransport(app=create_app()), base_url="http://t") as c:
        response = await c.get("/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert "inflection index missing" in caplog.text
    assert "secret-dir" not in caplog.text + response.text

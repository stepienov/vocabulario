"""Testy hooków jakości Claude Code z E-007/F-002 etap b (`.claude/hooks/`), kryteria 3 i 4."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".claude" / "hooks"
RUFF = [sys.executable, "-m", "ruff"]


def _load(name: str):
    sys.path.insert(0, str(HOOKS))
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


post_ruff = _load("post_ruff")
post_ui_strings = _load("post_ui_strings")
ci_marker = _load("ci_marker")
stop_ci = _load("stop_ci_reminder")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _context(capsys) -> str:
    out = capsys.readouterr().out
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


@pytest.fixture
def project(tmp_path, monkeypatch):
    (tmp_path / "backend").mkdir()
    shutil.copy(ROOT / "backend" / "pyproject.toml", tmp_path / "backend" / "pyproject.toml")
    (tmp_path / "scripts").mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    return tmp_path


# Kryterium 3: ruff check --fix po edycji

BODY = "\n\ndef f(x):\n    return x  + 1\n"


@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_ruff_hook_removes_unused_import_and_keeps_the_rest(project, monkeypatch, capsys, tool):
    monkeypatch.setattr(post_ruff, "find_ruff", lambda root: RUFF)
    path = project / "scripts" / "x.py"
    path.write_text("import os\n" + BODY, encoding="utf-8")
    post_ruff.handle({"tool_name": tool, "tool_input": {"file_path": str(path)}})
    assert path.read_text(encoding="utf-8") == BODY  # bez formatowania: puste linie i `x  + 1` zostają
    assert "poprawił" in _context(capsys)


def test_ruff_hook_reports_errors_it_cannot_fix(project, monkeypatch, capsys):
    monkeypatch.setattr(post_ruff, "find_ruff", lambda root: RUFF)
    path = project / "backend" / "y.py"
    path.write_text("def f():\n    return nieznana\n", encoding="utf-8")
    post_ruff.handle({"tool_name": "Edit", "tool_input": {"file_path": str(path)}})
    text = _context(capsys)
    assert "nie poprawia" in text and "F821" in text


def test_ruff_hook_is_silent_for_clean_files_and_ignores_other_paths(project, monkeypatch, capsys):
    monkeypatch.setattr(post_ruff, "find_ruff", lambda root: RUFF)
    clean = project / "scripts" / "ok.py"
    clean.write_text("def f():\n    return 1\n", encoding="utf-8")
    (project / "docs").mkdir()
    other = project / "docs" / "z.py"
    other.write_text("import os\n", encoding="utf-8")
    post_ruff.handle({"tool_name": "Edit", "tool_input": {"file_path": str(clean)}})
    post_ruff.handle({"tool_name": "Edit", "tool_input": {"file_path": str(other)}})
    assert capsys.readouterr().out == ""
    assert other.read_text(encoding="utf-8") == "import os\n"


def test_ruff_hook_reports_missing_ruff_without_changes(project, monkeypatch, capsys):
    monkeypatch.setattr(post_ruff, "find_ruff", lambda root: None)
    path = project / "scripts" / "x.py"
    path.write_text("import os\n", encoding="utf-8")
    post_ruff.handle({"tool_name": "Edit", "tool_input": {"file_path": str(path)}})
    assert "Nie znaleziono" in _context(capsys)
    assert path.read_text(encoding="utf-8") == "import os\n"


# Kryterium 4: check_ui_strings.py po zmianie strings.xml


@pytest.fixture
def android(tmp_path, monkeypatch):
    shutil.copy(ROOT / "scripts" / "check_ui_strings.py", tmp_path / "check_ui_strings.py")
    (tmp_path / "scripts").mkdir()
    shutil.move(tmp_path / "check_ui_strings.py", tmp_path / "scripts" / "check_ui_strings.py")
    res = ROOT / "android" / "app" / "src" / "main" / "res"
    for strings in res.glob("values*/strings.xml"):
        target = tmp_path / strings.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(strings, target)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    return tmp_path / "android" / "app" / "src" / "main" / "res"


@pytest.mark.parametrize("tool", ["Edit", "Write"])
def test_strings_hook_reports_missing_locales(android, capsys, tool):
    path = android / "values" / "strings.xml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("</resources>", '    <string name="f002_test">Test</string>\n</resources>'), "utf-8")
    post_ui_strings.handle({"tool_name": tool, "tool_input": {"file_path": str(path)}})
    context = _context(capsys)
    assert "17 lokalizacjach" in context and "f002_test" in context


def test_strings_hook_is_silent_when_locales_are_complete(android, capsys):
    post_ui_strings.handle({"tool_name": "Edit", "tool_input": {"file_path": str(android / "values-pl" / "strings.xml")}})
    assert capsys.readouterr().out == ""


# Znacznik ci_check.py i hook Stop


def _marker_file(root: Path, session: str) -> Path:
    return root / ".claude" / "state" / "ci-check" / f"{session}.json"


def test_marker_is_written_only_after_a_passing_check(project):
    command = "PYTHONIOENCODING=utf-8 backend/.venv/Scripts/python.exe scripts/ci_check.py"
    ci_marker.handle({"session_id": "s1", "tool_input": {"command": command},
                      "tool_response": {"stdout": "✗ FAILED: ruff", "stderr": ""}})
    assert not _marker_file(project, "s1").exists()
    ci_marker.handle({"session_id": "s1", "tool_input": {"command": "echo All CI checks passed"},
                      "tool_response": {"stdout": "All CI checks passed"}})
    assert not _marker_file(project, "s1").exists()
    ci_marker.handle({"session_id": "s1", "tool_input": {"command": command},
                      "tool_response": {"stdout": "...\nAll CI checks passed\n", "stderr": ""}})
    assert json.loads(_marker_file(project, "s1").read_text(encoding="utf-8"))["time"] > 0


def test_markers_of_parallel_sessions_do_not_overwrite_each_other(project):
    for session in ("a", "b"):
        ci_marker.handle({"session_id": session, "tool_input": {"command": "python scripts/ci_check.py"},
                          "tool_response": {"stdout": "All CI checks passed"}})
    assert _marker_file(project, "a").exists() and _marker_file(project, "b").exists()
    assert stop_ci.marker_time(project, "a") > 0 and stop_ci.marker_time(project, "b") > 0


def test_marker_reads_head_without_git_like_git_does():
    expected = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    assert ci_marker.head_from_files(ROOT) == expected


@pytest.fixture
def repo(tmp_path, monkeypatch):
    for name in ("scripts/a.py", "docs/a.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x = 1\n", encoding="utf-8")
    _git(tmp_path, "init", "-q", "-b", "feat/x")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-q", "-m", "init")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    return tmp_path


def _stop(capsys, **payload) -> dict | None:
    stop_ci.handle({"session_id": "s1", **payload})
    out = capsys.readouterr().out
    return json.loads(out) if out else None


def test_stop_blocks_once_when_code_changed_without_a_check(repo, capsys):
    (repo / "scripts" / "a.py").write_text("x = 2\n", encoding="utf-8")
    result = _stop(capsys)
    assert result["decision"] == "block" and "scripts/a.py" in result["reason"]
    assert _stop(capsys, stop_hook_active=True) is None


def test_stop_passes_after_a_check_and_for_docs_only_changes(repo, capsys):
    (repo / "docs" / "a.md").write_text("zmiana\n", encoding="utf-8")
    assert _stop(capsys) is None
    (repo / "scripts" / "nowy.py").write_text("y = 1\n", encoding="utf-8")
    time.sleep(0.05)
    ci_marker.handle({"session_id": "s1", "tool_input": {"command": "python scripts/ci_check.py"},
                      "tool_response": {"stdout": "All CI checks passed"}})
    assert _stop(capsys) is None
    # znacznik innej sesji nie wystarcza
    result = _stop(capsys, session_id="s2")
    assert result and result["decision"] == "block"


@pytest.mark.skipif(not hasattr(os.stat(__file__), "st_birthtime"), reason="system bez czasu utworzenia pliku")
def test_stop_ignores_changes_older_than_the_session(repo, capsys, tmp_path_factory):
    (repo / "scripts" / "a.py").write_text("x = 3\n", encoding="utf-8")
    old = time.time() - 3600
    os.utime(repo / "scripts" / "a.py", (old, old))
    transcript = tmp_path_factory.mktemp("t") / "sesja.jsonl"
    transcript.write_text("", encoding="utf-8")
    assert _stop(capsys, transcript_path=str(transcript)) is None


def test_session_start_does_not_fall_back_to_ctime(monkeypatch, tmp_path):
    class Stat:  # jak na Linuksie: bez st_birthtime, ctime zmienia się przy dopisie
        st_ctime = time.time()

    monkeypatch.setattr(stop_ci.Path, "stat", lambda self: Stat())
    assert stop_ci.session_start({"transcript_path": str(tmp_path / "t.jsonl")}) == 0.0


def test_settings_register_quality_hooks():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    post = settings["hooks"]["PostToolUse"]
    rules = {h.get("if"): h["args"][-1].rsplit("/", 1)[-1] for group in post for h in group["hooks"]}
    for rule in ("Edit(backend/**/*.py)", "Write(backend/**/*.py)", "Edit(scripts/**/*.py)", "Write(scripts/**/*.py)"):
        assert rules[rule] == "post_ruff.py"
    assert rules["Edit(**/res/values*/strings.xml)"] == "post_ui_strings.py"
    assert rules["Write(**/res/values*/strings.xml)"] == "post_ui_strings.py"
    assert rules["Bash(*ci_check.py*)"] == "ci_marker.py"
    assert rules["PowerShell(*ci_check.py*)"] == "ci_marker.py"
    stop = settings["hooks"]["Stop"][0]["hooks"][0]
    assert stop["args"][-1].endswith("stop_ci_reminder.py") and stop["timeout"] <= 10
    ignored = subprocess.run(["git", "check-ignore", "-q", ".claude/state/ci-check/s.json"], cwd=ROOT)
    assert ignored.returncode == 0

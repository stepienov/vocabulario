"""Testy hooków sesji Claude Code z E-007/F-002 etap c (`.claude/hooks/`), kryterium 7 i log `ConfigChange`."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".claude" / "hooks"


def _load(name: str):
    sys.path.insert(0, str(HOOKS))
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


session_start = _load("session_start")
config_change = _load("config_change")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _context(capsys) -> str:
    out = capsys.readouterr().out
    return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else ""


def _doc(path: Path, status: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# Dokument\n\n**Status:** `{status}`\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    _git(tmp_path, "init", "-q", "-b", "main")
    epic = tmp_path / "docs" / "epics" / "E-007-claude-code-workflow"
    _doc(epic / "README.md", "draft")
    _doc(epic / "features" / "F-002-guardrails-and-hooks" / "README.md", "in_progress")
    _doc(epic / "features" / "F-003-project-skills" / "README.md", "draft")
    _doc(epic / "features" / "F-003-project-skills" / "tasks" / "T-001-skill.md", "ready")
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    return tmp_path


def _start(repo: Path, branch: str, capsys) -> str:
    _git(repo, "checkout", "-q", "-B", branch)
    session_start.handle({"hook_event_name": "SessionStart", "source": "startup"})
    return _context(capsys)


# Kryterium 7: gałąź taska wypisuje ścieżkę dokumentu, `main` ostrzeżenie


def test_task_branch_prints_task_document(repo, capsys):
    text = _start(repo, "feat/e-007-f-003-t-001-skill", capsys)
    assert "E-007/F-003/T-001" in text
    assert "docs/epics/E-007-claude-code-workflow/features/F-003-project-skills/tasks/T-001-skill.md" in text
    assert "`ready`" in text and "potwierdzenia" not in text


def test_feature_branch_prints_feature_document(repo, capsys):
    text = _start(repo, "feat/e-007-f-002-stage-c", capsys)
    assert "docs/epics/E-007-claude-code-workflow/features/F-002-guardrails-and-hooks/README.md" in text
    assert "`in_progress`" in text


def test_main_prints_warning(repo, capsys):
    text = _start(repo, "main", capsys)
    assert text.startswith("[hook E-007/F-002] Uwaga") and "`main`" in text


def test_unapproved_work_and_branch_without_id_mention_confirmation(repo, capsys):
    assert "potwierdzenia" in _start(repo, "docs/e-007-f-003-spec", capsys)
    assert "potwierdzenia" in _start(repo, "fix/literowka", capsys)


def test_missing_document_is_reported(repo, capsys):
    assert "brak dokumentu E-007/F-099" in _start(repo, "feat/e-007-f-099-nowy", capsys)


def test_branch_is_read_from_worktree_git_file(repo, tmp_path_factory, capsys):
    _git(repo, "-c", "user.name=test", "-c", "user.email=test@example.invalid", "commit", "-q", "--allow-empty", "-m", "start")
    worktree = tmp_path_factory.mktemp("wt") / "wt"
    _git(repo, "worktree", "add", "-q", "-b", "feat/e-007-f-002-wt", str(worktree))
    assert (worktree / ".git").is_file()
    assert session_start.current_branch(worktree) == "feat/e-007-f-002-wt"


def test_relative_gitdir_is_resolved_from_worktree(repo, tmp_path_factory, monkeypatch):
    gitdir = repo / ".git" / "worktrees" / "rel"
    gitdir.mkdir(parents=True)
    (gitdir / "HEAD").write_text("ref: refs/heads/feat/e-007-f-002-rel\n", encoding="utf-8")
    worktree = repo / "wt-rel"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: ../.git/worktrees/rel\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path_factory.mktemp("inny"))  # względna ścieżka nie może zależeć od katalogu procesu
    assert session_start.current_branch(worktree) == "feat/e-007-f-002-rel"


def test_outside_git_prints_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    session_start.handle({"hook_event_name": "SessionStart", "source": "startup"})
    assert capsys.readouterr().out == ""


# ConfigChange: linia w logu


def test_config_change_appends_log_line(repo):
    payload = {
        "hook_event_name": "ConfigChange",
        "source": "project_settings",
        "file_path": str(repo / ".claude" / "settings.json"),
        "session_id": "s-1",
    }
    config_change.handle(payload)
    config_change.handle({**payload, "source": "local_settings", "file_path": str(repo / ".claude" / "settings.local.json")})
    lines = (repo / ".claude" / "state" / "config-changes.log").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 2
    stamp, source, path, session = lines[0].split("\t")
    assert stamp.endswith("Z") and source == "project_settings" and path == ".claude/settings.json" and session == "s-1"
    assert lines[1].split("\t")[1:3] == ["local_settings", ".claude/settings.local.json"]


def test_settings_register_session_hooks():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    start = settings["hooks"]["SessionStart"][0]
    assert "matcher" not in start  # każde źródło startu: startup, resume, clear, compact
    assert start["hooks"][0]["args"][-1].endswith("session_start.py") and start["hooks"][0]["timeout"] <= 10
    change = settings["hooks"]["ConfigChange"][0]
    assert change["matcher"] == "project_settings|local_settings"
    assert change["hooks"][0]["args"][-1].endswith("config_change.py")
    ignored = subprocess.run(["git", "check-ignore", "-q", ".claude/state/config-changes.log"], cwd=ROOT)
    assert ignored.returncode == 0

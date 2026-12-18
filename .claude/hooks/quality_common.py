"""Wspólne funkcje hooków jakości z E-007/F-002 etap b.

W przeciwieństwie do strażników hooki jakości nie blokują pracy, gdy same zawiodą: błąd hooka
kończy się cicho, a kontrole i tak uruchamia `ci_check.py` i CI.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent
MARKERS_DIR = "ci-check"
MARKER_MAX_AGE = 7 * 24 * 3600


def project_root(payload: dict) -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or HOOKS_DIR.parent.parent)


def relative_posix(path: str, root: Path) -> str | None:
    """Ścieżka względem katalogu projektu z ukośnikami; None, gdy plik leży poza projektem."""
    try:
        rel = Path(path).resolve().relative_to(root.resolve()) if Path(path).is_absolute() else Path(path)
    except ValueError:
        return None
    return rel.as_posix()


def git_dir(root: Path) -> Path:
    """Katalog `.git` repozytorium albo worktree (gdzie `.git` to plik `gitdir: <ścieżka>`).

    Względny `gitdir` (`git worktree add --relative-paths`) jest liczony od katalogu worktree.
    """
    git = root / ".git"
    if git.is_file():
        git = git.parent / git.read_text(encoding="utf-8").split(":", 1)[1].strip()
    return git


def state_dir(root: Path) -> Path:
    return root / ".claude" / "state"


def marker_path(root: Path, session_id: str | None) -> Path:
    """Osobny plik znacznika na sesję, więc równoległe sesje nie nadpisują sobie wpisów."""
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session_id or "brak-sesji")
    return state_dir(root) / MARKERS_DIR / f"{safe}.json"


def context(event: str, text: str) -> None:
    """Przekazuje agentowi tekst jako `additionalContext` w tej samej turze."""
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": f"[hook E-007/F-002] {text}"}}
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


def run_quiet(handler) -> int:
    """Czyta wejście hooka i wywołuje `handler(payload)`; błąd hooka nie przerywa pracy agenta."""
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
        handler(json.loads(sys.stdin.read() or "{}"))
    except Exception as exc:  # noqa: BLE001 - hook jakości nie może zatrzymać sesji
        sys.stderr.write(f"[hook E-007/F-002] błąd hooka: {exc}\n")
    return 0

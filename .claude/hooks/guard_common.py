"""Wspólne funkcje strażników z E-007/F-002: wzorce, normalizacja ścieżek i odpowiedź dla Claude Code."""

from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from functools import lru_cache
from pathlib import Path

HOOKS_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def patterns() -> dict:
    return json.loads((HOOKS_DIR / "guard_patterns.json").read_text(encoding="utf-8"))


def project_dir(payload: dict | None = None) -> str:
    base = os.environ.get("CLAUDE_PROJECT_DIR") or (payload or {}).get("cwd") or str(HOOKS_DIR.parent.parent)
    return normalize(base)


def normalize(path: str) -> str:
    """Ujednolica ścieżkę: ukośniki, małe litery (Windows), bez `./` i końcowego `/`."""
    text = str(path).strip().strip("'\"").replace("\\", "/")
    text = re.sub(r"^/([a-zA-Z])/", r"\1:/", text)  # /c/Users -> c:/Users (Git Bash)
    text = re.sub(r"/{2,}", "/", text)
    while text.startswith("./"):
        text = text[2:]
    text = text.replace("/./", "/")
    if ".." in text.split("/"):
        text = posixpath.normpath(text)  # `.local/tmp/../backups` -> `.local/backups`
    if len(text) > 1:
        text = text.rstrip("/")
    return text.lower()


def relative(path: str, payload: dict | None = None) -> str:
    """Ścieżka względem katalogu projektu, gdy leży w nim; inaczej znormalizowana pełna ścieżka."""
    norm = normalize(path)
    root = project_dir(payload)
    if norm in ("", ".", root):
        return ""
    if norm.startswith(root + "/"):
        return norm[len(root) + 1 :]
    return norm


def is_allowed_template(path: str) -> bool:
    return any(re.search(rx, path) for rx in patterns()["allowed_path_regexes"])


def is_protected(path: str) -> bool:
    """Czy znormalizowana ścieżka wskazuje chroniony plik albo katalog."""
    if not path or is_allowed_template(path):
        return False
    return any(re.search(rx, path) for rx in patterns()["protected_path_regexes"])


def emit(decision: str, reason: str) -> None:
    """Wypisuje decyzję `deny` albo `ask` w formacie hooka `PreToolUse`."""
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": decision,
            "permissionDecisionReason": f"[strażnik E-007/F-002] {reason}",
        }
    }
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


def run(decide) -> int:
    """Czyta wejście hooka, wywołuje `decide(payload)` i wypisuje decyzję; każdy błąd kończy się odmową."""
    try:
        sys.stdin.reconfigure(encoding="utf-8")
        sys.stdout.reconfigure(encoding="utf-8")
        payload = json.loads(sys.stdin.read() or "{}")
        result = decide(payload)
    except Exception as exc:  # strażnik działa fail-closed
        emit("deny", f"strażnik nie mógł ocenić wywołania ({type(exc).__name__}: {exc}); odmowa dla bezpieczeństwa")
        return 0
    if result:
        emit(*result)
    return 0

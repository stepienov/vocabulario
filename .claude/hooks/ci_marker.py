"""Hook `PostToolUse` (E-007/F-002 etap b): znacznik udanego `ci_check.py` w `.claude/state/`.

Zapisuje dla sesji czas i `HEAD`; hook `Stop` porównuje z nim czas zmian w `backend/` i `scripts/`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import MARKER_MAX_AGE, marker_path, project_root, run_quiet  # noqa: E402

PASSED = "All CI checks passed"


def response_text(response) -> str:
    if isinstance(response, dict):
        return "\n".join(str(v) for v in response.values() if isinstance(v, str))
    return str(response or "")


def head_from_files(root: Path) -> str | None:
    """`HEAD` odczytany z plików `.git` (także w worktree), bez uruchamiania `git`."""
    git = root / ".git"
    if git.is_file():  # worktree: `gitdir: <ścieżka>`
        git = Path(git.read_text(encoding="utf-8").split(":", 1)[1].strip())
    value = (git / "HEAD").read_text(encoding="utf-8").strip()
    if not value.startswith("ref: "):
        return value
    ref = value[5:]
    common = git
    if (git / "commondir").is_file():
        common = (git / (git / "commondir").read_text(encoding="utf-8").strip()).resolve()
    for base in (git, common):
        if (base / ref).is_file():
            return (base / ref).read_text(encoding="utf-8").strip()
    for line in (common / "packed-refs").read_text(encoding="utf-8").splitlines():
        if line.endswith(" " + ref):
            return line.split()[0]
    return None


def head(root: Path) -> str | None:
    try:
        return head_from_files(root)
    except (OSError, IndexError):
        pass
    try:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, timeout=3, cwd=root)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout.strip() or None


def handle(payload: dict) -> None:
    command = (payload.get("tool_input") or {}).get("command") or ""
    response = payload.get("tool_response")
    if "ci_check.py" not in command or PASSED not in response_text(response):
        return
    if isinstance(response, dict) and response.get("interrupted"):
        return
    root = project_root(payload)
    path = marker_path(root, payload.get("session_id"))
    path.parent.mkdir(parents=True, exist_ok=True)
    now = time.time()
    tmp = path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps({"time": now, "head": head(root)}), encoding="utf-8")
    os.replace(tmp, path)  # atomowa podmiana
    for old in path.parent.glob("*.json"):  # znaczniki starszych sesji
        try:
            if now - old.stat().st_mtime > MARKER_MAX_AGE:
                old.unlink()
        except OSError:
            pass


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

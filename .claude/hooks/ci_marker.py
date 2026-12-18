"""Hook `PostToolUse` (E-007/F-002 etap b): znacznik udanego `ci_check.py` w `.claude/state/`.

Zapisuje dla sesji czas i `HEAD`; hook `Stop` porównuje z nim czas zmian w `backend/` i `scripts/`.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import STATE_FILE, project_root, run_quiet, state_dir  # noqa: E402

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
    directory = state_dir(root)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / STATE_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    data[payload.get("session_id") or "?"] = {"time": time.time(), "head": head(root)}
    # najwyżej 20 ostatnich sesji
    data = dict(sorted(data.items(), key=lambda kv: kv[1].get("time", 0))[-20:])
    path.write_text(json.dumps(data, indent=1), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

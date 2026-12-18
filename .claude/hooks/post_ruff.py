"""Hook `PostToolUse` (E-007/F-002 etap b): `ruff check --fix` na edytowanym pliku Pythona.

Działa dla `backend/**/*.py` i `scripts/**/*.py` z konfiguracją `backend/pyproject.toml`, tą samą
co `ci_check.py`. Bez `ruff format`, żeby PR-y nie dostawały niezwiązanych zmian formatowania.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import context, project_root, relative_posix, run_quiet  # noqa: E402

SCOPES = ("backend/", "scripts/")


def find_ruff(root: Path) -> list[str] | None:
    for candidate in (root / "backend" / ".venv" / "Scripts" / "ruff.exe", root / "backend" / ".venv" / "bin" / "ruff"):
        if candidate.is_file():
            return [str(candidate)]
    if shutil.which("uv"):
        return ["uv", "run", "--frozen", "--project", str(root / "backend"), "--extra", "dev", "ruff"]
    return None


def handle(payload: dict) -> None:
    root = project_root(payload)
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    rel = relative_posix(path, root)
    if not rel or not rel.endswith(".py") or not rel.startswith(SCOPES) or not (root / rel).is_file():
        return
    ruff = find_ruff(root)
    if not ruff:
        context("PostToolUse", f"Nie znaleziono `ruff` (ani `backend/.venv`, ani `uv`); `{rel}` nie został sprawdzony.")
        return
    proc = subprocess.run(
        [*ruff, "check", "--fix", "--output-format", "concise", "--config", str(root / "backend" / "pyproject.toml"),
         str(root / rel)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, cwd=root,
        env={**os.environ, "NO_COLOR": "1"},
    )
    output = (proc.stdout + proc.stderr).strip()
    fixed = "fixed" in output
    if proc.returncode == 0 and not fixed:
        return
    parts = []
    if fixed:
        parts.append(f"`ruff check --fix` poprawił `{rel}`; przeczytaj plik ponownie przed kolejną edycją.")
    if proc.returncode != 0:
        parts.append(f"`ruff` zgłasza błędy, których nie poprawia automatycznie:\n{output[-3000:]}")
    context("PostToolUse", " ".join(parts))


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

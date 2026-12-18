"""Hook `Stop` (E-007/F-002 etap b): przypomnienie o `ci_check.py` przed ogłoszeniem ukończenia.

Gdy w `backend/` lub `scripts/` są zmiany nowsze niż znacznik udanej kontroli z tej sesji, blokuje
zakończenie jeden raz. Przy `stop_hook_active` przepuszcza, więc nie powstaje pętla.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import marker_path, project_root, run_quiet  # noqa: E402

SCOPES = ("backend", "scripts")
CHECK = "PYTHONIOENCODING=utf-8 uv run --frozen --project backend --extra dev python scripts/ci_check.py"


def changed_files(root: Path) -> list[Path]:
    proc = subprocess.run(
        ["git", "status", "--porcelain", "-z", "--untracked-files=all", "--", *SCOPES],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5, cwd=root,
    )
    entries = proc.stdout.split("\0")
    files, i = [], 0
    while i < len(entries):
        entry = entries[i]
        if len(entry) > 3:
            files.append(root / entry[3:])
            if entry[0] in "RC":
                i += 1  # przy zmianie nazwy następny wpis to stara ścieżka
        i += 1
    return files


def session_start(payload: dict) -> float:
    """Czas utworzenia pliku transkrypcji; bez niego każda zmiana liczy się jako zmiana tej sesji.

    Tylko `st_birthtime` (Windows, macOS): `st_ctime` na Linuksie zmienia się przy każdym dopisie
    do transkrypcji, więc przepuszczałby zakończenie bez kontroli.
    """
    transcript = payload.get("transcript_path")
    try:
        stat = Path(transcript).stat()
    except (OSError, TypeError):
        return 0.0
    return float(getattr(stat, "st_birthtime", 0.0) or 0.0)


def marker_time(root: Path, session_id: str | None) -> float:
    try:
        data = json.loads(marker_path(root, session_id).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0.0
    return float(data.get("time", 0.0))


def last_change(files: list[Path]) -> float:
    newest = 0.0
    for path in files:
        try:
            newest = max(newest, path.stat().st_mtime)
        except OSError:
            newest = max(newest, time.time())  # usunięty plik: zmiana właśnie teraz
    return newest


def handle(payload: dict) -> None:
    if payload.get("stop_hook_active"):
        return
    root = project_root(payload)
    files = changed_files(root)
    if not files:
        return
    newest = last_change(files)
    if newest <= max(marker_time(root, payload.get("session_id")), session_start(payload)):
        return
    names = ", ".join(sorted({p.relative_to(root).as_posix() for p in files})[:5])
    sys.stdout.write(json.dumps({
        "decision": "block",
        "reason": (
            f"[hook E-007/F-002] W `backend/` lub `scripts/` są zmiany po ostatniej udanej kontroli w tej sesji "
            f"({names}). Przed ogłoszeniem ukończenia uruchom kontrolę z CONTRIBUTING.md (`{CHECK}` albo "
            "odpowiednik z CLAUDE.local.md) albo napisz wprost, że jej nie uruchamiasz i dlaczego."
        ),
    }, ensure_ascii=False))


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

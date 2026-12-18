"""Hook `ConfigChange` (E-007/F-002 etap c): log zmian ustawień w trakcie sesji.

Dopisuje linię (czas UTC, źródło, plik) do ignorowanego `.claude/state/config-changes.log`.
Niczego nie blokuje: zmiana ustawień zawsze się wczytuje, a log pokazuje ją potem właścicielowi.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import project_root, relative_posix, run_quiet, state_dir  # noqa: E402

LOG_NAME = "config-changes.log"


def handle(payload: dict) -> None:
    root = project_root(payload)
    path = payload.get("file_path") or ""
    shown = (relative_posix(path, root) or path) if path else "-"
    stamp = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    line = f"{stamp}\t{payload.get('source') or '-'}\t{shown}\t{payload.get('session_id') or '-'}\n"
    log = state_dir(root) / LOG_NAME
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as handle_:
        handle_.write(line)


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

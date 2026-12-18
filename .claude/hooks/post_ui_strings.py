"""Hook `PostToolUse` (E-007/F-002 etap b): `check_ui_strings.py` po zmianie `strings.xml`.

Brakujące lokalizacje albo skopiowany angielski tekst wracają do agenta w tej samej turze.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from quality_common import context, project_root, relative_posix, run_quiet  # noqa: E402

STRINGS_RX = re.compile(r"(^|/)res/values[^/]*/strings\.xml$")


def handle(payload: dict) -> None:
    root = project_root(payload)
    path = (payload.get("tool_input") or {}).get("file_path") or ""
    rel = relative_posix(path, root)
    if not rel or not STRINGS_RX.search(rel):
        return
    proc = subprocess.run(
        [sys.executable, "-I", "-X", "utf8", str(root / "scripts" / "check_ui_strings.py")],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20, cwd=root,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    if proc.returncode == 0:
        return
    output = (proc.stdout + proc.stderr).strip()
    context(
        "PostToolUse",
        f"`check_ui_strings.py` po zmianie `{rel}` zgłasza problemy; popraw dokładnie to, co wymienia raport. "
        "Każdy klucz musi istnieć we wszystkich 17 lokalizacjach; tekst przetłumaczony poza `values` i "
        f"`values-en` oraz wyjątkami `ALLOW_EN_COPY` w `scripts/check_ui_strings.py`.\n{output[-3000:]}",
    )


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

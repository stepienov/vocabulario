"""Sprawdzenie, czy praca idzie według planu (E-007/F-002, decyzja D-021).

Push i PR bez pytania są dozwolone tylko z gałęzi z typem i ID w nazwie (np.
`feat/e-007-f-002-stage-a`), gdy najbardziej szczegółowy dokument tego ID w `docs/epics/`
ma status `ready` albo `in_progress`, czyli został zatwierdzony przez właściciela.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

BRANCH_RX = re.compile(
    r"^(?:feat|fix|docs|chore|refactor|test|perf|ci|build|style)/e-(\d{3})(?:-f-(\d{3}))?(?:-t-(\d{3}))?(?:-|$)"
)
STATUS_RX = re.compile(r"\*\*Status:\*\*\s*`([a-z_]+)`")
APPROVED = ("ready", "in_progress")
PROTECTED_BRANCHES = ("main", "master")


def repo_state(cwd: str | None) -> tuple[str, str] | None:
    """Zwraca (katalog główny repozytorium, bieżąca gałąź) albo None, gdy to nie repozytorium."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "--show-toplevel", "--abbrev-ref", "HEAD"],
            cwd=cwd or None,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    lines = proc.stdout.splitlines()  # ścieżka repozytorium może zawierać spacje
    if proc.returncode != 0 or len(lines) != 2:
        return None
    return lines[0], lines[1]


def plan_id(branch: str) -> str | None:
    """`feat/e-007-f-002-stage-a` -> `E-007/F-002`; None, gdy nazwa nie ma ID."""
    match = BRANCH_RX.match(branch)
    if not match:
        return None
    epic, feature, task = match.groups()
    if task and not feature:
        return None  # `e-001-t-001` bez feature'a to niejednoznaczne ID, nie zatwierdzona praca
    parts = [f"E-{epic}"] + ([f"F-{feature}"] if feature else []) + ([f"T-{task}"] if task and feature else [])
    return "/".join(parts)


def doc_status(path: Path) -> str | None:
    match = STATUS_RX.search(path.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def _one(base: Path, pattern: str) -> Path | None:
    found = sorted(base.glob(pattern))
    return found[0] if len(found) == 1 else None


def plan_doc(toplevel: str, ident: str) -> tuple[Path | None, str]:
    """Najbardziej szczegółowy dokument ID w `docs/epics/`; zwraca (ścieżka, opis braku)."""
    parts = ident.split("/")
    doc = _one(Path(toplevel) / "docs" / "epics", f"{parts[0]}-*/README.md")
    if not doc:
        return None, f"brak dokumentu {parts[0]} w docs/epics"
    if len(parts) > 1:
        doc = _one(doc.parent / "features", f"{parts[1]}-*/README.md")
        if not doc:
            return None, f"brak dokumentu {'/'.join(parts[:2])} w docs/epics"
    if len(parts) > 2:
        doc = _one(doc.parent / "tasks", f"{parts[2]}-*.md")
        if not doc:
            return None, f"brak dokumentu {ident} w docs/epics"
    return doc, ""


def check_branch(toplevel: str, branch: str) -> tuple[bool, str]:
    """Czy gałąź należy do zatwierdzonej pracy z planu; zwraca (wynik, wyjaśnienie)."""
    if branch in PROTECTED_BRANCHES:
        return False, f"gałąź `{branch}` nie jest gałęzią pracy"
    ident = plan_id(branch)
    if not ident:
        return False, f"gałąź `{branch}` nie ma typu i ID z planu w nazwie (np. `feat/e-007-f-002-opis`)"
    doc, missing = plan_doc(toplevel, ident)
    if not doc:
        return False, missing
    status = doc_status(doc)
    if status not in APPROVED:
        return False, f"{ident} ma status `{status}`; bez pytania wolno pushować tylko pracę `ready` albo `in_progress`"
    return True, ident

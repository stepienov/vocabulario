"""Hook `SessionStart` (E-007/F-002 etap c): dokument pracy z nazwy gałęzi albo ostrzeżenie na `main`.

Wypisany tekst trafia do kontekstu sesji. Hook niczego nie blokuje; gdy zawiedzie, sesja startuje bez niego.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from guard_plan import APPROVED, PROTECTED_BRANCHES, doc_status, plan_doc, plan_id, repo_state  # noqa: E402
from quality_common import context, git_dir, project_root, run_quiet  # noqa: E402

EVENT = "SessionStart"


def current_branch(root: Path) -> str | None:
    """Gałąź z pliku `HEAD` bez uruchamiania `git`; `HEAD` przy odłączonym HEAD, None przy błędzie."""
    try:
        value = (git_dir(root) / "HEAD").read_text(encoding="utf-8").strip()
    except (OSError, IndexError):
        state = repo_state(str(root))
        return state[1] if state else None
    return value.removeprefix("ref: refs/heads/") if value.startswith("ref: ") else "HEAD"


def message(root: Path, branch: str | None) -> str | None:
    if branch is None:
        return None  # to nie repozytorium Git
    if branch == "HEAD":
        return "Sesja startuje z odłączonym HEAD. Do pracy utwórz gałąź z typem i ID z planu (np. `feat/e-007-f-002-opis`)."
    if branch in PROTECTED_BRANCHES:
        return (
            f"Uwaga: sesja startuje na `{branch}`. Pracę zaczynaj na gałęzi z typem i ID z planu "
            "(np. `feat/e-007-f-002-opis`) z aktualnego `main`; push na `main` jest zablokowany."
        )
    ident = plan_id(branch)
    if not ident:
        return f"Gałąź `{branch}` nie ma ID z planu w nazwie, więc push i PR będą wymagały potwierdzenia (D-021)."
    doc, missing = plan_doc(str(root), ident)
    if not doc:
        return f"Gałąź `{branch}` wskazuje {ident}, ale {missing}."
    rel = doc.relative_to(root).as_posix()
    status = doc_status(doc)
    text = f"Gałąź `{branch}` należy do {ident}. Dokument: {rel} (status `{status}`)."
    if status not in APPROVED:
        text += " Ta praca nie jest `ready` ani `in_progress`: push i PR będą wymagały potwierdzenia (D-021)."
    return text


def handle(payload: dict) -> None:
    root = project_root(payload)
    text = message(root, current_branch(root))
    if text:
        context(EVENT, text)


if __name__ == "__main__":
    raise SystemExit(run_quiet(handle))

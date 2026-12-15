"""docs/setup/konfiguracja-wdrozenia.md zgadza się z walidacją wdrożenia (E-007/F-009 etap 2)."""

from __future__ import annotations

import re
from pathlib import Path

from app.core import config
from app.core.config import Settings

from tests.test_readiness import GOOD_DEPLOYED

DOC = Path(__file__).resolve().parents[2] / "docs" / "setup" / "konfiguracja-wdrozenia.md"


def _required_variables() -> set[str]:
    section = DOC.read_text(encoding="utf-8").split("\n## Wymagane\n", 1)[1].split("\n## ", 1)[0]
    first_cells = (line.split("|")[1] for line in section.splitlines() if line.startswith("| `"))
    return {name.lower() for cell in first_cells for name in re.findall(r"`([A-Z0-9_]+)`", cell)}


def test_required_table_alone_gives_a_ready_deployment():
    documented = {name: GOOD_DEPLOYED[name] for name in _required_variables()}
    assert Settings(_env_file=None, **documented).deployment_errors() == []


def test_every_required_variable_is_really_required():
    documented = {name: GOOD_DEPLOYED[name] for name in _required_variables()}
    for name in documented.keys() - {"environment"}:  # brak ENVIRONMENT oznacza production
        rest = {key: value for key, value in documented.items() if key != name}
        assert Settings(_env_file=None, **rest).deployment_errors(), f"{name} nie jest wymagane"


def test_every_logged_error_name_is_documented():
    source = Path(config.__file__).read_text(encoding="utf-8")
    names = set(re.findall(r'errors\.append\("(\w+)"\)', source)) | {"environment"}
    text = DOC.read_text(encoding="utf-8")
    missing = sorted(name for name in names if f"`{name}`" not in text)
    assert missing == [], f"Dopisz do {DOC.name}: {', '.join(missing)}"

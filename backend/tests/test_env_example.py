"""`.env.example` opisuje każde pole `Settings` i nie zawiera martwych kluczy (E-007/F-009 etap 1b)."""

from __future__ import annotations

import re
from pathlib import Path

from pydantic import AliasChoices

from app.core.config import Settings

ENV_EXAMPLE = Path(__file__).resolve().parents[2] / ".env.example"

# Klucze spoza `Settings`, które szablon zawiera celowo; każdy z powodem.
NOT_SETTINGS = {
    "POSTGRES_USER": "lokalny kontener PostgreSQL (infra/docker-compose.yml)",
    "POSTGRES_PASSWORD": "lokalny kontener PostgreSQL (infra/docker-compose.yml)",
    "POSTGRES_DB": "lokalny kontener PostgreSQL (infra/docker-compose.yml)",
    "TEST_DATABASE_URL": "baza testów pytest -m pg (backend/tests/conftest.py)",
    "PROD_DATABASE_URL": "odczyt app_logs z produkcji, poza API",
    "RAILWAY_API_TOKEN": "Railway CLI (docs/setup/railway-cli.md)",
    "RAILWAY_TOKEN": "Railway CLI (docs/setup/railway-cli.md)",
    "RAILWAY_PROJECT_ID": "Railway CLI (docs/setup/railway-cli.md)",
    "RAILWAY_SERVICE_ID": "Railway CLI (docs/setup/railway-cli.md)",
    "RAILWAY_ENVIRONMENT": "Railway CLI (docs/setup/railway-cli.md)",
}


def _example_keys() -> set[str]:
    """Klucze aktywne i zakomentowane (`# KLUCZ=`)."""
    text = ENV_EXAMPLE.read_text(encoding="utf-8")
    return set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]*)=", text, re.M))


def _setting_names() -> dict[str, set[str]]:
    """Pole → nazwy zmiennych, które je ustawiają (z aliasami, np. API_PORT/PORT)."""
    names = {}
    for field, info in Settings.model_fields.items():
        alias = info.validation_alias
        if isinstance(alias, AliasChoices):
            names[field] = {str(choice).upper() for choice in alias.choices}
        elif isinstance(alias, str):
            names[field] = {alias.upper()}
        else:
            names[field] = {field.upper()}
    return names


def test_every_setting_is_in_env_example():
    keys = _example_keys()
    missing = sorted(field.upper() for field, names in _setting_names().items() if not names & keys)
    assert missing == [], f"Dopisz do .env.example: {', '.join(missing)}"


def test_env_example_has_no_unknown_keys():
    known = set().union(*_setting_names().values()) | NOT_SETTINGS.keys()
    unknown = sorted(_example_keys() - known)
    assert unknown == [], (
        f"Klucze spoza Settings w .env.example: {', '.join(unknown)}; "
        "usuń je albo dopisz do NOT_SETTINGS z powodem"
    )

"""POST /cards zawsze zapisuje kartę (E-007/F-009, decyzja D-013).

Tryb `persist_words = false` (podgląd AI bez zapisu) został usunięty;
zmienna `PERSIST_WORDS` w środowisku nie ma już wpływu na zachowanie.
"""

from uuid import UUID

import pytest
from sqlalchemy import select

from app.api.v1 import learning
from app.core.config import Settings
from app.models import LearningCard, SrsState
from tests.pg_factories import auth_headers, create_profile, create_user


def test_legacy_persist_words_variable_is_ignored(monkeypatch):
    monkeypatch.setenv("PERSIST_WORDS", "false")
    settings = Settings()
    assert "persist_words" not in Settings.model_fields
    assert not hasattr(settings, "persist_words")


@pytest.mark.pg
async def test_create_card_is_always_persisted(pg, pg_client, monkeypatch):
    spawned: list[UUID] = []
    monkeypatch.setattr(
        learning, "spawn_enrich", lambda card_id, **_: spawned.append(card_id)
    )
    async with pg() as session:
        user = await create_user(session)
        profile = await create_profile(session, user, "pl", "es")
        headers = await auth_headers(session, user)
        profile_id = profile.id

    response = await pg_client.post(
        "/api/v1/cards",
        headers=headers,
        json={"lemma": "el prado", "pos": "noun", "gloss": "łąka", "profile_id": str(profile_id)},
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["persisted"] is True
    assert body["enrichment_status"] == "pending"
    card_id = UUID(body["id"])
    assert spawned == [card_id]

    async with pg() as session:
        card = await session.get(LearningCard, card_id)
        assert card is not None
        assert card.profile_id == profile_id
        assert card.lemma_l2 == "el prado"
        srs = (
            await session.execute(select(SrsState).where(SrsState.card_id == card_id))
        ).scalar_one()
        assert srs.scope == "main"
        assert srs.status == "new"

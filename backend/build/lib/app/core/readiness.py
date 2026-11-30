"""Readiness for /health/ready (E-001/F-008/T-002).

Checks only cheap local state: settings, schema applied by this process, the inflection source
index when the E-006 check is enabled (metadata only) and a DB ping.
Never calls AI, mail or Google. Failure reasons are logged by category, never values.
"""

import asyncio
import logging
from datetime import UTC, datetime
from sqlalchemy import text

from app.core.config import get_settings
from app.db import session as db_session

logger = logging.getLogger(__name__)

DB_TIMEOUT_SECONDS = 1.0
TOTAL_TIMEOUT_SECONDS = 2.0

_schema_ready = False
_last_failure: str | None = None


def mark_schema_ready() -> None:
    global _schema_ready
    _schema_ready = True


async def _ping_db() -> None:
    # Read the engine at call time: tests rebind app.db.session.engine.
    async with db_session.engine.connect() as conn:
        await conn.execute(text("SELECT 1"))


async def _heartbeat_stale() -> bool:
    """Deployed only: the maintenance loop (alerts, wake of parked work) must be alive."""
    from app.services.maintenance import HEARTBEAT_MAX_AGE, last_heartbeat

    beat = await last_heartbeat()
    return beat is None or datetime.now(UTC) - beat > HEARTBEAT_MAX_AGE


def _inflection_index_problem() -> str | None:
    """E-006/F-004/T-003: an enabled inflection check needs a matching source index."""
    settings = get_settings()
    langs = frozenset(
        c.strip().lower() for c in (settings.inflection_check_langs or "").split(",") if c.strip()
    )
    if not langs:
        return None
    from pathlib import Path

    from app.services.inflection_index import readiness_problem

    raw = (settings.inflection_source_index or "").strip()
    return readiness_problem(langs, Path(raw) if raw else None)


async def _failure() -> str | None:
    settings = get_settings()
    errors = settings.deployment_errors()
    if errors:
        return "config: " + ", ".join(errors)
    if not _schema_ready:
        return "schema not applied"
    try:
        inflection_problem = await asyncio.to_thread(_inflection_index_problem)
    except Exception as exc:  # noqa: BLE001 - an unexpected check error is not readiness
        inflection_problem = f"inflection index check failed ({type(exc).__name__})"
    if inflection_problem:
        return inflection_problem
    try:
        await asyncio.wait_for(_ping_db(), DB_TIMEOUT_SECONDS)
        if settings.is_deployed and await asyncio.wait_for(_heartbeat_stale(), DB_TIMEOUT_SECONDS):
            return "maintenance heartbeat stale"
    except TimeoutError:
        return "database timeout"
    except Exception as exc:  # noqa: BLE001 - any driver error means not ready
        return f"database unavailable ({type(exc).__name__})"
    return None


async def check_ready() -> bool:
    global _last_failure
    try:
        failure = await asyncio.wait_for(_failure(), TOTAL_TIMEOUT_SECONDS)
    except TimeoutError:
        failure = "readiness timeout"
    # Log transitions only, so an external monitor polling every minute does not spam logs.
    if failure != _last_failure:
        if failure:
            logger.warning("not ready: %s", failure)
        elif _last_failure:
            logger.info("ready again")
        _last_failure = failure
    return failure is None

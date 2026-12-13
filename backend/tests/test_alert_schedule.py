from datetime import UTC, datetime, timedelta

import pytest

from app.services import maintenance

_reminder_due = maintenance._reminder_due


@pytest.mark.parametrize("kind", ["ai_unresolved", "reports_overdue"])
@pytest.mark.parametrize(
    "slot",
    [
        datetime(2026, 11, 24, 14, tzinfo=UTC),
        datetime(2026, 11, 27, 14, tzinfo=UTC),
        datetime(2026, 6, 2, 13, tzinfo=UTC),
        datetime(2026, 6, 5, 13, tzinfo=UTC),
    ],
)
def test_scheduled_reminder_respects_local_time_and_sends_once(kind, slot):
    last_sent = slot - timedelta(days=1)
    assert not _reminder_due(kind, last_sent, slot - timedelta(seconds=1))
    assert _reminder_due(kind, last_sent, slot)
    assert _reminder_due(kind, last_sent, slot + timedelta(hours=1))
    assert not _reminder_due(kind, slot, slot + timedelta(hours=1))
    assert not _reminder_due(kind, slot, slot + timedelta(days=1))
    assert not _reminder_due(kind, slot + timedelta(minutes=5), slot + timedelta(hours=1))


def test_other_alerts_keep_six_hour_reminders():
    start = datetime(2026, 11, 24, 12, tzinfo=UTC)
    assert not _reminder_due("mail_stuck", start, start + timedelta(hours=5, minutes=59))
    assert _reminder_due("mail_stuck", start, start + timedelta(hours=6))


@pytest.mark.parametrize("kind", ["ai_unresolved", "reports_overdue"])
async def test_alert_lifecycle_and_retry_without_database(monkeypatch, kind):
    class Session:
        row = None

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def execute(self, query):
            return self

        def scalar_one_or_none(self):
            return self.row

        def add(self, row):
            self.row = row

        async def commit(self):
            pass

        async def rollback(self):
            pass

    session = Session()
    deliveries = []
    accepted = True

    async def deliver(kind, level, message, now):
        deliveries.append((level, now))
        return accepted

    monkeypatch.setattr(maintenance.db_session, "async_session_factory", lambda: session)
    monkeypatch.setattr(maintenance, "_deliver", deliver)
    start = datetime(2026, 11, 23, 12, tzinfo=UTC)
    tuesday = datetime(2026, 11, 24, 14, tzinfo=UTC)
    friday = datetime(2026, 11, 27, 14, tzinfo=UTC)
    assert await maintenance.raise_alert(kind, 1, "open", start)
    assert not await maintenance.raise_alert(kind, 1, "open", tuesday - timedelta(minutes=1))
    accepted = False
    assert not await maintenance.raise_alert(kind, 1, "open", tuesday)
    accepted = True
    assert await maintenance.raise_alert(kind, 1, "open", tuesday + timedelta(minutes=15))
    assert not await maintenance.raise_alert(kind, 1, "open", tuesday + timedelta(hours=6))
    assert await maintenance.raise_alert(kind, 1, "open", friday)
    assert await maintenance.raise_alert(kind, 0, "ok", friday + timedelta(minutes=15))
    assert not await maintenance.raise_alert(kind, 0, "ok", friday + timedelta(minutes=30))
    assert [level for level, _ in deliveries] == [1, 1, 1, 1, 0]

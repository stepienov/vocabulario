---
paths:
  - "backend/**"
---

# Backend (FastAPI, async SQLAlchemy, PostgreSQL)

- Sesje bazy są asynchroniczne (`AsyncSession` z `app/db/session.py`). Operację, której błąd nie może wywrócić całej transakcji (pozycja importu, wpis w cache treści, payload metryki), zamykaj w `async with db.begin_nested():` (SAVEPOINT) i obsługuj `IntegrityError` lokalnie.
- Schemat bazy: Alembic nie jest używany. `app/db/migrations.py` robi `create_all`, a potem idempotentne `ALTER ... IF NOT EXISTS`; nowa kolumna w istniejącej tabeli wymaga instrukcji tam, nie tylko w modelu.
- Każde płatne wywołanie LLM przechodzi przez budżet z `services/ai_budget.py` (rezerwacja przed wywołaniem, rozliczenie po nim; limit jest twardy) i jest zapisywane w `llm_usage`. Nie dodawaj wywołań poza tym mechanizmem ani wywołań w pętli.
- Testy: zmiana kodu korzystającego z bazy wymaga testu `pg` i uruchomienia z `REQUIRE_PG_TESTS=1` ([kontrakt testów PostgreSQL](../../docs/epics/E-002-szybka-nauka/features/F-001-fundamenty/tasks/T-001-testy-postgresql.md)). Fixture robi `TRUNCATE` i odrzuca bazy spoza `localhost`.
- Nowe ustawienie w `Settings` wymaga wpisu w `.env.example` i w [konfiguracji wdrożenia](../../docs/setup/konfiguracja-wdrozenia.md); pilnują tego testy.
- Railway wdraża tylko `backend/`; produkcja buduje się z `main`. Konfiguracja IaC jest w `.railway/railway.ts` i nie jest stosowana automatycznie ([Railway CLI](../../docs/setup/railway-cli.md)). Nie przywracaj usuniętego `backend/railway.toml`.

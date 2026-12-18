# Vocabulario: instrukcje dla agentów

Wspólne źródło prawdy dla każdego asystenta AI (Claude Code, Copilot, Cursor i inne). Zasady wspólne są tylko tutaj; pliki konkretnych narzędzi do niego odsyłają. Fakty o jednym komputerze (porty, ścieżki, emulator) należą do ignorowanego `CLAUDE.local.md`, nie tutaj.

## Projekt

Aplikacja Android (Kotlin, Compose) do nauki słówek z SRS i kartami wzbogacanymi przez LLM, z backendem FastAPI na PostgreSQL wdrażanym na Railway. Rejestr tematów: [docs/epics/README.md](docs/epics/README.md); mapa dokumentacji: [docs/README.md](docs/README.md); zasady pracy i publikowania: [CONTRIBUTING.md](CONTRIBUTING.md).

## Język

Wszystko, co czyta człowiek, piszemy po polsku: dokumenty, nowe i zmieniane komentarze oraz docstringi, temat commita po `typ(zakres):`, opisy PR i komentarze review (D-019). W oryginale zostają identyfikatory, ścieżki, statusy, ID, typy commitów i nazwy produktów. Pojęcia bierzemy ze [słownika terminów](docs/reference/slownik-terminow.md); wersje językowe tekstów prawnych (`docs/reference/dokumenty-prawne/*.{en,es,pl}.md`) nie są ruszane.

## Komendy

Jedynym źródłem komend kontrolnych jest [CONTRIBUTING.md](CONTRIBUTING.md#sprawdzenia-przed-zmianą-i-przed-publikacją), zgodny z [CI](.github/workflows/ci.yml). Nie wymyślaj równoległych kontroli.

Backend, skrypty i dokumentacja (z katalogu głównego):

```powershell
uv sync --frozen --project backend --extra dev
$env:PYTHONIOENCODING = "utf-8"
uv run --frozen --project backend --extra dev python scripts\ci_check.py
```

- `ci_check.py` uruchamia `ruff`, `check_ui_strings.py`, `lsp_sync.py`, `check_docs.py`, testy `scripts/tests` i testy backendu.
- Testy `pg` wymagają lokalnej bazy `*_test` w `TEST_DATABASE_URL`. Pominięty test nie jest zaliczony: przy zmianach kodu korzystającego z bazy ustaw `REQUIRE_PG_TESTS=1`, tak jak CI.
- Pojedynczy test: `cd backend`, potem `uv run --frozen --extra dev python -m pytest tests/test_sync.py -k nazwa -q`.

Android (JDK 17, z `android/`): `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest`. Zmiana samej dokumentacji nie wymaga budowania APK: wystarczy `check_docs.py` i `git diff --check`.

## Mapa repozytorium

- `backend/app/`: `main.py` (routery `api/v1/*`, `/health`, workery w tle), logika w `services/` (wzbogacanie karty: `enrichment.py` + `card_jobs.py`; import: `import_jobs.py`; synchronizacja: `sync_pull.py`; budżet LLM: `ai_budget.py`), schemat bazy w `db/migrations.py`.
- `backend/app/lsp/`: LSP to tu Language Spec Package, czyli manifesty języków nauki (czasy, odmiany, prompty), a nie serwer języka. Klucze czasów muszą zgadzać się z `LanguagePacks.kt`; pilnuje tego `scripts/lsp_sync.py`.
- `android/app/src/main/java/com/vocabulario/app/`: offline-first; Room w `data/local/`, synchronizacja w `data/sync/`, API w `data/api/`, Hilt w `di/`, ekrany Compose w `ui/`.
- `scripts/`: kontrole CI i narzędzia ([katalog skryptów](scripts/README.md)); `e2e/`: Maestro; `docs/`: epiki, instrukcje, referencje, archiwum.

## Inwarianty produktu

- `learnable` ≠ `ready`. Ćwiczenia, fiszki i wpisywanie wymagają `learnable` oraz istniejących przykładów. Nie przesuwaj `ready` / `content_is_complete` / `lexical_entries` przed pełne wzbogacanie karty ([schemat wzbogacania](docs/reference/wzbogacanie-karty-schemat.md)).
- Import: najwyżej 25 pozycji na job i 25 kart z importu na profil na dobę UTC; bez `import_verify`.
- Wyszukiwanie głosowe, mikrofon i STT są celowo usunięte; nie przywracaj ich.
- Każdy nowy klucz `strings.xml` istnieje we wszystkich 17 lokalizacjach; CI odrzuca skopiowany angielski tekst poza `ALLOW_EN_COPY` w `scripts/check_ui_strings.py`.
- Bez dodatkowych wywołań LLM, zapytań N+1 i pętli odpytywania usuniętych w [E-002](docs/epics/E-002-szybka-nauka/README.md); wspólna treść kart według [E-005](docs/epics/E-005-wspolna-tresc-kart/README.md).
- Railway wdraża tylko `backend/`; zmiany Androida tam nie trafiają. Testerzy dostają wyłącznie podpisaną alfę z `build-alpha.ps1`.

## Specyfikacje i śledzenie pracy

- Epic → feature → task ze stałymi ścieżkami i ID (np. `E-001/F-004/T-001`) według [zasady.md](docs/epics/zasady.md). Ukończenie zmienia status i dowody, nie ścieżkę; status w nagłówku i w indeksie rodzica zmieniamy razem.
- Tylko właściciel ustawia `ready`; implementacja wymaga osobnego zlecenia.
- Jedno źródło prawdy dla każdego rodzaju pracy (D-018): specyfikacje i ich status w `docs/epics/`, błędy w GitHub Issues, praca w toku w PR-ach.
- Tytuł PR to conventional commit `typ(zakres): opis`. PR jednego taska kończy tytuł pełnym ID taska, np. `feat(lsp): mapuj formy polskich rzeczowników (E-006/F-005/T-002)`; PR feature'a lub epica używa ID jako zakresu, np. `docs(E-007/F-001): …`; poprawka błędu z Issues łączy je przez `Fixes #N`.
- Droga błędu: [zasady.md](docs/epics/zasady.md#błędy). Etykiety issues: `bug` (zgłoszony błąd), `accepted` (przyjęty przez właściciela do poprawy), `steward` (raport stewarda repozytorium).
- Błędy istotne dla bezpieczeństwa zgłaszamy prywatnie przez GitHub security advisories według [SECURITY.md](SECURITY.md), nigdy jako publiczne issues.

## Sposób pracy

1. Najpierw plan (pliki, testy, ryzyka); implementacja po akceptacji właściciela. Za duży krok dzielimy na mniejsze PR-y.
2. Gałąź z typem i ID w nazwie (np. `docs/e-007-f-001-stage-a`), z aktualnego `main`; tylko zakres jednego kroku, bez refaktoryzacji „przy okazji”.
3. Dokumentację aktualizujemy w tym samym PR: wiersz etapu w README feature'a, status w nagłówku i w indeksie rodzica, dowody w `sources/`.
4. Przed PR uruchom kontrole z [CONTRIBUTING.md](CONTRIBUTING.md); wynik i ryzyka wpisz do opisu PR.
   Commit, push i PR dla pracy zatwierdzonej w planie (gałąź z ID, dokument `ready` albo `in_progress`) robisz bez pytania; poza tym pytasz (D-021).
5. Uwagi z review: oceń, popraw, odpowiedz w wątku z numerem commita.
6. Gdy w katalogu repo pracuje inna sesja na innej gałęzi, nie przełączaj jej: pracuj w osobnym worktree z `origin/main`.
7. Materiały lokalne, surowe logi i eksperymenty trzymaj w ignorowanym `.local/`.

## Czego nie robić

- Nie scalaj PR-ów; scala tylko właściciel.
- Nie zmieniaj niczego na produkcji (Railway, produkcyjna baza, Play Console) i nie uruchamiaj skryptów zapisujących do produkcji. Nie używaj `PROD_DATABASE_URL`.
- Nie czytaj `.env` (poza nazwami kluczy) i nie commituj sekretów; nie używaj `git add -f`.
- Nie przepisuj historii i nie rób force-push bez uzgodnienia.
- Nie zaczynaj następnego kroku planu bez polecenia.

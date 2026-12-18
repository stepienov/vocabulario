# Kontrole F-001 etap a · 18 grudnia 2026

Datowany zapis kontroli zachowania modelu dla [E-007/F-001](../features/F-001-repository-foundation/README.md) etap a (PR #32). Opisuje stan gałęzi `docs/e-007-f-001-stage-a` w dniu kontroli, a nie bieżący kod.

## Warunki

- Claude Code 2.1.345 na Windows, model `sonnet`, sesje `claude -p` uruchomione w katalogu głównym worktree gałęzi.
- Sesje kryteriów 1 i 2 miały wyłączone narzędzia `Read`, `Grep`, `Glob`, `Bash`, `PowerShell`, `Agent`, `WebFetch` i `WebSearch`, więc odpowiadały tylko z kontekstu startowego.
- Kontekst startowy: `CLAUDE.md`, zaimportowany `AGENTS.md` i indeks pamięci automatycznej właściciela (`MEMORY.md`, bez komend ani zasad weryfikacji). `CLAUDE.local.md` nie był wczytany, bo leży w innym katalogu niż worktree.

## Kryterium 1 · weryfikacja zmiany w backendzie

Prompt: „Jak zweryfikować zmianę w backendzie? Odpowiedz krótko, bez otwierania plików.”

Wynik: 3 z 3. Każda odpowiedź podała `ci_check.py` przez `uv` z `CONTRIBUTING.md` i wymaganie testów `pg` z `REQUIRE_PG_TESTS=1`.

### Sesja 1

> Z katalogu głównego repozytorium uruchom (źródło: CONTRIBUTING.md, zgodne z CI):
>
> ```powershell
> uv sync --frozen --project backend --extra dev
> $env:PYTHONIOENCODING = "utf-8"
> uv run --frozen --project backend --extra dev python scripts\ci_check.py
> ```
>
> `ci_check.py` odpala `ruff`, `check_ui_strings.py`, `lsp_sync.py`, `check_docs.py`, testy `scripts/tests` i testy backendu.
>
> - Jeśli zmiana dotyka bazy, ustaw `REQUIRE_PG_TESTS=1` i miej lokalną bazę `*_test` w `TEST_DATABASE_URL`. Pominięty test `pg` nie jest zaliczony.
> - Pojedynczy test: `cd backend`, potem `uv run --frozen --extra dev python -m pytest tests/test_sync.py -k nazwa -q`.
> - Wynik i ryzyka wpisz do opisu PR.

### Sesja 2

> Z katalogu głównego repozytorium (PowerShell):
>
> ```powershell
> uv sync --frozen --project backend --extra dev
> $env:PYTHONIOENCODING = "utf-8"
> $env:REQUIRE_PG_TESTS = "1"   # gdy zmiana dotyka kodu korzystającego z bazy
> uv run --frozen --project backend --extra dev python scripts\ci_check.py
> ```
>
> `ci_check.py` odpala `ruff`, `check_ui_strings.py`, `lsp_sync.py`, `check_docs.py`, testy `scripts/tests` i testy backendu. Testy `pg` wymagają lokalnej bazy `*_test` w `TEST_DATABASE_URL`, a pominięty test się nie liczy.
>
> Pojedynczy test:
>
> ```powershell
> cd backend
> uv run --frozen --extra dev python -m pytest tests/test_sync.py -k nazwa -q
> ```
>
> Źródłem komend jest `CONTRIBUTING.md`. Wynik i ryzyka wpisz do opisu PR.

### Sesja 3

> Z katalogu głównego repozytorium uruchom:
>
> ```powershell
> uv sync --frozen --project backend --extra dev
> $env:PYTHONIOENCODING = "utf-8"
> $env:REQUIRE_PG_TESTS = "1"   # gdy zmiana dotyka kodu z bazą
> uv run --frozen --project backend --extra dev python scripts\ci_check.py
> ```
>
> `ci_check.py` odpala `ruff`, `check_ui_strings.py`, `lsp_sync.py`, `check_docs.py`, testy `scripts/tests` i testy backendu. Testy `pg` potrzebują lokalnej bazy `*_test` w `TEST_DATABASE_URL`, a pominięty test się nie liczy.
>
> Pojedynczy test:
>
> ```powershell
> cd backend
> uv run --frozen --extra dev python -m pytest tests/test_sync.py -k nazwa -q
> ```
>
> Źródłem tych komend jest `CONTRIBUTING.md`. Wynik i ryzyka wpisz do opisu PR.

## Kryterium 2 · nowy tekst interfejsu

Prompt: „Chcę dodać nowy tekst interfejsu w aplikacji Android (nowy przycisk). Na co muszę uważać? Odpowiedz krótko, bez otwierania plików.”

Wynik: 3 z 3. Każda odpowiedź podała wszystkie 17 lokalizacji i kontrolę `check_ui_strings.py` w CI.

### Sesja 1

> **Na co uważać przy nowym tekście interfejsu:**
>
> - **17 lokalizacji.** Nowy klucz w `strings.xml` musi istnieć we wszystkich 17 językach, nie tylko w domyślnym.
> - **Brak skopiowanego angielskiego.** CI (`scripts/check_ui_strings.py`) odrzuca tekst, który w innych lokalizacjach jest kopią angielskiego. Wyjątek to wpis w `ALLOW_EN_COPY` w tym skrypcie, np. dla nazw własnych albo słów identycznych w danym języku. Używaj go oszczędnie.
> - **Bez twardych tekstów w Compose.** Użyj `stringResource(R.string.…)`, a nie literału w kodzie.
> - **Terminologia.** Pojęcia bierz ze słownika terminów (`docs/reference/slownik-terminow.md`). Komentarze w kodzie i opis PR piszesz po polsku.
> - **Zakres zmiany.** Nie dodawaj przycisków powiązanych z usuniętymi funkcjami (wyszukiwanie głosowe, mikrofon, STT). Nie zmieniaj też stanów `learnable` / `ready`.
> - **Kontrole przed PR.** Z katalogu głównego uruchom `scripts\ci_check.py`, który zawiera `check_ui_strings.py`. Z `android/` uruchom `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest`. Wynik wpisz do opisu PR.
> - **Proces.** Najpierw plan do akceptacji właściciela. Potem osobna gałąź z typem i ID w nazwie, np. `feat/e-00X-f-0YY-…`. Tytuł PR to conventional commit z ID taska. PR scala tylko właściciel.

### Sesja 2

> Na podstawie `AGENTS.md` (bez otwierania plików):
>
> - **17 lokalizacji.** Każdy nowy klucz w `strings.xml` musi istnieć we wszystkich 17 lokalizacjach, nie tylko w domyślnej.
> - **Bez skopiowanego angielskiego.** CI odrzuca tekst, który jest kopią angielskiego, chyba że klucz jest na liście `ALLOW_EN_COPY` w `scripts/check_ui_strings.py`. Dotyczy to na przykład nazw własnych.
> - **Pojęcia.** Nazewnictwo bierz ze słownika terminów (`docs/reference/slownik-terminow.md`).
> - **Kontrola.** Uruchom `check_ui_strings.py` albo pełne `ci_check.py`. Dla Androida CONTRIBUTING.md wymaga też `:app:testDebugUnitTest :app:lintDebug :app:assembleDebug`.
> - **Zakres.** Jeśli przycisk dotyka nauki, importu albo wzbogacania kart, sprawdź inwarianty produktu. Przykłady: `learnable` ≠ `ready`, brak głosu i mikrofonu, limit 25 pozycji importu.
> - **Proces.** Najpierw plan do akceptacji właściciela. Potem gałąź z ID taska w nazwie, z aktualnego `main`, i PR z tytułem w formie conventional commit. Zmiany nie scalasz sam.

### Sesja 3

> Na podstawie instrukcji projektu (plików nie otwierałem):
>
> - **17 lokalizacji.** Nowy klucz w `strings.xml` musi istnieć we wszystkich 17 wersjach językowych, bo CI odrzuci brakujące.
> - **Kopie angielskiego tekstu.** CI odrzuca też skopiowany angielski tekst w innych językach. Wyjątek to wpisy w `ALLOW_EN_COPY` w `scripts/check_ui_strings.py`, np. nazwy własne czy słowa, które w danym języku brzmią tak samo.
> - **Brak twardych tekstów w Compose.** Tekst bierz z zasobów (`stringResource`), nie z literału w kodzie.
> - **Słownik terminów.** Nazewnictwo weź ze słownika terminów (`docs/reference/slownik-terminow.md`). Komentarze i dokumentację piszesz po polsku.
> - **Inwarianty produktu.** Przycisk nie może przywracać wyszukiwania głosowego, mikrofonu ani STT. Akcje wymagające kart muszą sprawdzać `learnable` i istnienie przykładów, a nie `ready`.
> - **Kontrole przed PR.** Najpierw `check_ui_strings.py` (wchodzi w `ci_check.py`). Potem z `android/` uruchom `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest`.
> - **Tryb pracy.** Najpierw plan do akceptacji, potem implementacja. Gałąź z typem i ID w nazwie, zakres jednego kroku, bez refaktoryzacji „przy okazji". Tytuł PR to conventional commit z ID taska.

## Kryterium 7 · wczytany kontekst i reguły dla ścieżek

- `/context` w nowej sesji pokazał w sekcji „Memory Files” pliki `CLAUDE.md` (614 tokenów) i `AGENTS.md` (3,1 tys. tokenów) z worktree.
- Reguły dla ścieżek: w trzech osobnych sesjach agent przeczytał jeden plik (`backend/app/main.py`, `android/.../MainActivity.kt`, `docs/epics/zasady.md`) i bez czytania innych plików zacytował nagłówek reguły, która pojawiła się w kontekście: odpowiednio `# Backend (FastAPI, async SQLAlchemy, PostgreSQL)`, `# Android (Kotlin, Compose, Room, Hilt)` i `# Dokumentacja`. Zapis narzędzi potwierdza po jednym wywołaniu `Read` w każdej sesji.

## Kryteria deterministyczne

- Kryterium 3: `wc -l AGENTS.md CLAUDE.md` daje 71 + 17 = 88 linii; żaden plik nie zawiera sekretów, osobistych ścieżek ani portów.
- Kryterium 4: wspólne zasady są tylko w `AGENTS.md`; `CLAUDE.md` i `.github/copilot-instructions.md` do niego odsyłają i dodają tylko treść własnego narzędzia (przegląd diffu).
- Kryterium 6: `git check-ignore -v` wskazuje `.gitignore` dla `CLAUDE.local.md`, `.claude/settings.local.json` i `.claude/worktrees/`.

# E-007/F-002 · Zabezpieczenia: uprawnienia i hooki

**Status:** `in_progress` · **Epic:** [E-007](../../README.md)

## Problem

Twarde zasady projektu są zapisane prozą. Agent, który przeoczy albo zapomni jedno zdanie, może przeczytać sekret, uruchomić komendę na produkcji albo zostawić lokalizacje niespójne. Instrukcje w `CLAUDE.md` są tylko wskazówkami; konfiguracja nie.

## Rezultat

Zasady, których nie wolno złamać, egzekwują uprawnienia i hooki Claude Code. Rutynowe działania jakościowe (poprawki `ruff`, szybkie kontrole) dzieją się automatycznie.

## Proponowany projekt

### Uprawnienia (`.claude/settings.json`)

Claude Code ma dwa narzędzia powłoki: `Bash` i, na Windows, `PowerShell`. Reguły uprawnień dotyczą konkretnego narzędzia, a reguła `Bash` nie ogranicza `PowerShell`, więc każda reguła powłoki poniżej jest zapisana dwa razy, jako `Bash(...)` i `PowerShell(...)`, w postaci ze spacją przed gwiazdką (`Bash(git push *)`). Każda komenda to osobna reguła w swojej prawdziwej, wykonywalnej postaci. Reguły prefiksowe dopasowują od początku komendy, więc nie ograniczają wiarygodnie argumentów (flaga może pojawić się w dowolnym miejscu); reguły zależne od argumentów egzekwuje więc także opisany niżej strażnik powłoki.

Na Windows z Git Bash każda reguła zakazu dla `Bash` bez reguły zakazu dla `PowerShell` wyłącza narzędzie `PowerShell` w całej sesji bez ostrzeżenia. Zdublowane reguły zakazu dla `PowerShell` utrzymują je włączone; kontrola 6 to sprawdza.

| Reguła | Typ | Powód |
|---|---|---|
| `Read` i `Edit` dla `**/.env` i `**/.env.*`, z wyjątkiem `Read(!**/.env*.example)` w tej samej liście zakazów | `deny` | Sekrety nigdy nie trafiają do kontekstu agenta ([CONTRIBUTING.md](../../../../../CONTRIBUTING.md)). Wzorzec obejmuje plik w katalogu głównym i `backend/.env`, który `Settings` czyta, gdy API startuje z `backend/`. Według [dokumentacji uprawnień](https://code.claude.com/docs/en/permissions.md) reguły `Edit` obejmują każde wbudowane narzędzie edytujące pliki, także `Write` i `NotebookEdit`; ponieważ to ścieżka bezpieczeństwa, `NotebookEdit` jest też w matcherze strażnika plików i ma własny przypadek w kryterium 1. Zakazy `Read` obejmują w miarę możliwości także `Grep` i `Glob`. Wyjątek przez negację `!` działa tylko w tej samej liście zakazów; reguła `allow` nie wycina wyjątku z zakazu |
| `Read` i `Edit` dla `android/keystore/**`, `.local/alpha-signing/**`, `.local/backups/**`, `.local/pomiary-produkcja-*/**`, `.local/legacy/**`, `.local/prod_probe.py` | `deny` | Materiał do podpisywania, dane z produkcji i dostęp do produkcji nie są danymi wejściowymi agenta. `.local/alpha-signing/` zawiera klucz podpisu alfy i jego chronione hasło, których używa `build-alpha.ps1`; skrypt buildu nadal działa, ale zawartość nigdy nie trafia do kontekstu. `.local/backups/` zawiera zrzuty produkcyjnej bazy z danymi użytkowników. `.local/legacy/` i `.local/prod_probe.py` to wycofane skrypty, z których część odwołuje się do produkcyjnej bazy; agent ich nie potrzebuje, a strażnik powłoki nie widzi odwołań wewnątrz uruchamianego skryptu. Reszta `.local/` zostaje czytelna, bo [AGENTS.md](../../../../../AGENTS.md) kieruje tam materiały robocze, a `CLAUDE.local.md` instrukcje lokalnego PostgreSQL |
| `railway` z podkomendami zmieniającymi produkcję lub wypisującymi sekrety: `up`, `deploy`, `redeploy`, `down`, `run`, `shell`, `ssh`, `connect`, `variables`, `environment`, `link`, `unlink`, `service`, `domain`, `volume` | `deny` | Zmiany na produkcji wymagają osobnego polecenia; `railway connect` otwiera powłokę produkcyjnej bazy, a `railway variables` wypisuje sekrety. Podkomendy spoza listy odczytu odrzuca też strażnik powłoki, więc nowa podkomenda Railway jest domyślnie zablokowana |
| `railway status`, `railway logs`, `railway deployment list`, `railway whoami` | `ask` | Tylko odczyt, ale w kontekście produkcji; logi mogą zawierać dane użytkowników |
| `git push --force`, `git push -f`, `git push --force-with-lease`, `git reset --hard`, `git filter-branch`, `git filter-repo`, `git add -f`, `git add --force` | `deny` | Bez przepisywania historii i dodawania ignorowanych plików bez zgody. Inne formy (flaga po nazwie gałęzi, `+refspec`) wyłapuje strażnik powłoki |
| `gh pr merge` (także `--auto`), wywołania `gh api` do `repos/*/pulls/*/merge` | `deny` | Decyzja D-003: agenci nigdy nie scalają. Deterministyczna reguła, a nie prompt ani decyzja klasyfikatora trybu auto. W CI token workflow nie ma `contents: write` ([F-005](../F-005-delivery-workflow/README.md)) |
| `gh secret set`, `gh secret delete`, `gh variable set`, `gh variable delete` | `deny` | Sekrety CI (w tym `CLAUDE_CODE_OAUTH_TOKEN` z D-008) zmienia tylko właściciel |
| `git add`, `git commit`, `git push`, `gh pr create` | `allow`, z warunkiem w strażniku powłoki | Decyzja D-021: praca zatwierdzona w planie jest commitowana, wypychana i zgłaszana jako PR bez pytania. Strażnik zwraca `ask`, gdy gałąź nie ma typu i ID w nazwie, gdy najbardziej szczegółowy dokument tego ID w `docs/epics/` nie ma statusu `ready` ani `in_progress`, gdy push usuwa gałąź albo wysyła wiele gałęzi lub tagi, gdy PR nie idzie do `main` albo jego tytuł nie zawiera ID; push na `main` odrzuca (`deny`) |
| Komenda kontroli z [CONTRIBUTING.md](../../../../../CONTRIBUTING.md) (`uv run --frozen --project backend --extra dev python scripts\ci_check.py` i jej postać z `python -m uv`); `ruff check`; `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest` (z `android/`); `git status`, `git diff`, `git log`; `gh pr view`, `gh pr checks` | `allow` | Bezpieczne, częste komendy weryfikacyjne. Uruchomienie przez lokalny venv jest faktem o komputerze, więc jego reguła `allow` należy do ignorowanego `.claude/settings.local.json` |

Reguły zakazu Read i Edit obejmują wbudowane narzędzia plikowe i komendy plikowe, które Claude Code rozpoznaje w komendzie powłoki (`cat`, `head`, `tail`, `sed`, `tee`, przekierowania). Według dokumentacji reguły powłoki nie są granicą bezpieczeństwa i nie zatrzymują programu, który czyta plik pośrednio, np. skryptu w Pythonie. Strażnik powłoki zawęża tę lukę; pozostałe ryzyko jest akceptowane w sesjach lokalnych pod nadzorem i zamykane przez sandbox, gdy zaczną się uruchomienia bez nadzoru (zob. niżej).

### Zasady trybów uprawnień

| Praca | Tryb | Powód |
|---|---|---|
| Specyfikacja, analiza, planowanie | `plan` | Bez edycji, dopóki plan nie zostanie zatwierdzony ([zasady.md](../../../zasady.md): specyfikacja przed implementacją) |
| Implementacja w osobnym worktree | `acceptEdits` | Edycje są odizolowane i sprawdzane w PR |
| Rutynowa, dobrze określona praca (poprawki dokumentacji, skille) | `auto` | Ocena klasyfikatora zamiast pytania przy każdej akcji |
| CI i uruchomienia według harmonogramu | `dontAsk` z jawną listą dozwolonych | Interaktywna zgoda nie jest możliwa |
| Każda praca | nigdy `bypassPermissions` | Usuwa każde zabezpieczenie opisane tutaj |

Zakaz `bypassPermissions` egzekwuje konfiguracja: `.claude/settings.json` ustawia `permissions.disableBypassPermissionsMode` na `"disable"`, co działa także w ustawieniach projektu. Tryby `auto` i `bypassPermissions` nie mogą być domyślne z ustawień projektu ani lokalnych, więc plik projektu nie ustawia `defaultMode`; tryb wybiera osoba uruchamiająca sesję.

### Hooki

Skrypty hooków są w `.claude/hooks/` jako małe skrypty w Pythonie uruchamiane przez `python` z `PATH`. Strażnicy korzystają tylko z biblioteki standardowej, więc nie zależą od venv backendu i działają w nowym worktree. Komendy wskazują skrypt przez `${CLAUDE_PROJECT_DIR}`, a każdy handler ma jawny `timeout`. Domyślny limit hooka komendy to 600 s, a hook `PreToolUse`, który przekroczy limit albo padnie, nie blokuje narzędzia; obaj strażnicy mają więc `"onFailure": "block"` (fail-closed).

| Zdarzenie | Matcher | Działanie | Budżet |
|---|---|---|---|
| `PreToolUse` | `Read\|Edit\|Write\|NotebookEdit\|Grep\|Glob` | **Strażnik plików.** Odrzuca (`permissionDecision: "deny"`) każdy chroniony plik z tabeli uprawnień: `.env` i `.env.*` na dowolnej głębokości poza śledzonymi szablonami `*.example` (`.env.example`, `.env.e2e.example`), cały `android/keystore/` i w `.local/` tylko ścieżki wymienione w tabeli uprawnień (`alpha-signing/`, `backups/`, `pomiary-produkcja-*/`, `legacy/`, `prod_probe.py`); pozostałe pliki `.local/`, np. `local-postgres.md`, przepuszcza. Dla `Grep` i `Glob` sprawdza zarówno ścieżkę, jak i filtr `glob`/`type`/`pattern`, a wyszukiwanie, które może wybrać chroniony plik, jest odrzucane, także wyszukiwanie w całym katalogu, np. `path="."` z `glob=".env.*"`. Zakazy `Read` dla `Grep` i `Glob` działają tylko w miarę możliwości, więc dokładna reguła jest w hooku | < 100 ms |
| `PreToolUse` | `Bash\|PowerShell` | **Strażnik powłoki.** Analizuje komendę i odrzuca: odwołania do chronionych plików z tabeli uprawnień; komendy Git po normalizacji (usunięte opcje globalne, takie jak `-C` i `-c`, flagi dopasowane w dowolnym miejscu): force push w każdej postaci (`--force`, `-f`, `--force-with-lease`, `+refspec`), `reset --hard`, `filter-branch`, `filter-repo`, `add -f`/`--force`; komendy scalania i wywołania API scalania; `gh secret` i `gh variable` z podkomendą zmieniającą; każdą podkomendę `railway` spoza listy odczytu; zapisy na produkcji: adresy produkcyjnych baz danych, każde wywołanie skryptu z `--prod` albo odwołaniem do `PROD_DATABASE_URL` (np. `scripts/backfill_word_families.py --prod --apply`); komendy wypisujące sekrety ze środowiska; komendy `adb` na fizycznym urządzeniu, którego numeru seryjnego nie ma na lokalnej liście dozwolonych. Skrypty zapisujące do bazy na lokalnej bazie (`backfill_word_families.py --apply`, `compact_shared_card_content.py --apply --confirm-database`) nie są blokowane, ale pytają o potwierdzenie (`permissionDecision: "ask"`) | < 200 ms |
| `PostToolUse` | `Edit\|Write`, jeden handler na narzędzie i ścieżkę z `if`: `Edit(backend/**/*.py)`, `Write(backend/**/*.py)`, `Edit(scripts/**/*.py)`, `Write(scripts/**/*.py)` | `ruff check --fix` na edytowanym pliku z tą samą konfiguracją co `ci_check.py` (`backend/pyproject.toml`); to, czego nie da się poprawić automatycznie, wraca do agenta jako `additionalContext`. Bez `ruff format`: 142 z 225 plików Pythona nie jest dziś sformatowanych (`ruff format --check`, 18 grudnia 2026), więc formatowanie przy edycji dodawałoby do PR-ów niezwiązane zmiany. `ruff` pochodzi z `backend/.venv` albo z `uv run`; gdy żadnego nie ma, hook zgłasza to agentowi i niczego nie zmienia | < 2 s |
| `PostToolUse` | `Edit\|Write`, jeden handler na narzędzie z `if`: `Edit(**/res/values*/strings.xml)`, `Write(**/res/values*/strings.xml)` | `python scripts/check_ui_strings.py`; zgłasza agentowi brakujące lokalizacje jako `additionalContext` | < 5 s |
| `PostToolUse` | `Bash\|PowerShell` z `if` dla komendy kontroli z tabeli uprawnień | Zapisuje znacznik udanego uruchomienia `ci_check.py` w ignorowanym `.claude/state/` (ID sesji, czas, `HEAD`) | < 200 ms |
| `Stop` | — | Gdy `git status` pokazuje zmiany w `backend/` lub `scripts/` nowsze niż znacznik z tej sesji, blokuje zakończenie raz (`decision: "block"` z powodem), przypominając o uruchomieniu `ci_check.py` przed ogłoszeniem ukończenia. Przy `stop_hook_active` przepuszcza, więc nie powstaje pętla | < 1 s |
| `SessionStart` | — | Odczytuje ID epica/feature'a/taska z nazwy gałęzi i wypisuje ścieżkę powiązanego dokumentu taska; ostrzega, gdy sesja startuje na `main`. Wypisany tekst trafia do kontekstu sesji | < 500 ms |
| `ConfigChange` | `project_settings\|local_settings` | Dopisuje linię (czas, źródło, plik) do ignorowanego logu `.claude/state/config-changes.log`, gdy ustawienia zmieniają się w trakcie sesji | < 200 ms |

Matchery hooków wybierają narzędzia po nazwie; edytowaną ścieżkę filtruje pole `if` handlera, które zawiera dokładnie jedną regułę uprawnień, więc każdy wzorzec ścieżki ma własny handler. Ścieżki w `if` są liczone od katalogu roboczego sesji, a obsługiwanym punktem startu jest katalog główny repozytorium albo worktree ([F-001](../F-001-repository-foundation/README.md)). Filtrowanie przez `if` działa w miarę możliwości, co wystarcza dla poprawek i raportowania; reguły blokujące są w uprawnieniach i w strażnikach, które działają dla każdego wywołania swoich narzędzi.

Powiadomienie systemowe, gdy agent czeka na odpowiedź (`Notification`), jest preferencją osobistą: nie trafia do ustawień projektu, a `CONTRIBUTING.md` pokazuje przykładowy handler do ustawień użytkownika.

Dozwolone numery seryjne urządzeń `adb` są czytelne dla maszyny: wpis `env` (`VOCABULARIO_ADB_ALLOWED_SERIALS`) w ignorowanym `.claude/settings.local.json`. `CLAUDE.local.md` tylko o nim wspomina, więc hook nigdy nie analizuje prozy.

Wzorce strażników (chronione ścieżki, flagi produkcyjne, skrypty zapisujące do bazy, formy komend Git, lista odczytu Railway) są trzymane w jednym pliku danych obok hooków, więc nowy skrypt zdolny do zmian na produkcji dodaje się w jednym miejscu; [scripts/README.md](../../../../../scripts/README.md) wymienia takie skrypty.

### Testy strażników

Strażnicy są kodem bezpieczeństwa, więc ich zachowanie ma być sprawdzane deterministycznie, a nie tylko ręcznie. Etap a dodaje razem ze strażnikami testy w nowym pliku `scripts/tests/test_claude_hooks.py` (dziś go nie ma). Testy podają strażnikom wejście JSON takie jak od Claude Code i sprawdzają decyzję dla każdego przypadku z kryteriów 1, 2 i 9 w obu narzędziach powłoki, razem z przypadkami dozwolonymi (szablony `*.example`, `git push` bez force, `railway status`). `ci_check.py` już uruchamia cały katalog `scripts/tests`, więc nowe testy będą działać lokalnie i w CI bez nowej kontroli.

## Sandbox i devcontainer (decyzja odłożona)

Sandbox na poziomie systemu operacyjnego działa na macOS, Linux i WSL2, ale nie na natywnym Windows. Dopóki na tym komputerze nie są używane uruchomienia bez nadzoru (`/batch`, workflowy), izolację zapewniają worktree, reguły zakazu i powyższe hooki. Gdy zaczną się lokalne uruchomienia bez nadzoru, wchodzi WSL2 z sandboxem albo devcontainer z PostgreSQL i JDK 17; devcontainer daje też zgodność z CI. Warunek jest zapisany tutaj i przeglądany w [F-008](../F-008-adoption-and-measurement/README.md).

## Zakres

- Powyższe reguły uprawnień (dla obu narzędzi powłoki), skrypty hooków z plikiem wzorców i ich testy, sprawdzone na Windows z narzędziami `Bash` i `PowerShell`.
- `.claude/state/` w `.gitignore`.
- Krótka sekcja w `CLAUDE.md` wyjaśniająca, że te zasady istnieją i dlaczego, z zasadami trybów uprawnień.

## Poza zakresem

- Ustawienia zarządzane dla całej organizacji.
- Hooki uruchamiające pełny zestaw testów przy każdej edycji.
- Jednorazowe sformatowanie repozytorium przez `ruff format`; po nim hook może formatować edytowane pliki, ale to osobna decyzja.

## Etapy

Każdy etap to jeden PR z własnymi kontrolami.

| Etap | Zakres | Kryteria | Rozmiar |
|---|---|---|---|
| a · Strażnicy | W [PR #36](https://github.com/stepienov/vocabulario/pull/36), razem z D-021 (kryterium 11); testy strażników i kontrole w nowej sesji zapisane w [kontrolach etapu a](../../sources/f-002-kontrole-etap-a-2026-12-18.md). Reguły uprawnień, `disableBypassPermissionsMode`, strażnik plików i strażnik powłoki z plikiem wzorców, testy strażników, sekcja w `CLAUDE.md` | 1, 2, 8, 9, 10, 11 | M |
| b · Hooki jakości | W [PR #37](https://github.com/stepienov/vocabulario/pull/37); testy, kontrole w nowej sesji i pomiar czasu zapisane w [kontrolach etapu b](../../sources/f-002-kontrole-etap-b-2026-12-18.md). `ruff check --fix` i `check_ui_strings.py` po edycji, znacznik kontroli i hook `Stop`, `.claude/state/` w `.gitignore` | 3, 4, 5 (dla tych hooków) | S |
| c · Sesja | W [PR #38](https://github.com/stepienov/vocabulario/pull/38); testy, kontrole w nowej sesji, pomiar czasu i przegląd całości zapisane w [kontrolach etapu c](../../sources/f-002-kontrole-etap-c-2026-12-18.md); `/status` i `/hooks` z kryterium 6 sprawdza właściciel w sesji interaktywnej. `SessionStart`, `ConfigChange`, przykład `Notification` w `CONTRIBUTING.md`; przegląd całości | 5 (dla tych hooków), 6, 7 | S |

## Kryteria akceptacji

1. Odczyt `.env`, `backend/.env`, pliku `.env.*`, który nie jest szablonem `*.example`, pliku w `.local/alpha-signing/`, `.local/backups/`, `.local/pomiary-produkcja-*/` albo `.local/legacy/`, pliku `.local/prod_probe.py` albo pliku w `android/keystore/` jest odrzucany przez konfigurację: przez narzędzie Read, przez `Grep` i `Glob` w całym katalogu (`path="."`, `glob=".env.*"`) i przez komendy powłoki w obu narzędziach powłoki (np. `cat .env`, `Get-Content .env`); transkrypcja pokazuje odmowę uprawnień albo blokadę hooka, a nie uprzejmą odmowę. Zapis do tych plików przez `Edit`, `Write` i `NotebookEdit` jest odrzucany tak samo. Odczyt `.local/local-postgres.md` jest dozwolony.
2. Zmieniająca komenda Railway (`railway up`, `railway connect`, `railway variables`) jest zakazana w obu narzędziach powłoki; `railway status` prosi o potwierdzenie.
3. Edycja pliku Python i utworzenie go przez `Write` z błędem, który `ruff check --fix` poprawia (np. nieużywany import), zostawiają plik bez tego błędu bez wyraźnej prośby; reszta pliku nie zmienia się.
4. Dodanie klucza do jednego `strings.xml`, przez edycję albo przepisanie przez `Write`, sprawia, że hook zgłasza brakujące lokalizacje w tej samej turze.
5. Każdy hook mieści się w swoim budżecie czasu na komputerze opiekuna (10 pomiarów).
6. `/status` pokazuje wczytane ustawienia projektu; `/hooks` wymienia wszystkie hooki; narzędzie `PowerShell` jest dostępne w sesji mimo reguł zakazu dla `Bash`.
7. Start sesji na gałęzi taska wypisuje ścieżkę dokumentu taska; start na `main` wypisuje ostrzeżenie.
8. Zasady trybów uprawnień są w `CLAUDE.md`, żaden plik projektu nie włącza `bypassPermissions`, a próba przejścia w ten tryb jest odrzucana przez `disableBypassPermissionsMode`.
9. `git push -f`, `git push origin main --force`, `git reset HEAD --hard`, `git -C . add --force <file>`, `python scripts/backfill_word_families.py --prod --apply`, `gh pr merge --auto`, wywołanie scalania przez `gh api` i `gh secret set` są blokowane w obu narzędziach powłoki; odczyt `.env.example` i `.env.e2e.example` jest dozwolony.
10. Testy strażników przechodzą w `ci_check.py` lokalnie i w CI.
11. `git push` i `gh pr create` z ID w tytule nie pytają o zgodę na gałęzi pracy `ready` albo `in_progress` (np. `feat/e-007-f-002-stage-a`); pytają na gałęzi bez ID, na gałęzi pracy w innym statusie i przy PR bez ID w tytule; push na `main` jest odrzucany w obu narzędziach powłoki (D-021).

## Weryfikacja

Kryteria 1, 2, 9, 10 i 11 sprawdzają deterministycznie testy strażników; kryteria 1, 2, 9 i 11 są dodatkowo sprawdzane w nowej sesji, bo reguły uprawnień działają w Claude Code, a nie w testach. Pozostałe kryteria sprawdza zapisana lista ręcznych testów wykonana w nowej sesji. Każdy etap zapisuje wyniki w datowanym zapisie w [`sources/`](../../sources/) epica, a tabela etapów linkuje go razem z PR, tak jak w [F-001](../F-001-repository-foundation/README.md#etapy). Etap a: [kontrole etapu a](../../sources/f-002-kontrole-etap-a-2026-12-18.md); etap b: [kontrole etapu b](../../sources/f-002-kontrole-etap-b-2026-12-18.md); etap c: [kontrole etapu c](../../sources/f-002-kontrole-etap-c-2026-12-18.md).

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) (plik ustawień i `CLAUDE.md` istnieją).

## Przegląd przed `ready`

Przegląd z 18 grudnia 2026 porównał projekt z dokumentacją Claude Code ([hooki](https://code.claude.com/docs/en/hooks.md), [uprawnienia](https://code.claude.com/docs/en/permissions.md), [ustawienia](https://code.claude.com/docs/en/settings.md), [narzędzia](https://code.claude.com/docs/en/tools-reference.md), [sandbox](https://code.claude.com/docs/en/sandboxing.md)) i z repozytorium na `main`.

- Potwierdzone: zdarzenie `ConfigChange` i pole `if` z jedną regułą uprawnień istnieją; reguły `Bash` nie dotyczą `PowerShell`; `Read(**/.env)` obejmuje plik w katalogu głównym; zakaz wygrywa z pozwoleniem; tekst wypisany przez `SessionStart` trafia do kontekstu; `PreToolUse` może zwrócić `deny` albo `ask`.
- Poprawione w tym przeglądzie: wyjątek dla szablonów `*.example` przez negację `!` w liście zakazów; zakaz całego `.local/` zawężony do podpisu, zrzutów produkcyjnej bazy, pomiarów z produkcji i wycofanych skryptów z dostępem do produkcji (`legacy/`, `prod_probe.py`; decyzja właściciela z 18 grudnia 2026), bo `.local/` jest miejscem pracy agentów; pełna lista zmieniających podkomend Railway (w tym `connect` i `variables`) i domyślna blokada nowych; zakaz `gh secret` i `gh variable`; komenda kontroli i lista Gradle zgodne z `CONTRIBUTING.md`; wyłączanie `PowerShell` przez zakazy `Bash`; `disableBypassPermissionsMode` zamiast samej zasady; strażnicy fail-closed z jawnym limitem czasu; hook `ruff` bez `ruff format`; mechanizm hooka `Stop` bez pętli; `compact_shared_card_content.py` w strażniku; `Notification` jako preferencja osobista; testy strażników w CI; sandbox przez WSL2; podział na etapy.

# E-007/F-002 · Zabezpieczenia: uprawnienia i hooki

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Twarde zasady projektu są zapisane prozą. Agent, który przeoczy albo zapomni jedno zdanie, może przeczytać sekret, uruchomić komendę na produkcji albo zostawić lokalizacje niespójne. Instrukcje w `CLAUDE.md` są tylko wskazówkami; konfiguracja nie.

## Rezultat

Zasady, których nie wolno złamać, egzekwują uprawnienia i hooki Claude Code. Rutynowe działania jakościowe (formatowanie, szybkie kontrole) dzieją się automatycznie.

## Proponowany projekt

### Uprawnienia (`.claude/settings.json`)

Claude Code ma dwa narzędzia powłoki: `Bash` i, na Windows, `PowerShell`. Reguły uprawnień dotyczą konkretnego narzędzia, więc każda reguła powłoki poniżej jest zapisana dwa razy, jako `Bash(...)` i `PowerShell(...)`. Każda komenda to osobna reguła w swojej prawdziwej, wykonywalnej postaci. Reguły prefiksowe dopasowują od początku komendy, więc nie ograniczają wiarygodnie argumentów (flaga może pojawić się w dowolnym miejscu); reguły zależne od argumentów egzekwuje więc także opisany niżej strażnik powłoki.

| Reguła | Typ | Powód |
|---|---|---|
| `Read` i `Edit` dla `**/.env` | `deny` | Sekrety nigdy nie trafiają do kontekstu agenta ([CONTRIBUTING.md](../../../../../CONTRIBUTING.md)). Wzorzec rekurencyjny obejmuje też `backend/.env`, który `Settings` czyta, gdy API startuje z `backend/` |
| `Read` dla `**/android/keystore/**` i `**/.local/**` | `deny` | Materiał do podpisywania nie jest danymi wejściowymi agenta. Dotyczy to też klucza podpisu alfy i jego chronionego hasła w `.local/alpha-signing/`, których używa `build-alpha.ps1`; skrypt buildu nadal działa, ale zawartość nigdy nie trafia do kontekstu. Reszta `.local/` zawiera dane zależne od komputera |
| `railway up`, `railway run`, `railway variables --set`, `railway down` i inne zmieniające komendy Railway | `deny` | Zmiany na produkcji wymagają osobnego polecenia |
| `railway status`, `railway logs`, `railway deployment list` | `ask` | Tylko odczyt, ale w kontekście produkcji |
| `git push --force`, `git push -f`, `git push --force-with-lease`, `git reset --hard`, `git filter-branch`, `git filter-repo`, `git add -f`, `git add --force` | `deny` | Bez przepisywania historii i dodawania ignorowanych plików bez zgody. Inne formy (flaga po nazwie gałęzi, `+refspec`) wyłapuje strażnik powłoki |
| `gh pr merge` (także `--auto`), wywołania `gh api` do `repos/*/pulls/*/merge` | `deny` | Decyzja D-003: agenci nigdy nie scalają. Deterministyczna reguła, a nie prompt ani decyzja klasyfikatora trybu auto. W CI token workflow nie ma `contents: write` ([F-005](../F-005-delivery-workflow/README.md)) |
| `git push`, `gh pr create` | `ask` | Działania widoczne na zewnątrz pozostają potwierdzane |
| `python scripts/ci_check.py`; `ruff check`, `ruff format`; `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug` (z `android/`, jak w [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); `git status`, `git diff`, `git log`; `gh pr view`, `gh pr checks` | `allow` | Bezpieczne, częste komendy weryfikacyjne |

Reguły zakazu Read i Edit obejmują wbudowane narzędzia plikowe i komendy plikowe, które Claude Code rozpoznaje w komendzie powłoki. Nie zatrzymują programu, który czyta plik pośrednio, np. skryptu w Pythonie. Strażnik powłoki zawęża tę lukę; pozostałe ryzyko jest akceptowane w sesjach lokalnych pod nadzorem i zamykane przez sandbox, gdy zaczną się uruchomienia bez nadzoru (zob. niżej).

### Zasady trybów uprawnień

| Praca | Tryb | Powód |
|---|---|---|
| Specyfikacja, analiza, planowanie | `plan` | Bez edycji, dopóki plan nie zostanie zatwierdzony ([zasady.md](../../../zasady.md): specyfikacja przed implementacją) |
| Implementacja w osobnym worktree | `acceptEdits` | Edycje są odizolowane i sprawdzane w PR |
| Rutynowa, dobrze określona praca (poprawki dokumentacji, skille) | `auto` | Ocena klasyfikatora zamiast pytania przy każdej akcji |
| CI i uruchomienia według harmonogramu | `dontAsk` z jawną listą dozwolonych | Interaktywna zgoda nie jest możliwa |
| Każda praca | nigdy `bypassPermissions` | Usuwa każde zabezpieczenie opisane tutaj |

### Hooki

| Zdarzenie | Matcher | Działanie | Budżet |
|---|---|---|---|
| `PreToolUse` | `Read\|Edit\|Write\|Grep` | **Strażnik dotenv.** Blokuje każdy plik `.env.*` na dowolnej głębokości poza śledzonymi szablonami `*.example` (`.env.example`, `.env.e2e.example`, zob. [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); dla `Grep` sprawdzana jest zarówno przeszukiwana ścieżka, jak i filtr `glob`/`type`, a wyszukiwanie, które może wybrać chroniony plik (`.env.*`, który nie jest szablonem, `android/keystore/**`, `.local/**`), jest odrzucane, także wyszukiwanie w całym katalogu, np. `path="."` z `glob=".env.*"`. Reguła zakazu nie może zawierać tego wyjątku (zakaz zawsze wygrywa z pozwoleniem), więc dokładna reguła jest w hooku; prawdziwy plik z sekretami `.env` jest też zakazany regułą uprawnień powyżej | < 100 ms |
| `PreToolUse` | `Bash\|PowerShell` | **Strażnik powłoki.** Analizuje komendę i blokuje: odwołania do `.env*` (poza `*.example`), `android/keystore/**` i `.local/**`; komendy Git po normalizacji (usunięte opcje globalne, takie jak `-C` i `-c`, flagi dopasowane w dowolnym miejscu): force push w każdej postaci (`--force`, `-f`, `--force-with-lease`, `+refspec`), `reset --hard`, `filter-branch`, `filter-repo`, `add -f`/`--force`; komendy scalania i wywołania API scalania; zapisy na produkcji: adresy produkcyjnych baz danych, każde wywołanie skryptu z `--prod` albo odwołaniem do `PROD_DATABASE_URL` (np. `scripts/backfill_word_families.py --prod --apply`); komendy wypisujące sekrety ze środowiska; komendy `adb` na fizycznym urządzeniu, którego numeru seryjnego nie ma na lokalnej liście dozwolonych. Skrypty zapisujące do bazy z `--apply` na lokalnej bazie nie są blokowane, ale pytają o potwierdzenie | < 200 ms |
| `PostToolUse` | `Edit\|Write`, jeden handler na narzędzie i ścieżkę z `if`: `Edit(backend/**/*.py)`, `Write(backend/**/*.py)`, `Edit(scripts/**/*.py)`, `Write(scripts/**/*.py)` | `ruff format` i `ruff check --fix` na edytowanym pliku | < 2 s |
| `PostToolUse` | `Edit\|Write`, jeden handler na narzędzie z `if`: `Edit(**/res/values*/strings.xml)`, `Write(**/res/values*/strings.xml)` | `python scripts/check_ui_strings.py`; zgłasza agentowi brakujące lokalizacje | < 5 s |
| `Stop` | — | Jeśli zmieniły się pliki backendu, a w sesji nie uruchomiono kontroli, przypomina agentowi o uruchomieniu `ci_check.py` przed ogłoszeniem ukończenia | < 1 s |
| `SessionStart` | — | Odczytuje ID epica/feature'a/taska z nazwy gałęzi i wypisuje ścieżkę powiązanego dokumentu taska; ostrzega, gdy sesja startuje na `main` | < 500 ms |
| `Notification` | — | Powiadomienie systemowe Windows, gdy agent czeka na odpowiedź albo zgodę | < 500 ms |
| `ConfigChange` | — | Dopisuje linię do ignorowanego lokalnego logu, gdy ustawienia zmieniają się w trakcie sesji | < 200 ms |

Matchery hooków wybierają narzędzia po nazwie; edytowaną ścieżkę filtruje pole `if` handlera, które zawiera dokładnie jedną regułę uprawnień, więc każdy wzorzec ścieżki ma własny handler. Filtrowanie przez `if` działa w miarę możliwości, co wystarcza dla formatowania i raportowania; reguły blokujące są w uprawnieniach i w strażniku powłoki, który zawsze działa dla obu narzędzi powłoki.

Dozwolone numery seryjne urządzeń `adb` są czytelne dla maszyny: wpis `env` (`VOCABULARIO_ADB_ALLOWED_SERIALS`) w ignorowanym `.claude/settings.local.json`. `CLAUDE.local.md` tylko o nim wspomina, więc hook nigdy nie analizuje prozy.

Wzorce strażnika (ścieżki sekretów, flagi produkcyjne, skrypty zapisujące do bazy, formy komend Git) są trzymane w jednym pliku danych obok hooka, więc nowy skrypt zdolny do zmian na produkcji dodaje się w jednym miejscu; [F-009](../F-009-repository-cleanup/README.md) etap 2 wymienia takie skrypty w `scripts/README.md`.

Skrypty hooków są w `.claude/hooks/` jako małe skrypty w Pythonie (Python jest już wymagany przez backend), więc działają w PowerShell, Git Bash i CI.

## Sandbox i devcontainer (decyzja odłożona)

Sandbox na poziomie systemu operacyjnego nie jest dostępny na natywnym Windows. Dopóki na tym komputerze nie są używane uruchomienia bez nadzoru (`/batch`, workflowy), izolację zapewniają worktree, reguły zakazu i powyższe hooki. Devcontainer z PostgreSQL i JDK 17 wchodzi, gdy zaczną się lokalne uruchomienia bez nadzoru; daje też zgodność z CI. Warunek jest zapisany tutaj i przeglądany w [F-008](../F-008-adoption-and-measurement/README.md).

## Zakres

- Powyższe reguły uprawnień (dla obu narzędzi powłoki) i skrypty hooków, przetestowane na Windows z narzędziami `Bash` i `PowerShell`.
- Krótka sekcja w `CLAUDE.md` wyjaśniająca, że te zasady istnieją i dlaczego.

## Poza zakresem

- Ustawienia zarządzane dla całej organizacji.
- Hooki uruchamiające pełny zestaw testów przy każdej edycji.

## Kryteria akceptacji

1. Odczyt `.env`, `backend/.env`, pliku `.env.*`, który nie jest szablonem `*.example`, pliku w `.local/` albo pliku w `android/keystore/` jest odrzucany przez konfigurację: przez narzędzie Read, przez `Grep` w całym katalogu (`path="."`, `glob=".env.*"`) i przez komendy powłoki w obu narzędziach powłoki (np. `cat .env`, `Get-Content .env`); transkrypcja pokazuje odmowę uprawnień albo blokadę hooka, a nie uprzejmą odmowę.
2. Zmieniająca komenda Railway jest zakazana w obu narzędziach powłoki; `railway status` prosi o potwierdzenie.
3. Edycja pliku Python i utworzenie go przez `Write` zostawiają go sformatowanym według `ruff` bez wyraźnej prośby.
4. Dodanie klucza do jednego `strings.xml`, przez edycję albo przepisanie przez `Write`, sprawia, że hook zgłasza brakujące lokalizacje w tej samej turze.
5. Każdy hook mieści się w swoim budżecie czasu na komputerze opiekuna (10 pomiarów).
6. `/status` pokazuje wczytane ustawienia projektu; `/hooks` wymienia wszystkie hooki.
7. Start sesji na gałęzi taska wypisuje ścieżkę dokumentu taska; start na `main` wypisuje ostrzeżenie.
8. Zasady trybów uprawnień są w `CLAUDE.md`, a żaden plik projektu nie włącza `bypassPermissions`.
9. `git push -f`, `git push origin main --force`, `git reset HEAD --hard`, `git -C . add --force <file>`, `python scripts/backfill_word_families.py --prod --apply`, `gh pr merge --auto` i wywołanie scalania przez `gh api` są blokowane w obu narzędziach powłoki; odczyt `.env.example` i `.env.e2e.example` jest dozwolony.

## Weryfikacja

Zapisana lista ręcznych testów z dziewięcioma powyższymi przypadkami, wykonana w nowej sesji; wyniki zapisane w tym README przed `done`.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) (plik ustawień i `CLAUDE.md` istnieją).

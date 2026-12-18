# Vocabulario: instrukcje dla Claude Code

@AGENTS.md

Powyższy import jest konieczny: Claude Code czyta `AGENTS.md` sam tylko wtedy, gdy nie ma `CLAUDE.md` ani `CLAUDE.local.md`. Wspólne zasady zmieniaj w `AGENTS.md`, nie tutaj.

## Tylko dla Claude Code

- Sesję uruchamiaj w katalogu głównym repozytorium albo worktree: ustawienia projektu (`.claude/settings.json`) są czytane tylko z katalogu startu. Jeśli sesja wystartowała w `backend/`, `android/` lub innym podkatalogu, poproś o ponowne uruchomienie w katalogu głównym.
- Definicji, odwołań i wywołań w Pythonie i Kotlinie szukaj narzędziem `LSP` (`goToDefinition`, `findReferences`, `incomingCalls`), nie wyszukiwaniem tekstu. Serwer języka indeksuje projekt po starcie: gdy pierwsze `findReferences` zwraca tylko definicję, spróbuj `incomingCalls` albo powtórz po chwili. Instalację serwerów opisuje [CONTRIBUTING.md](CONTRIBUTING.md#serwery-języka-dla-claude-code).
- Reguły w `.claude/rules/` ładują się, gdy pracujesz na plikach z ich ścieżki (`backend/`, `android/`, `docs/`). Nie powtarzaj ich treści w odpowiedziach ani tutaj.
- Fakty o tym komputerze (lokalny PostgreSQL, venv, `adb`, emulator) są w ignorowanym `CLAUDE.local.md`.

## Zabezpieczenia

Twarde zasady z „Czego nie robić” egzekwuje konfiguracja, a nie ta proza ([E-007/F-002](docs/epics/E-007-claude-code-workflow/features/F-002-guardrails-and-hooks/README.md)):

- `.claude/settings.json` zakazuje odczytu i zapisu `.env` (poza szablonami `*.example`), kluczy podpisu i danych z produkcji w `.local/`, zmieniających komend Railway, force-push, `git add -f`, scalania PR-ów oraz zmian `gh secret` i `gh variable`. `railway status`/`logs` wymagają potwierdzenia. `git push` i `gh pr create` przechodzą bez pytania tylko dla pracy zatwierdzonej w planie (D-021); push na `main` jest zablokowany.
- Strażnicy w `.claude/hooks/` (`guard_files.py`, `guard_shell.py` z `guard_plan.py`) sprawdzają każde wywołanie narzędzi plikowych i obu powłok, także flagi w dowolnym miejscu komendy, `--prod`, `PROD_DATABASE_URL` i `adb` na fizycznym urządzeniu. Działają fail-closed. Wzorce są w jednym pliku `guard_patterns.json`; testy w `scripts/tests/test_claude_hooks.py`.
- Hooki jakości po edycji: `ruff check --fix` dla `backend/` i `scripts/` (po komunikacie przeczytaj plik ponownie) oraz `check_ui_strings.py` po zmianie `strings.xml`. Hook `Stop` raz przypomina o `ci_check.py`, gdy kod zmienił się po ostatniej udanej kontroli w sesji.
- Hooki sesji: `SessionStart` podaje dokument pracy z nazwy gałęzi albo ostrzega przed pracą na `main`; `ConfigChange` zapisuje zmiany ustawień w trakcie sesji do ignorowanego `.claude/state/config-changes.log`.
- Odmowa strażnika to granica, nie przeszkoda: nie obchodź jej innym narzędziem ani skryptem, tylko powiedz właścicielowi, czego potrzebujesz.

Tryby uprawnień: `plan` do specyfikacji i planowania, `acceptEdits` do implementacji w worktree, `auto` do rutynowej pracy nad dokumentacją i skillami, `dontAsk` z listą dozwolonych w CI. `bypassPermissions` jest wyłączony przez `disableBypassPermissionsMode`; tryb wybiera osoba uruchamiająca sesję.

## Pamięć automatyczna

- Pamięć automatyczna przechowuje tylko osobiste notatki robocze i preferencje właściciela.
- Fakt o projekcie potrzebny każdemu współtwórcy lub asystentowi trafia do `AGENTS.md` (albo do reguły w `.claude/rules/`) przez zmianę w PR, a nie do pamięci.
- Gdy w pamięci znajdziesz fakt ważny dla wszystkich, zaproponuj przeniesienie go do wspólnych plików.

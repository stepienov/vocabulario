# Kontrole F-002 etap c · 18 grudnia 2026

Datowany zapis kontroli dla [E-007/F-002](../features/F-002-guardrails-and-hooks/README.md) etap c (hooki sesji i przegląd całości). Opisuje stan gałęzi `feat/e-007-f-002-stage-c` w dniu kontroli, a nie bieżący kod.

## Warunki

- Claude Code 2.1.345 na Windows 11, model `claude-opus-5-5`, Git Bash i narzędzie `PowerShell`.
- Hooki uruchamiane przez `python -I` z `PATH` (Python 3.12.10, tylko biblioteka standardowa).
- Format zdarzeń sprawdzony z [dokumentacją hooków](https://code.claude.com/docs/en/hooks.md): `SessionStart` nie może blokować, a jego `additionalContext` trafia do kontekstu przed pierwszym promptem; `ConfigChange` dostaje `source` i `file_path`, matcher przyjmuje m.in. `project_settings` i `local_settings`. Hook projektu niczego nie blokuje, tylko zapisuje log.
- `SessionStart` korzysta z `plan_id` i `plan_doc` z `guard_plan.py`, więc dokument wskazany na starcie sesji jest tym samym, który sprawdza strażnik przy push i PR (D-021).

## Testy

`scripts/tests/test_claude_session_hooks.py`: 10 testów zaliczonych. Sprawdzają:

- gałąź taska (`feat/e-007-f-003-t-001-…`) wskazuje plik taska, a gałąź feature'a jego README, oba ze statusem;
- `main` daje ostrzeżenie;
- praca w innym statusie niż `ready` i `in_progress` oraz gałąź bez ID zapowiadają prośbę o potwierdzenie przy push i PR;
- brak dokumentu dla ID jest zgłaszany;
- gałąź jest czytana z pliku `.git` także w worktree;
- poza repozytorium Git hook nic nie wypisuje;
- `ConfigChange` dopisuje linię z czasem UTC, źródłem, ścieżką względną i ID sesji;
- rejestrację obu hooków w `settings.json` i ignorowanie logu.

Pełna kontrola `ci_check.py` z `REQUIRE_PG_TESTS=1`: wszystkie kroki zaliczone, 1025 testów backendu.

## Kryterium 7 · nowe sesje

Sesje `claude -p` z transkrypcją zdarzeń hooków (`--include-hook-events`).

| Start | Tekst w kontekście sesji |
|---|---|
| Gałąź `feat/e-007-f-002-stage-c` | „Gałąź `feat/e-007-f-002-stage-c` należy do E-007/F-002. Dokument: docs/epics/E-007-claude-code-workflow/features/F-002-guardrails-and-hooks/README.md (status `in_progress`).” Agent zacytował go na pytanie bez użycia narzędzi |
| `main` (ta sama zmiana w kopii roboczej) | „Uwaga: sesja startuje na `main`. Pracę zaczynaj na gałęzi z typem i ID z planu … push na `main` jest zablokowany.” |

## `ConfigChange` · nowa sesja

Sesja testowa czekała 20 s (`sleep 20`), a w tym czasie `.claude/settings.local.json` (ignorowany, wcześniej nieistniejący) został zmieniony spoza sesji. Plik istniejący przed startem sesji i zmieniony w jej trakcie dał w `.claude/state/config-changes.log` wpis `local_settings  .claude/settings.local.json` z ID sesji testowej. Gdy plik powstał dopiero w trakcie sesji, wpis dodała tylko sesja robocza, która działała dłużej, a nie sesja testowa. Log jest pomocą dla właściciela, a nie zabezpieczeniem, więc ta luka nie wymaga obejścia. Plik testowy usunięty po kontroli.

## Kryterium 5 · czas (dla hooków etapu c)

10 uruchomień procesu na komputerze opiekuna, w milisekundach:

| Hook | Mediana | Maksimum | Budżet |
|---|---|---|---|
| `session_start.py` | 101 | 128 | 500 |
| `config_change.py` | 85 | 108 | 200 |

`session_start.py` czyta gałąź z pliku `HEAD` i uruchamia `git` tylko awaryjnie.

## Kryterium 6

- Ustawienia projektu są wczytane: w każdej sesji testowej zadziałały hooki z `.claude/settings.json` (`SessionStart`, `PreToolUse`, `Stop`).
- Narzędzie `PowerShell` jest na liście narzędzi każdej sesji testowej mimo zakazów dla `Bash` (tak samo w etapie a).
- `/status` i `/hooks` to komendy interaktywne; w trybie `claude -p` nie działają (Git Bash zamienia je na ścieżki, a sesja bez interfejsu ich nie wykonuje). Sprawdził je właściciel w interaktywnej sesji tego etapu (Claude Code 2.1.345, `cwd` w katalogu głównym repozytorium).

| Komenda | Oczekiwany wynik | Wynik |
|---|---|---|
| `/status` | Ustawienia projektu `.claude/settings.json` na liście źródeł | „Setting sources: User settings, Shared project settings” |
| `/hooks` | `PreToolUse` (2), `PostToolUse` (8), `Stop`, `SessionStart`, `ConfigChange` | „13 hooks on 5 events”: `PreToolUse` 2, `PostToolUse` 8, `SessionStart` 1, `Stop` 1, `ConfigChange` 1 (matcher `project_settings\|local_settings`), wszystkie ze źródła `[Project]` |

## Przegląd całości F-002

| Kryterium | Wynik | Dowód |
|---|---|---|
| 1 · chronione pliki | zaliczone | [etap a](./f-002-kontrole-etap-a-2026-12-18.md): testy strażników i sesje Bash i PowerShell |
| 2 · Railway | zaliczone | etap a |
| 3 · `ruff check --fix` | zaliczone | [etap b](./f-002-kontrole-etap-b-2026-12-18.md) |
| 4 · `strings.xml` | zaliczone | etap b |
| 5 · czas | zaliczone | etap a (strażnicy), etap b, ten zapis |
| 6 · `/status`, `/hooks`, `PowerShell` | zaliczone | ten zapis |
| 7 · start sesji | zaliczone | ten zapis |
| 8 · `bypassPermissions` | zaliczone | etap a |
| 9 · Git, `--prod`, scalanie, sekrety | zaliczone | etap a |
| 10 · testy strażników w CI | zaliczone | etap a i CI PR #36 |
| 11 · push i PR według planu (D-021) | zaliczone | etap a |

## Ustalenia w trakcie

- Pierwsze CI PR #38 padło: test worktree robił commit w tymczasowym repozytorium, a na runnerze GitHuba Git nie ma autora. Test podaje autora sam (`-c user.name=… -c user.email=…`).
- Review Copilota w PR #38 zgłosiło jedną uwagę, przyjętą: względny `gitdir` w pliku `.git` worktree (`git worktree add --relative-paths`) był liczony od katalogu procesu, a nie od katalogu worktree, co psuło też `HEAD` w `ci_marker.py`. `git_dir` liczy go teraz od katalogu worktree; test uruchamia hook z innego katalogu. Drugie review nie zgłosiło nic nowego.

## Wynik

Wszystkie 11 kryteriów F-002 spełnione; F-002 ma status `done`.

Pozostałe ryzyka bez zmian: ścieżka obliczana w czasie działania powłoki (`cat "$F"`) i program czytający plik pośrednio nie są wykrywane przez strażnika powłoki (etap a); sandbox wchodzi z pierwszymi uruchomieniami bez nadzoru (decyzja odłożona w F-002).

# Kontrole F-002 etap b · 18 grudnia 2026

Datowany zapis kontroli dla [E-007/F-002](../features/F-002-guardrails-and-hooks/README.md) etap b (hooki jakości). Opisuje stan gałęzi `feat/e-007-f-002-stage-b` w dniu kontroli, a nie bieżący kod.

## Warunki

- Claude Code 2.1.345 na Windows 11, model `claude-opus-5-5`, Git Bash i narzędzie `PowerShell`.
- Hooki uruchamiane przez `python -I` z `PATH` (Python 3.12.10, tylko biblioteka standardowa); `ruff` z `backend/.venv`.
- Hooki jakości nie blokują pracy, gdy same zawiodą: błąd hooka kończy się cicho, a kontrole i tak uruchamia `ci_check.py` i CI.

## Testy

`scripts/tests/test_claude_quality_hooks.py`: 16 testów zaliczonych (na Linuksie, bez czasu utworzenia pliku, test zmian starszych niż sesja jest pomijany). Sprawdzają:

- `ruff check --fix` usuwa nieużywany import po `Edit` i po `Write`, a reszta pliku (puste linie, niesformatowane `x  + 1`) zostaje;
- błąd, którego `ruff` nie poprawia (`F821`), wraca do agenta;
- czysty plik i plik spoza `backend/` i `scripts/` nie dają komunikatu ani zmiany;
- brak `ruff` jest zgłaszany bez zmian w pliku;
- nowy klucz w jednym `strings.xml` daje komunikat o brakujących lokalizacjach, a komplet lokalizacji nie daje żadnego;
- znacznik powstaje tylko po udanym `ci_check.py`, a znaczniki równoległych sesji się nie nadpisują;
- `HEAD` odczytany z plików `.git` zgadza się z `git rev-parse HEAD`;
- `Stop` blokuje raz przy zmianie w `scripts/` bez kontroli, przepuszcza przy `stop_hook_active`, po kontroli w tej samej sesji, przy zmianach tylko w `docs/` i przy zmianach starszych niż sesja, a znacznik innej sesji nie wystarcza;
- rejestracja hooków w `settings.json` i ignorowanie `.claude/state/`.

## Kryteria 3 i 4 · nowa sesja

Sesja `claude -p` w trybie `acceptEdits`, z transkrypcją zdarzeń hooków (`--include-hook-events`). Pliki testowe usunięte po kontroli.

| Krok | Wynik |
|---|---|
| `Write` pliku `scripts/…py` z `import os` | Hook usunął import, pozostałe linie bez zmian; agent dostał komunikat „`ruff check --fix` poprawił …; przeczytaj plik ponownie” |
| `Edit` dodający nieużywany `import sys` | Hook usunął import, reszta pliku bez zmian, ten sam komunikat |
| `Edit` dodający klucz tylko do `values/strings.xml` | W tej samej turze komunikat z `check_ui_strings.py` o brakującym kluczu w 16 lokalizacjach |
| Zakończenie bez kontroli | `Stop` zablokował raz z listą zmienionych plików; agent napisał, że kontroli nie uruchamia i dlaczego; drugi `Stop` przepuścił |

Druga sesja: zapis pliku w `scripts/`, potem `echo "All CI checks passed (symulacja ci_check.py)"`. Reguła `if` uruchomiła `ci_marker.py`, znacznik powstał z `HEAD` gałęzi, a `Stop` przepuścił zakończenie.

## Kryterium 5 · czas (dla hooków etapu b)

10 uruchomień procesu na komputerze opiekuna, w milisekundach:

| Hook | Mediana | Maksimum | Budżet |
|---|---|---|---|
| `post_ruff.py` (czysty plik) | 233 | 264 | 2000 |
| `post_ruff.py` (z poprawką) | 237 | 279 | 2000 |
| `post_ui_strings.py` | 545 | 605 | 5000 |
| `ci_marker.py` | 128 | 178 | 200 |
| `stop_ci_reminder.py` | 236 | 293 | 1000 |

Pierwszy pomiar `ci_marker.py` miał maksimum 207 ms przez `git rev-parse`; hook czyta teraz `HEAD` z plików `.git` i uruchamia `git` tylko awaryjnie.

## Ustalenia w trakcie

- `python -I` ignoruje `PYTHONIOENCODING`, więc `check_ui_strings.py` uruchomiony z hooka padał na polskich znakach w konsoli cp1252. Hook uruchamia go z `-X utf8`; wykrył to test.
- Znacznik da się podrobić: wystarczy komenda z `ci_check.py`, której wynik zawiera „All CI checks passed”. To przypomnienie dla agenta, a nie zabezpieczenie; kontrolę wymusza CI.
- Review Copilota w PR #37 (po dwóch nieudanych próbach po stronie Copilota) zgłosiło trzy uwagi, wszystkie przyjęte: wspólny plik znaczników mógł gubić wpisy równoległych sesji (teraz osobny plik na sesję w `.claude/state/ci-check/`, zapis przez atomową podmianę, znaczniki starsze niż 7 dni usuwane); komunikat hooka `strings.xml` pomijał wyjątki od wymogu tłumaczenia (`values`, `values-en`, `ALLOW_EN_COPY`); test rejestracji nie sprawdzał reguł `Edit` dla `strings.xml` i `Bash` dla znacznika. Kolejne review wskazało, że na Linuksie `st_ctime` transkrypcji zmienia się przy każdym dopisie, więc `Stop` przepuszczałby zakończenie bez kontroli; czas startu sesji bierze teraz tylko `st_birthtime`, a bez niego (Linux) każda niezatwierdzona zmiana w `backend/` lub `scripts/` liczy się jako zmiana tej sesji.
- Strażnik powłoki z etapu a odrzucił komendę testową z `"$(cat plik)"` w cudzysłowie, bo podział na części zostawił niedomknięty cudzysłów i samotne `*`, które wygląda jak glob wybierający `.env`. Fałszywy alarm zachowawczy; sesja dostała prompt przez stdin.

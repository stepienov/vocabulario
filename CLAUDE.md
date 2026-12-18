# Vocabulario: instrukcje dla Claude Code

@AGENTS.md

Powyższy import jest konieczny: Claude Code czyta `AGENTS.md` sam tylko wtedy, gdy nie ma `CLAUDE.md` ani `CLAUDE.local.md`. Wspólne zasady zmieniaj w `AGENTS.md`, nie tutaj.

## Tylko dla Claude Code

- Sesję uruchamiaj w katalogu głównym repozytorium albo worktree: ustawienia projektu (`.claude/settings.json`) są czytane tylko z katalogu startu. Jeśli sesja wystartowała w `backend/`, `android/` lub innym podkatalogu, poproś o ponowne uruchomienie w katalogu głównym.
- Definicji, odwołań i wywołań w Pythonie i Kotlinie szukaj narzędziem `LSP` (`goToDefinition`, `findReferences`, `incomingCalls`), nie wyszukiwaniem tekstu. Serwer języka indeksuje projekt po starcie: gdy pierwsze `findReferences` zwraca tylko definicję, spróbuj `incomingCalls` albo powtórz po chwili. Instalację serwerów opisuje [CONTRIBUTING.md](CONTRIBUTING.md#serwery-języka-dla-claude-code).
- Reguły w `.claude/rules/` ładują się, gdy pracujesz na plikach z ich ścieżki (`backend/`, `android/`, `docs/`). Nie powtarzaj ich treści w odpowiedziach ani tutaj.
- Fakty o tym komputerze (lokalny PostgreSQL, venv, `adb`, emulator) są w ignorowanym `CLAUDE.local.md`.

## Pamięć automatyczna

- Pamięć automatyczna przechowuje tylko osobiste notatki robocze i preferencje właściciela.
- Fakt o projekcie potrzebny każdemu współtwórcy lub asystentowi trafia do `AGENTS.md` (albo do reguły w `.claude/rules/`) przez zmianę w PR, a nie do pamięci.
- Gdy w pamięci znajdziesz fakt ważny dla wszystkich, zaproponuj przeniesienie go do wspólnych plików.

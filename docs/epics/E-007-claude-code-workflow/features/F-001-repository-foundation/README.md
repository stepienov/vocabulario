# E-007/F-001 · Fundament repozytorium: kontekst i ustawienia

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Nowa sesja agenta zaczyna, nie znając projektu: komend, inwariantów, zasad dokumentacji ani tego, gdzie co leży. Ta wiedza istnieje, ale jest podzielona między instrukcje Copilota w Git, lokalne reguły Cursora i pamięć opiekuna. Każdą sesję trzeba ręcznie wprowadzać od nowa.

## Rezultat

Każda sesja Claude Code otwarta w repozytorium wie bez wprowadzenia, jak zbudować, przetestować i zweryfikować projekt, których inwariantów nie wolno jej złamać i jak zorganizowana jest dokumentacja. Inne asystenty czytają to samo źródło prawdy.

## Proponowany projekt

| Artefakt | W Git | Treść |
|---|---|---|
| `AGENTS.md` (katalog główny) | Tak | Źródło prawdy niezależne od narzędzia: opis projektu, komendy, inwarianty, mapa repozytorium, zasady dokumentacji. Czytają go Copilot, Cursor i inne asystenty |
| `CLAUDE.md` (katalog główny) | Tak | Importuje `@AGENTS.md`, a potem dodaje tylko treść specyficzną dla Claude: skille, agentów, hooki, zasady trybów uprawnień, zasady pamięci automatycznej. Jeśli wspólna treść jest w `AGENTS.md`, poniższe elementy są tam; w przeciwnym razie w `CLAUDE.md`: opis projektu w jednym akapicie; dokładne komendy (`python scripts/ci_check.py`, kontrole Gradle dla Androida z [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); inwarianty produktu (`learnable` ≠ `ready`, limity importu, brak głosu/STT, 17 lokalizacji); mapa repozytorium; odesłanie do [zasady.md](../../../zasady.md) w sprawie epików; lista „czego nie robić”. Cel: poniżej 150 linii. |
| `.claude/rules/backend.md` | Tak | Dla `backend/**`: wzorce async SQLAlchemy i SAVEPOINT, budżet wywołań LLM, kontrakt testów PostgreSQL, Railway wdraża tylko `backend/` |
| `.claude/rules/android.md` | Tak | Dla `android/**`: konwencje Compose i Room, i18n we wszystkich lokalizacjach, zmiany Androida nie wdrażają się na Railway |
| `.claude/rules/docs.md` | Tak | Dla `docs/**`: stałe ID, statusy, dowody, linki względne |
| `.claude/settings.json` | Tak | Wspólne uprawnienia i hooki (treść określa [F-002](../F-002-guardrails-and-hooks/README.md)). W odróżnieniu od `CLAUDE.md` ustawienia projektu nie są dziedziczone z katalogów nadrzędnych: są czytane tylko z katalogu, w którym sesja się zaczyna. Obsługiwanym punktem startu jest więc katalog główny repozytorium albo katalog główny worktree, który jest pełną kopią roboczą z tym samym plikiem |
| `CLAUDE.local.md`, `.claude/settings.local.json` | Nie (ignorowane) | Fakty zależne od komputera: port i katalog danych lokalnego PostgreSQL, ścieżka `adb`, nazwa emulatora |
| `backend/.claude/settings.json`, `android/.claude/settings.json` | Tak | Zabezpieczenie fail-closed dla sesji uruchomionych w podkatalogu: zakaz `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash` i `PowerShell`, więc taka sesja nie przeczyta sekretów (`backend/.env`, pliki podpisu w `android/`) ani niczego nie zmieni. `CLAUDE.md`, który nadal ładuje się z katalogu nadrzędnego, każe agentowi poprosić o ponowne uruchomienie w katalogu głównym. Pliki są celowo samowystarczalne, bo ustawienia podkatalogu nie nakładają się na plik z katalogu głównego |
| `.gitignore` | Tak | Dodać `CLAUDE.local.md`, `.claude/settings.local.json`, `.claude/worktrees/` |
| Zasady dotyczące błędów w [zasady.md](../../../zasady.md) (nowa sekcja o błędach) | Tak | Małe błędy żyją w GitHub Issues, większe stają się taskiem lub feature'em w epiku, do którego należą; poprawka wymaga testu odtwarzającego błąd. Niezależne od narzędzia, więc każdy asystent idzie tą samą drogą ([F-003](../F-003-project-skills/README.md) `report-bug`) |
| Zasady śledzenia pracy w `AGENTS.md` | Tak | Gdzie żyje każdy rodzaj pracy (D-018), konwencja tytułu PR (conventional commit z ID taska albo `Fixes #N` dla błędu) i etykiety `bug`, `accepted`, `steward`, żeby każdy asystent szedł tą samą drogą ([F-005](../F-005-delivery-workflow/README.md#śledzenie-pracy-decyzja-d-018)) |
| `SECURITY.md` i prywatne zgłaszanie podatności w GitHub | Tak (plik); prywatne zgłaszanie podatności włączone 13 grudnia 2026 | Repozytorium jest publiczne: błędy istotne dla bezpieczeństwa są zgłaszane prywatnie, nigdy jako publiczne issues ([F-003](../F-003-project-skills/README.md#zgłoszenia-błędów)) |
| `.github/ISSUE_TEMPLATE/bug.yml` | Tak | Szablon błędu: kroki odtworzenia, oczekiwane i faktyczne zachowanie, środowisko, wersja aplikacji, dowody bez danych osobowych |
| `.github/copilot-instructions.md` | Tak | Ograniczony do odesłania do `AGENTS.md` i stylu review specyficznego dla Copilota, żeby zasady się nie dublowały |
| Zasady pamięci automatycznej (sekcja w `CLAUDE.md`) | Tak | Fakty o projekcie potrzebne każdemu współtwórcy trafiają do `AGENTS.md`/`CLAUDE.md` przez zmianę po review; pamięć automatyczna przechowuje tylko osobiste notatki robocze. Fakt znaleziony w pamięci automatycznej, który jest ważny dla wszystkich, przenosi się do wspólnych plików |
| Pluginy analizy kodu | Tak (ustawienia pluginów projektu) | Oficjalne pluginy `pyright-lsp` (Python) i `kotlin-lsp` (Kotlin), żeby agenci szukali definicji i odwołań zamiast przeszukiwać tekst dużych plików. Pliki wykonywalne serwerów języka są instalowane na każdym komputerze; instalacja `kotlin-lsp` na Windows jest sprawdzana przed `ready` |
| Lokalne `.cursor/rules/*.mdc` | Nie | Treść zależna od komputera przechodzi do `CLAUDE.local.md`; treść ogólna do `CLAUDE.md`; nieaktualna ścieżka Railway jest poprawiana |

## Zakres

- Napisanie `AGENTS.md`, `CLAUDE.md` i reguł przypisanych do ścieżek na podstawie istniejącej, sprawdzonej treści, zaczynając od wyniku `/init` i przeglądając go względem uporządkowanego repozytorium.
- Zasady pamięci automatycznej i pluginy analizy kodu.
- Oddzielenie treści wspólnej od zależnej od komputera.
- Aktualizacja `.gitignore` i instrukcji Copilota.

## Poza zakresem

- Same hooki i reguły uprawnień ([F-002](../F-002-guardrails-and-hooks/README.md)).
- Przepisywanie dokumentacji produktu; `CLAUDE.md` do niej linkuje zamiast ją kopiować.

## Kryteria akceptacji

1. Nowa sesja zapytana „jak zweryfikować zmianę w backendzie?” odpowiada `python scripts/ci_check.py` i wymaganiem testów na PostgreSQL, bez wcześniejszego otwierania innych plików.
2. Nowa sesja poproszona o dodanie tekstu interfejsu wspomina o wszystkich lokalizacjach i kontroli w CI.
3. `CLAUDE.md` ma poniżej 150 linii i nie zawiera sekretów, osobistych ścieżek ani portów.
4. Żadna zasada nie występuje w różnym brzmieniu w `AGENTS.md`, `CLAUDE.md` i `.github/copilot-instructions.md`; wspólne zasady są tylko w `AGENTS.md`.
5. Poproszona o znalezienie wszystkich wywołań funkcji backendu sesja używa pluginu analizy kodu zamiast wyszukiwania tekstu.
6. `git status` pokazuje `CLAUDE.local.md` i `.claude/settings.local.json` jako ignorowane.
7. `/memory` w Claude Code wymienia główny `CLAUDE.md`; reguły przypisane do ścieżek ładują się, gdy dotykane są pliki z ich ścieżki.
8. Sesja uruchomiona w `backend/` lub `android/` nie może czytać plików (sprawdzone na `backend/.env` i pliku w `android/keystore/`), edytować plików ani uruchamiać komend powłoki, a agent prosi o ponowne uruchomienie w katalogu głównym repozytorium.
9. Gdy [F-009](../F-009-repository-cleanup/README.md) ma status `done`, `AGENTS.md`, `CLAUDE.md` i reguły przypisane do ścieżek są ponownie przeglądane względem repozytorium i poprawiane w jednym PR.

## Weryfikacja

Kontrole 1, 2, 5 i 7 oraz odpowiedź agenta w kontroli 8 sprawdzają zachowanie modelu, które nie jest deterministyczne: każda przechodzi tylko w 3 z 3 nowych sesji. Prompty i odpowiedzi są zapisane w tym README, żeby kontrole można było powtórzyć po zmianie modelu. Kontrole 3, 4 i 6 przez `wc -l`, przegląd diffu i `git check-ignore -v`. Kontrola 8 także przez odrzucony odczyt i edycję w transkrypcji, z obu katalogów. Kontrola 9 przez link do PR z ponownym przeglądem.

## Zależności

- **Start:** [E-007/F-009](../F-009-repository-cleanup/README.md) etapy 0–2 (błędy, deterministyczne kontrole, ogólna dokumentacja), zgodnie z decyzją D-005. Etapy 3–5 zmieniają dokumenty epików, martwy kod i strukturę, do których `CLAUDE.md` linkuje, a których nie opisuje; pozostałą lukę zamyka kryterium 9.
- **Następnie:** F-002 do F-005 budują na tym kontekście.

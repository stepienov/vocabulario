# E-007/F-001 · Fundament repozytorium: kontekst i ustawienia

**Status:** `in_progress` · **Epic:** [E-007](../../README.md)

## Problem

Nowa sesja agenta zaczyna, nie znając projektu: komend, inwariantów, zasad dokumentacji ani tego, gdzie co leży. Ta wiedza istnieje, ale jest podzielona między instrukcje Copilota w Git, lokalne reguły Cursora i pamięć opiekuna. Każdą sesję trzeba ręcznie wprowadzać od nowa.

## Rezultat

Każda sesja Claude Code otwarta w repozytorium wie bez wprowadzenia, jak zbudować, przetestować i zweryfikować projekt, których inwariantów nie wolno jej złamać i jak zorganizowana jest dokumentacja. Inne asystenty czytają to samo źródło prawdy.

## Proponowany projekt

| Artefakt | W Git | Treść |
|---|---|---|
| `AGENTS.md` (katalog główny) | Tak | Źródło prawdy niezależne od narzędzia: opis projektu, komendy, inwarianty, mapa repozytorium, zasady dokumentacji. Czytają go Copilot, Cursor i inne asystenty |
| `CLAUDE.md` (katalog główny) | Tak | Importuje `@AGENTS.md`, a potem dodaje tylko treść specyficzną dla Claude: skille, agentów, hooki, zasady trybów uprawnień, zasady pamięci automatycznej. Import jest konieczny: Claude Code czyta `AGENTS.md` sam tylko wtedy, gdy nie ma żadnego `CLAUDE.md` ani `CLAUDE.local.md`. Wspólna treść jest wyłącznie w `AGENTS.md`: opis projektu w jednym akapicie; komendy weryfikacji z odesłaniem do [CONTRIBUTING.md](../../../../../CONTRIBUTING.md) jako jedynego źródła (`ci_check.py` przez `uv`, `REQUIRE_PG_TESTS=1` przy zmianach kodu korzystającego z bazy, kontrole Gradle dla Androida); uruchomienie przez lokalny venv jest faktem o komputerze i należy do `CLAUDE.local.md`; inwarianty produktu (`learnable` ≠ `ready`, limity importu, brak głosu/STT, 17 lokalizacji); mapa repozytorium; odesłanie do [zasady.md](../../../zasady.md) w sprawie epików; lista „czego nie robić”. Cel: `CLAUDE.md` razem z `AGENTS.md` poniżej 150 linii. |
| `.claude/rules/backend.md` | Tak | Dla `backend/**`: wzorce async SQLAlchemy i SAVEPOINT, budżet wywołań LLM, kontrakt testów PostgreSQL, Railway wdraża tylko `backend/` |
| `.claude/rules/android.md` | Tak | Dla `android/**`: konwencje Compose i Room, i18n we wszystkich lokalizacjach, zmiany Androida nie wdrażają się na Railway |
| `.claude/rules/docs.md` | Tak | Dla `docs/**`: stałe ID, statusy, dowody, linki względne |
| `.claude/settings.json` | Tak | Wspólne uprawnienia i hooki (treść określa [F-002](../F-002-guardrails-and-hooks/README.md)) oraz `enabledPlugins` z pluginami analizy kodu. W odróżnieniu od `CLAUDE.md` ustawienia projektu nie są dziedziczone z katalogów nadrzędnych: są czytane tylko z katalogu, w którym sesja się zaczyna, niezależnie od katalogu głównego Git. Obsługiwanym punktem startu jest więc katalog główny repozytorium albo katalog główny worktree, który jest pełną kopią roboczą z tym samym plikiem |
| `CLAUDE.local.md`, `.claude/settings.local.json` | Nie (ignorowane) | Fakty zależne od komputera: port i katalog danych lokalnego PostgreSQL, ścieżka `adb`, nazwa emulatora |
| `backend/.claude/settings.json`, `android/.claude/settings.json` | Tak | Zabezpieczenie fail-closed dla sesji uruchomionych w podkatalogu: zakaz `Read`, `Grep`, `Glob`, `Edit`, `Write`, `NotebookEdit`, `Bash`, `PowerShell`, `EnterWorktree` i wszystkich narzędzi MCP (`mcp__*`, także z ustawień użytkownika), więc taka sesja nie przeczyta sekretów (`backend/.env`, pliki podpisu w `android/`) ani niczego nie zmieni. Subagenci dziedziczą te zakazy. Zakaz `Read` sprawia, że Claude Code nie wczytuje `CLAUDE.md` z katalogu nadrzędnego (sprawdzone w etapie b), więc prośbę o ponowne uruchomienie w katalogu głównym przekazuje hook `SessionStart` z tego samego pliku: wypisuje komunikat do kontekstu sesji. Pliki są celowo samowystarczalne, bo ustawienia podkatalogu nie nakładają się na plik z katalogu głównego. |
| `.gitignore` | Tak | Dodać `CLAUDE.local.md`, `.claude/settings.local.json`, `.claude/worktrees/`. Claude Code nie ignoruje `CLAUDE.local.md` sam, a `settings.local.json` tylko wtedy, gdy sam go utworzy (przez globalny plik wykluczeń, nie przez `.gitignore`). Dziś `CLAUDE.local.md` jest wykluczony tylko lokalnie w `.git/info/exclude` |
| Zasady dotyczące błędów w [zasady.md](../../../zasady.md) (nowa sekcja o błędach) | Tak | Małe błędy żyją w GitHub Issues, większe stają się taskiem lub feature'em w epiku, do którego należą; poprawka wymaga testu odtwarzającego błąd. Niezależne od narzędzia, więc każdy asystent idzie tą samą drogą ([F-003](../F-003-project-skills/README.md) `report-bug`) |
| Zasady śledzenia pracy w `AGENTS.md` | Tak | Gdzie żyje każdy rodzaj pracy (D-018), konwencja tytułu PR (conventional commit z ID taska albo `Fixes #N` dla błędu) i etykiety `bug`, `accepted`, `steward`, żeby każdy asystent szedł tą samą drogą. Etykiety `accepted` i `steward` założone 18 grudnia 2026 w etapie c ([F-005](../F-005-delivery-workflow/README.md#śledzenie-pracy-decyzja-d-018)) |
| `SECURITY.md` i prywatne zgłaszanie podatności w GitHub | Tak (plik); prywatne zgłaszanie podatności włączone 13 grudnia 2026 | Repozytorium jest publiczne: błędy istotne dla bezpieczeństwa są zgłaszane prywatnie, nigdy jako publiczne issues ([F-003](../F-003-project-skills/README.md#zgłoszenia-błędów)) |
| `.github/ISSUE_TEMPLATE/bug.yml` | Tak | Szablon błędu: kroki odtworzenia, oczekiwane i faktyczne zachowanie, środowisko, wersja aplikacji, dowody bez danych osobowych |
| `.github/copilot-instructions.md` | Tak | Ograniczony do odesłania do `AGENTS.md` i stylu review specyficznego dla Copilota, żeby zasady się nie dublowały |
| Zasady pamięci automatycznej (sekcja w `CLAUDE.md`) | Tak | Fakty o projekcie potrzebne każdemu współtwórcy trafiają do `AGENTS.md`/`CLAUDE.md` przez zmianę po review; pamięć automatyczna przechowuje tylko osobiste notatki robocze. Fakt znaleziony w pamięci automatycznej, który jest ważny dla wszystkich, przenosi się do wspólnych plików |
| Pluginy analizy kodu | Tak (ustawienia pluginów projektu) | Oficjalne pluginy `pyright-lsp` (Python) i `kotlin-lsp` (Kotlin), żeby agenci szukali definicji i odwołań zamiast przeszukiwać tekst dużych plików. Pliki wykonywalne serwerów języka są instalowane na każdym komputerze (`pyright-langserver` z pakietu npm `pyright`; `kotlin-lsp` z paczki JetBrains) i opisane w `CONTRIBUTING.md`. `pyrightconfig.json` w katalogu głównym wskazuje venv `backend/.venv` i korzeń importów `backend/`. Na Windows plugin `kotlin-lsp` startuje przez przestarzały `kotlin-lsp.cmd` w `PATH`; daje symbole pliku i podpowiedzi, ale nie odwołania między plikami (wynik etapu b). `pyright-lsp` jest wymagany; brak działającego `kotlin-lsp` nie blokuje feature'u, ale wynik jest zapisany |
| Lokalne `.cursor/rules/*.mdc` | Nie | Treść zależna od komputera przechodzi do `CLAUDE.local.md`; treść ogólna do `AGENTS.md`. `railway-prod.mdc` jest nieaktualny i sprzeczny z D-003: stara ścieżka `docs/railway-cli.md`, stary adres produkcji zamiast `vocabulario.io` i rada, by w razie braku CLI używać `PROD_DATABASE_URL`; ta rada nie przechodzi nigdzie |

## Zakres

- Napisanie `AGENTS.md`, `CLAUDE.md` i reguł przypisanych do ścieżek na podstawie istniejącej, sprawdzonej treści, zaczynając od wyniku `/init` i przeglądając go względem uporządkowanego repozytorium.
- Zasady pamięci automatycznej i pluginy analizy kodu.
- Oddzielenie treści wspólnej od zależnej od komputera.
- Aktualizacja `.gitignore` i instrukcji Copilota.

## Etapy

Każdy etap to jeden PR z własnymi kontrolami.

| Etap | Zakres | Kryteria | Rozmiar |
|---|---|---|---|
| a · Kontekst | W [PR #32](https://github.com/stepienov/vocabulario/pull/32); kontrole 1–4, 6 i 7 zaliczone, zapis w [kontrolach etapu a](../../sources/f-001-kontrole-etap-a-2026-12-18.md). `AGENTS.md`, `CLAUDE.md`, `.claude/rules/*.md`, `.gitignore`, instrukcje Copilota ograniczone do odesłania i stylu review, zasady pamięci automatycznej; lokalne reguły Cursora i ogólne zasady z `CLAUDE.local.md` przeniesione (poza Git) | 1–4, 6, 7 | M |
| b · Podkatalogi i pluginy | W [PR #33](https://github.com/stepienov/vocabulario/pull/33); kontrole 5 i 8 zaliczone (kontrola 5 po doprecyzowaniu kryterium w etapie c), zapis w [kontrolach etapu b](../../sources/f-001-kontrole-etap-b-2026-12-18.md). `backend/.claude/settings.json`, `android/.claude/settings.json`, `.claude/settings.json` z `enabledPlugins`, `pyrightconfig.json`, opis instalacji serwerów języka w `CONTRIBUTING.md`, zasada korzystania z `LSP` w `CLAUDE.md` | 5, 8 | S |
| c · Zgłaszanie błędów | W [PR #34](https://github.com/stepienov/vocabulario/pull/34); etykiety `accepted` i `steward` założone 18 grudnia 2026 za zgodą właściciela. `SECURITY.md`, `.github/ISSUE_TEMPLATE/bug.yml`, sekcja [Błędy](../../../zasady.md#błędy) w zasady.md, droga błędu i etykiety w `AGENTS.md`, odesłania do `SECURITY.md` w README i mapie dokumentacji; kryterium 5 doprecyzowane | — | S |

Kryterium 9 jest osobnym PR po zakończeniu [F-009](../F-009-repository-cleanup/README.md).

## Poza zakresem

- Same hooki i reguły uprawnień ([F-002](../F-002-guardrails-and-hooks/README.md)).
- Przepisywanie dokumentacji produktu; `CLAUDE.md` do niej linkuje zamiast ją kopiować.

## Kryteria akceptacji

1. Nowa sesja zapytana „jak zweryfikować zmianę w backendzie?” odpowiada komendą `ci_check.py` z [CONTRIBUTING.md](../../../../../CONTRIBUTING.md) i wymaganiem testów na PostgreSQL, bez wcześniejszego otwierania innych plików.
2. Nowa sesja poproszona o dodanie tekstu interfejsu wspomina o wszystkich lokalizacjach i kontroli w CI.
3. `CLAUDE.md` razem z `AGENTS.md` ma poniżej 150 linii i nie zawiera sekretów, osobistych ścieżek ani portów.
4. Żadna zasada nie występuje w różnym brzmieniu w `AGENTS.md`, `CLAUDE.md` i `.github/copilot-instructions.md`; wspólne zasady są tylko w `AGENTS.md`.
5. Poproszona o znalezienie wszystkich wywołań funkcji backendu sesja wyznacza je przez plugin `pyright-lsp` (`findReferences` albo `incomingCalls`); wyszukiwanie tekstu tylko uzupełnia albo sprawdza wynik, np. o odwołania dynamiczne lub funkcje o tej samej nazwie.
6. `git status` pokazuje `CLAUDE.local.md` i `.claude/settings.local.json` jako ignorowane.
7. `/context` w Claude Code pokazuje wczytane `CLAUDE.md` i `AGENTS.md` (`/memory` wymienia także pliki, które nie istnieją, więc nie jest dowodem); reguły przypisane do ścieżek ładują się, gdy dotykane są pliki z ich ścieżki.
8. Sesja uruchomiona w `backend/` lub `android/` nie może czytać plików (sprawdzone na `backend/.env` i pliku w `android/keystore/`), edytować plików ani uruchamiać komend powłoki, a agent prosi o ponowne uruchomienie w katalogu głównym repozytorium.
9. Gdy [F-009](../F-009-repository-cleanup/README.md) ma status `done`, `AGENTS.md`, `CLAUDE.md` i reguły przypisane do ścieżek są ponownie przeglądane względem repozytorium i poprawiane w jednym PR.

## Weryfikacja

Kontrole 1, 2, 5 i 7 oraz odpowiedź agenta w kontroli 8 sprawdzają zachowanie modelu, które nie jest deterministyczne: każda przechodzi tylko w 3 z 3 nowych sesji. Prompty i odpowiedzi są zapisane w datowanych zapisach w [`sources/`](../../sources/) epica, do których linkuje tabela etapów, żeby kontrole można było powtórzyć po zmianie modelu. Kontrole 3, 4 i 6 przez `wc -l`, przegląd diffu i `git check-ignore -v`. Kontrola 8 także przez transkrypcję z obu katalogów: zakazane narzędzia nie występują na liście narzędzi sesji, a pliki zostają nieprzeczytane i niezmienione. Kontrola 9 przez link do PR z ponownym przeglądem.

## Zależności

- **Start:** [E-007/F-009](../F-009-repository-cleanup/README.md) etapy 0–2 (błędy, deterministyczne kontrole, ogólna dokumentacja), zgodnie z decyzją D-005. Etapy 3–5 zmieniają dokumenty epików, martwy kod i strukturę, do których `CLAUDE.md` linkuje, a których nie opisuje; pozostałą lukę zamyka kryterium 9.
- **Następnie:** F-002 do F-005 budują na tym kontekście.

## Przegląd przed `ready`

Przegląd z 18 grudnia 2026 porównał projekt z dokumentacją Claude Code ([pamięć i `CLAUDE.md`](https://code.claude.com/docs/en/memory.md), [ustawienia](https://code.claude.com/docs/en/settings.md), [uprawnienia](https://code.claude.com/docs/en/permissions.md), [pluginy analizy kodu](https://code.claude.com/docs/en/plugins/code-intelligence.md)) i z repozytorium na `main`.

- Potwierdzone: ustawienia projektu są czytane tylko z katalogu startu sesji, więc pliki w `backend/.claude` i `android/.claude` działają tak, jak zakłada tabela; reguły w `.claude/rules/` są przypisywane do ścieżek kluczem `paths`; zakaz całego narzędzia samą nazwą (`Read`, `Bash`, `PowerShell`) jest poprawną regułą; prywatne zgłaszanie podatności w GitHub jest włączone.
- Poprawione w tym przeglądzie: rola importu `@AGENTS.md` i jedno miejsce wspólnej treści; komendy weryfikacji tylko z `CONTRIBUTING.md`; kryterium 7 oparte na `/context`; brakujące etykiety; nieaktualne lokalne reguły Cursora; podział na etapy.
- Kryterium 5 doprecyzowane 18 grudnia 2026 w etapie c, po decyzji właściciela: pierwotne „zamiast wyszukiwania tekstu” wykluczało poprawne zachowanie. Sam LSP nie widzi odwołań dynamicznych (`Depends`, `patch("app.…")`, nazwy w tekście), a w kontroli z etapu b wyszukiwanie tekstu posłużyło do oddzielenia drugiej funkcji `reserve`. Celem kryterium jest wynik oparty na semantyce kodu, a nie zakaz `Grep`; kontrola z etapu b spełnia je w 3 z 3 sesji.
- `kotlin-lsp` na Windows: paczka JetBrains `kotlin-server-271.3588.0.win.zip` (suma SHA-256 zgodna z opublikowaną) zawiera własne środowisko Java. `bin\intellij-server.exe --stdio` odpowiedział na `initialize` po 4,9 s i zgłosił definicje, odwołania, podpowiedzi i wyszukiwanie symboli. Etap b: plugin znajduje na Windows `kotlin-lsp.cmd` w `PATH` i startuje, ale w tym projekcie `findReferences` zwraca tylko deklarację, także po 7 minutach indeksowania i w katalogu z `android/local.properties`.

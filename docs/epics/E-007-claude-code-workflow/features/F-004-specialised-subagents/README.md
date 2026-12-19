# E-007/F-004 · Wyspecjalizowane subagenty

**Status:** `in_progress` · **Epic:** [E-007](../../README.md)

## Problem

Jedna sesja prowadzi rozpoznanie, implementuje i robi review własnej pracy. Jej kontekst zapełnia się zawartością plików, a recenzent, który dzieli rozumowanie implementującego, ma skłonność do jego potwierdzania. Vocabulario ma ryzyka dziedzinowe, które ogólne review przeoczy: dodatkowe płatne wywołania LLM, zapytania N+1, inwarianty etapów nauki i poprawność językową siatek odmian.

## Rezultat

Wyspecjalizowane subagenty w `.claude/agents/` zajmują się review dziedzinowym z własnym kontekstem, ograniczonymi narzędziami i stałym formatem wyniku. Są commitowane, więc każda sesja i każdy współtwórca dostaje tych samych recenzentów. Szerokie rozpoznanie robi wbudowany subagent `Explore`; projekt nie dodaje własnego.

## Proponowane subagenty

| Agent | Cel | Kontrakt, względem którego ocenia | Wynik |
|---|---|---|---|
| `llm-cost-reviewer` | Znajduje nowe lub zdublowane wywołania LLM, spekulacyjne wywołania, które nie mogą zwrócić wyniku, brak rozliczania budżetu, ponowienia bez limitu | Inwarianty z `AGENTS.md`, [E-002](../../../E-002-szybka-nauka/README.md), [E-005](../../../E-005-wspolna-tresc-kart/README.md), `backend/app/services/ai_budget.py` | Ustalenia z plikiem i linią, szacowanym wpływem na liczbę wywołań i wagą |
| `backend-invariants-reviewer` | Sprawdza `learnable` ≠ `ready`, limity importu, wzorce SAVEPOINT i współbieżności, odczyty N+1, ponownie wprowadzone odpytywanie | Inwarianty z `AGENTS.md`, [schemat wzbogacania karty](../../../../reference/wzbogacanie-karty-schemat.md), [E-002](../../../E-002-szybka-nauka/README.md), [E-005](../../../E-005-wspolna-tresc-kart/README.md), `.claude/rules/backend.md` | Ustalenia przypisane do kontraktu, który łamią |
| `lsp-linguist` | Przegląda manifesty LSP i wynik odmian dla języka: kompletność siatki, etykiety, formy, które nie powinny istnieć | `backend/app/lsp/<język>/manifest.yaml`, [szablon manifestu](../../../../reference/lsp-manifest-template.yaml), konwencje siatek z [E-006/F-002](../../../E-006-odmiany-z-darmowych-zrodel/features/F-002-siatki-odmian/README.md) | Ustalenia dla każdego języka z przykładami |
| `android-reviewer` | Stan w Compose, migracje Room, synchronizacja offline, kompletność i18n | `.claude/rules/android.md`, inwarianty z `AGENTS.md` | Ustalenia z plikiem i linią |
| `docs-steward` | Sprawdza dokumenty epików, feature'ów i tasków względem [zasady.md](../../../zasady.md), a pozostałą dokumentację względem słownika i reguły dowodów, w tym, czego nie widzi `check_docs.py`: minimalną zawartość dokumentu danego poziomu, mierzalność kryteriów akceptacji, dowody dla twierdzeń o stanie, decyzje właściciela oddzielone od technicznych. W plikach kontekstu AI (`AGENTS.md`, `CLAUDE.md`, `.claude/rules/`, skille, agenci): jedno źródło prawdy bez dublowania zasad, odesłania zamiast kopii, język według D-019 | [zasady.md](../../../zasady.md), `.claude/rules/docs.md`, [słownik terminów](../../../../reference/slownik-terminow.md) | Lista naruszeń zasad z odwołaniem do punktu zasad |

Wszystkie agenty mają `tools: Read, Grep, Glob`. Model dla każdego agenta:

| Agent | Model (`model` we frontmatterze) | Powód |
|---|---|---|
| `llm-cost-reviewer`, `backend-invariants-reviewer`, `android-reviewer`, `docs-steward` | `sonnet` | Review oparte na wzorcach względem spisanych kontraktów |
| `lsp-linguist` | `opus` | Ocena językowa w 16 językach |

Model jest ustawiony aliasem we frontmatterze każdego agenta i przeglądany w [F-008](../F-008-adoption-and-measurement/README.md) na podstawie zmierzonej jakości i wykorzystania planu.

## Zasady subagentów

Fakty o subagentach pochodzą z [dokumentacji Claude Code](https://code.claude.com/docs/en/sub-agents.md) z 18 grudnia 2026.

- **Tylko do odczytu przez jawną listę narzędzi.** Pominięte pole `tools` oznacza dziedziczenie wszystkich narzędzi, a subagent z `Bash` może zmieniać pliki przez powłokę. Każdy agent ma więc jawne `tools: Read, Grep, Glob`, bez `Edit`, `Write`, `NotebookEdit`, `Bash` i `PowerShell`. Pole `tools` nie zawęża `Bash` do wybranych komend, więc żaden agent nie dostaje powłoki, także `lsp-linguist`.
- **Komendy uruchamia sesja główna.** Diff (`git diff` względem `origin/main`) i wynik skryptów walidacji (`lsp_sync.py`, a po scaleniu skrypty walidacji E-006) uruchamia sesja główna i przekazuje je subagentowi: krótki tekst w wiadomości zlecenia, dłuższy jako plik w ignorowanym `.local/review/`, który subagent czyta przez `Read`.
- **Bez wniosku implementującego.** Subagent nie widzi historii rozmowy, tylko wiadomość zlecenia, `CLAUDE.md` z `AGENTS.md` i stan Git. Zlecenie zawiera diff albo ścieżkę do niego, listę kontraktów z tabeli wyżej i pytanie, a nie ocenę ani opis rozwiązania. Wzór zlecenia jest częścią udokumentowanego sposobu uruchamiania.
- **Zabezpieczenia działają także w subagentach.** Subagent dziedziczy reguły uprawnień projektu, a hooki `PreToolUse` i `PostToolUse` z `.claude/settings.json` działają dla jego wywołań tak samo jak w sesji głównej ([F-002](../F-002-guardrails-and-hooks/README.md)). Agenci projektu nie ustawiają `permissionMode`, `hooks`, `mcpServers`, `isolation` ani `memory` (pamięć daje subagentowi także `Write` i `Edit`).
- **Frontmatter sprawdzany testem.** Claude Code bez błędu pomija nieznane pole i pomija cały plik bez `name`, bez `description` albo z błędnym YAML. Test w `scripts/tests` (uruchamiany przez `ci_check.py`) sprawdza dla każdego pliku w `.claude/agents/`: wymagane pola, nazwę różną od wbudowanych agentów (`Explore`, `Plan`, `general-purpose` i inne), jawne `tools` bez narzędzi zapisu i powłoki oraz jawny `model`.
- **Wynik w stałym formacie.** Ustalenie ma plik i linię (albo dokument i sekcję), złamany kontrakt, wagę i krótkie uzasadnienie; brak ustaleń jest jawnym wynikiem. Agenci zgłaszają ustalenia i nie edytują plików.

## Uruchamianie przed PR

Sesja główna wybiera recenzentów według zmienionych ścieżek: `backend/**` → `llm-cost-reviewer` i `backend-invariants-reviewer`; `backend/app/lsp/**` → dodatkowo `lsp-linguist`; `android/**` → `android-reviewer`; każdy zmieniony śledzony plik Markdown (poza datowanymi dowodami w `sources/` i `docs/archive/` oraz wersjami językowymi tekstów prawnych) oraz `.claude/rules/**`, `.claude/skills/**` i `.claude/agents/**` → `docs-steward` (zgodnie z [F-005](../F-005-delivery-workflow/README.md), które kieruje do niego zmiany dokumentacji oraz definicji skilli i agentów). Wybranych recenzentów uruchamia równolegle i poprawia albo jawnie odrzuca każde ustalenie, a wynik trafia do opisu PR ([F-005](../F-005-delivery-workflow/README.md)). Etap c dopisuje tę procedurę i wzór zlecenia do `CLAUDE.md` w kilku linijkach; do tego czasu nie ma ich w repozytorium. Pełną pętlę dostarczania opisuje F-005.

## Zakres

- Pięciu powyższych agentów z opisami wystarczająco dokładnymi do automatycznego delegowania.
- Test definicji agentów w `scripts/tests`.
- Udokumentowany sposób równoległego uruchamiania właściwych recenzentów przed PR i wzór zlecenia (używany przez [F-005](../F-005-delivery-workflow/README.md)).
- Krok review przez `docs-steward` w skillach specyfikacji z [F-003](../F-003-project-skills/README.md#skille-specyfikacji), jeśli te skille już istnieją; w przeciwnym razie dopisuje go F-003.

## Poza zakresem

- Agenci, którzy samodzielnie piszą kod w tle.
- Własny agent rozpoznania zamiast wbudowanego `Explore`.
- Zastąpienie ludzkiego review decyzji produktowych.

## Kryteria akceptacji

1. Każdy z pięciu agentów da się wywołać z nowej sesji w katalogu głównym repozytorium (`@agent-<nazwa>` albo prośba o użycie agenta z nazwy) i odpowiada w formacie wyniku; opis wystarcza, żeby Claude sam wybrał właściwego agenta do prośby o review zmiany w `backend/`.
2. Na podstawionym testowym diffie, który dodaje zdublowane wywołanie LLM, `llm-cost-reviewer` zgłasza je z plikiem i linią.
3. Na podstawionym testowym diffie, który oznacza kartę jako `ready`, zanim istnieją przykłady, `backend-invariants-reviewer` zgłasza złamany kontrakt.
4. Na manifeście z usuniętym przypadkiem w `nouns.cases` polskiego manifestu `lsp-linguist` zgłasza lukę.
5. Na podstawionym testowym diffie, który zmienia encję Room bez migracji, `android-reviewer` zgłasza brak migracji z plikiem i linią.
6. Na podstawionym dokumencie feature'u, który przechodzi `check_docs.py`, ale nie ma mierzalnych kryteriów akceptacji i twierdzi „zweryfikowane” bez dowodu, `docs-steward` zgłasza oba naruszenia.
7. Żaden agent nie ma narzędzi `Edit`, `Write`, `NotebookEdit`, `Bash` ani `PowerShell`, każdy ma jawne `tools` i `model`, a nazwa żadnego nie pokrywa się z wbudowanym agentem; pilnuje tego test w `ci_check.py`.
8. Na czystym diffie (zmiana bez naruszeń) każdy z agentów z kryteriów 2–5 zwraca jawny brak ustaleń, a nie ustalenia wymyślone.

## Weryfikacja

Kryterium 7 sprawdza deterministycznie test definicji agentów. Kryteria 1–6 i 8 sprawdzają zachowanie modelu, które nie jest deterministyczne: każda kontrola przechodzi w 3 z 3 nowych sesji. Podstawione diffy i dokumenty są na gałęzi jednorazowej i nie są scalane. Prompty, diffy i odpowiedzi są zapisane w datowanym zapisie w [`sources/`](../../sources/) epica, a każdy etap dodaje link do niego w swoim wierszu tabeli etapów; bez tego linku etap nie jest zaliczony.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) i [E-007/F-002](../F-002-guardrails-and-hooks/README.md) (strażnicy działają także w subagentach).
- **Wejścia:** kontrakty w [E-002](../../../E-002-szybka-nauka/README.md), [E-005](../../../E-005-wspolna-tresc-kart/README.md) i [schemacie wzbogacania karty](../../../../reference/wzbogacanie-karty-schemat.md); konwencje siatek w [E-006/F-002](../../../E-006-odmiany-z-darmowych-zrodel/features/F-002-siatki-odmian/README.md) (`draft`): do ich ustalenia `lsp-linguist` ocenia względem istniejących manifestów i szablonu, a kryterium 4 korzysta z istniejącego `nouns.cases`.
- **Używają:** [E-007/F-003](../F-003-project-skills/README.md) (`docs-steward` w skillach specyfikacji), [E-007/F-005](../F-005-delivery-workflow/README.md) (recenzenci przed PR).

## Etapy

Każdy etap to jeden PR z własnymi kontrolami.

| Etap | Zakres | Kryteria | Rozmiar |
|---|---|---|---|
| a · `docs-steward` i test | W [PR #42](https://github.com/stepienov/vocabulario/pull/42); kontrole 1, 6 i 7 dla `docs-steward` zaliczone, zapis w [kontrolach etapu a](../../sources/f-004-kontrole-etap-a-2026-12-19.md). `docs-steward`, test definicji agentów `scripts/tests/test_claude_agents.py`; skille specyfikacji F-003 jeszcze nie istnieją, więc krok review dopisze F-003 etap a | 1, 6, 7 (dla tego agenta) | S |
| b · Recenzenci backendu | `llm-cost-reviewer`, `backend-invariants-reviewer` | 1–3, 7, 8 | M |
| c · Android, LSP i uruchamianie | `android-reviewer`, `lsp-linguist`, procedura uruchamiania przed PR i wzór zlecenia w `CLAUDE.md` | 1, 4, 5, 7, 8 | M |

Etap a jest pierwszy, bo odblokowuje krok review w skillach specyfikacji z F-003.

## Przegląd przed `ready`

Przegląd z 18 grudnia 2026 porównał projekt z dokumentacją [subagentów](https://code.claude.com/docs/en/sub-agents.md), [uprawnień](https://code.claude.com/docs/en/permissions.md), [trybów uprawnień](https://code.claude.com/docs/en/permission-modes.md) i [worktree](https://code.claude.com/docs/en/worktrees.md) oraz z repozytorium na `main`; zmiany i ich uzasadnienie są w [PR #40](https://github.com/stepienov/vocabulario/pull/40).

- Potwierdzone w podlinkowanej dokumentacji: agenci projektu w `.claude/agents/` są wczytywani także w sesji worktree i odświeżani w trwającej sesji; `model` przyjmuje aliasy `sonnet`, `opus`, `haiku`, `fable` albo pełne ID; reguły zakazu i hooki `PreToolUse` z ustawień projektu działają w subagentach; subagent nie widzi historii rozmowy i nie może zadawać pytań właścicielowi; kilku subagentów może działać równolegle.
- Poprawione w tym przeglądzie: `/agents` w aktualnych wersjach nie wypisuje agentów, więc kryterium 1 sprawdza wywołanie każdego agenta; jawne `tools` u każdego agenta, bo pominięte pole daje wszystkie narzędzia; `lsp-linguist` bez `Bash`, bo `tools` nie zawęża powłoki do komend, a skrypty walidacji uruchamia sesja główna (alternatywa: `Bash` z hookiem `PreToolUse` we frontmatterze dopuszczającym tylko skrypty walidacji, odrzucona jako bardziej złożona przy tym samym wyniku); recenzenci dostają diff od sesji głównej, bo z samymi `Read`, `Grep`, `Glob` nie uruchomią `git diff`; kontrakty uzupełnione o schemat wzbogacania karty i `AGENTS.md`; `docs-steward` sprawdza to, czego nie widzi `check_docs.py`; usunięci własni pomocnicy wyszukiwania na rzecz wbudowanego `Explore`; konkretne aliasy modeli zamiast klas; kryteria dla `android-reviewer`, `docs-steward` i dla czystego diffu; test frontmattera, bo Claude Code po cichu pomija nieznane pola i błędne pliki; zapis wyników w `sources/` zamiast w README; podział na etapy.

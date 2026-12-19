# E-007 · Profesjonalny proces pracy z agentami w Claude Code

**Status:** `draft` · **Priorytet:** następny, przed dalszą implementacją E-006 · **Właściciel:** właściciel produktu i jedyny opiekun repozytorium · **Data rozpoczęcia:** 13 grudnia 2026

> Obowiązują zasady epic → feature → task z [zasady.md](../zasady.md).

## Problem

Do 13 grudnia 2026 praca nad Vocabulario z pomocą AI była **sterowana ręcznie**. Opiekun pracował w VS Code i prowadził modele oraz agentów prompt po prompcie: GitHub Copilot (58 commitów ze współautorstwem na `main`), Cursor Agent (8 commitów) i doraźne sesje czatu. Przydatny kontekst dla AI istnieje, np. [`.github/copilot-instructions.md`](../../../.github/copilot-instructions.md) w Git i dwa lokalne, nieśledzone pliki `.cursor/rules/*.mdc`, ale jest rozproszony, związany z konkretnym narzędziem i ma tylko charakter wskazówek.

Skutki widoczne dziś w repozytorium:

- **Zasady są w głowach albo w prozie.** „Zmiany na produkcji wymagają osobnego polecenia”, „nigdy nie czytaj `.env`”, „każdy klucz `strings.xml` istnieje w 17 lokalizacjach”, „zmiany Androida nie wdrażają się na Railway” są zapisane, ale nic ich nie egzekwuje, gdy pracuje agent.
- **Powtarzalne procedury są tłumaczone od nowa w każdej sesji.** Uruchomienie lokalnego API dla emulatora, dodanie tekstu interfejsu w 17 lokalizacjach, utworzenie lub zamknięcie taska według [zasady.md](../zasady.md) i zbudowanie APK są przepisywane albo wklejane do promptów.
- **Weryfikacja zależy od tego, czy ktoś pamięta, żeby o nią poprosić.** [`scripts/ci_check.py`](../../../scripts/ci_check.py) i kontrole Gradle dla Androida istnieją, ale agent nie musi systematycznie ich uruchamiać i pokazywać dowodów, zanim powie „gotowe”.
- **Review jest jednym przejściem.** Review Copilota w PR to jedyny automatyczny recenzent. Ryzyka dziedzinowe, takie jak dodatkowe wywołania LLM, zapytania N+1, poprawność siatek LSP i inwariant `learnable` ≠ `ready`, wymagają wyspecjalizowanej uwagi.
- **Jedna sesja robi wszystko po kolei.** Rozpoznanie, planowanie, implementacja i review dzielą jeden kontekst, który przy dużych epikach, takich jak E-006, zapełnia się i rozmywa.
- **Historia nie pokazuje, jak praca została wykonana.** Commity pokazują wynik, a nie plan, uruchomione kontrole ani ustalenia z review.

## Rezultat

Od 13 grudnia 2026 Vocabulario jest rozwijane z **Claude Code jako głównym środowiskiem pracy z agentami**, skonfigurowanym w repozytorium zgodnie z aktualnymi oficjalnymi praktykami Claude Code ([referencje](./sources/references-2026-12-13.md)):

1. **Kontekst jako kod.** Zwięzły, wspólny `CLAUDE.md`, reguły przypisane do ścieżek i osobiste ustawienia trzymane poza Git zastępują rozproszone instrukcje dla poszczególnych narzędzi.
2. **Zabezpieczenia, których nie da się zapomnieć.** Uprawnienia i hooki egzekwują nienaruszalne zasady w sposób deterministyczny, zamiast polegać na prozie.
3. **Procedury jako skille.** Powtarzalne, wieloetapowe procedury stają się wersjonowanymi skillami, które można wywołać.
4. **Wyspecjalizowane subagenty.** Rozpoznanie i review dziedzinowe działają w wyspecjalizowanych subagentach z własnym kontekstem i ograniczonymi narzędziami.
5. **Określona pętla dostarczania zmian.** Każda zmiana przechodzi drogę: plan → odizolowana implementacja → weryfikacja z dowodami → review z kilku stron → PR z możliwym do prześledzenia autorstwem.
6. **Integracja i orkiestracja.** Zapisane workflowy wieloagentowe obsługują szeroką, uporządkowaną pracę; serwer MCP projektu dla manifestów LSP i źródeł odmian oraz narzędzia na Claude Agent SDK są zaprojektowane i odłożone, dopóki zmierzona potrzeba ich nie uruchomi (D-016).
7. **Udokumentowany i mierzalny.** Sposób pracy jest opisany w repozytorium, a jego efekt jest mierzony.
8. **Czysta, prawdziwa baza, która taka zostaje.** Przed napisaniem kontekstu repozytorium jest oczyszczone z rozjazdów, martwego kodu i sprzeczności, a cykliczny przegląd stewarda utrzymuje kod, dokumentację i kontekst AI w zgodzie z rzeczywistością.

## Odbiorcy

- **Opiekun**, który przestaje tłumaczyć projekt od nowa i ręcznie sterować każdym krokiem.
- **Przyszli współtwórcy i recenzenci**, którzy od pierwszego dnia dostają z repozytorium te same zasady, narzędzia i kontrole.
- **Jakość produktu**, chroniona przez egzekwowane inwarianty i wyspecjalizowane review.

## Miary sukcesu

Progi są tu proponowane i potwierdzane w [E-007/F-008](./features/F-008-adoption-and-measurement/README.md), zanim epic przejdzie do `ready`.

| Miara | Punkt wyjścia (13 grudnia 2026) | Cel |
|---|---|---|
| Nienaruszalne zasady egzekwowane przez uprawnienia lub hooki, a nie tylko prozą | 0 | Wszystkie zasady wymienione w [F-002](./features/F-002-guardrails-and-hooks/README.md) |
| Powtarzalne procedury dostępne jako skille | 0 | Co najmniej 5 ([F-003](./features/F-003-project-skills/README.md)) |
| Nowe epiki, feature'y i taski przygotowane przez skill specyfikacji i przyjęte po review właściciela | 0 (wszystkie pisane ręcznie) | Każda nowa specyfikacja po tym, jak F-003 ma status `done`; udział wymagających dużych poprawek jest mierzony w F-008 |
| PR-y, których opis zawiera plan, uruchomione kontrole i ich wynik | Niemierzone | 100% PR-ów otwartych po tym, jak F-005 ma status `done` |
| PR-y sprawdzone przed otwarciem przez co najmniej jednego subagenta projektu | 0 | 100% PR-ów z kodem po tym, jak F-004 ma status `done` |
| Błędy CI przy pierwszym pushu spowodowane kontrolami, które można było uruchomić lokalnie | Niemierzone | Mierzone przez 4 tygodnie, potem ustalany jest cel redukcji |
| Otwarte ustalenia audytu (zob. [audyt](./sources/repository-audit-2026-12-13.md)) | Wszystkie sekcje 1–4 | 0 otwartych bez zapisanego powodu (F-009) |
| Ustalenia stewarda na cotygodniowe uruchomienie | Brak stewarda | Spadek po F-009, potem stabilnie na niskim poziomie uzgodnionym w F-008 (F-010) |
| Pliki instrukcji dla poszczególnych narzędzi ze zdublowanymi zasadami | 3 (Copilot w Git, 2 × Cursor tylko lokalnie) | 1 źródło prawdy, pozostałe narzędzia do niego odsyłają |
| Utrzymywane dokumenty Markdown nie po polsku, poza wyjątkami z F-012 | 18 (16 w E-007, 2 inne) | 0 (F-012) |

## Zakres

- Konfiguracja repozytorium dla Claude Code: `CLAUDE.md`, `.claude/rules/`, `.claude/settings.json`, `.claude/skills/`, `.claude/agents/` i hooki; konfiguracja MCP po wznowieniu F-006.
- Przeniesienie istniejących instrukcji Copilota i Cursora do jednego źródła prawdy.
- Proces dostarczania zmian: planowanie, worktree, weryfikacja, review lokalne i w CI, konwencje PR.
- Serwer MCP projektu udostępniający wiedzę o projekcie tylko do odczytu oraz ocena Claude Agent SDK; oba zaprojektowane i `parked`, dopóki nie zajdą ich warunki wznowienia (D-016).
- Porządki w repozytorium i dokumentacji na podstawie [audytu z 13 grudnia 2026](./sources/repository-audit-2026-12-13.md), łącznie z wykrytymi w nim błędami.
- Cykliczny przegląd stewarda dotyczący przejrzystości repozytorium i kontekstu AI.
- Zapisane workflowy wieloagentowe do szerokiej, uporządkowanej pracy.
- Każda możliwość Claude Code oceniona pod kątem realnej potrzeby projektu, co zapisuje [mapa możliwości](./sources/claude-code-capability-map-2026-12-13.md).
- Dokumentacja sposobu pracy i pomiar jego efektu.
- Jeden język dokumentacji, polski, ze wspólnym słownikiem terminów i kontrolą, która go pilnuje (D-019, [F-012](./features/F-012-polish-documentation/README.md)).

## Poza zakresem

- Nowe zachowanie aplikacji. Epiki produktowe zachowują własny zakres. Porządki w [F-009](./features/F-009-repository-cleanup/README.md) usuwają martwy kod i naprawiają tylko błędy wymienione w audycie.
- Zastąpienie OpenAI jako dostawcy LLM używanego przez backend w działaniu. Każda zmiana dostawcy na produkcji wymaga osobnej decyzji kosztowej i produktowej.
- Agenci z prawem zapisu na produkcji (Railway, produkcyjna baza danych, Google Play Console). Operacje produkcyjne nadal wymagają osobnego polecenia, jak stanowi [CONTRIBUTING.md](../../../CONTRIBUTING.md).
- Commitowanie sekretów, ścieżek zależnych od komputera i osobistych ustawień.
- Automatyczne scalanie. Agenci mogą otwierać PR-y; scalenie pozostaje decyzją człowieka.

## Features

| Pełne ID | Feature | Status |
|---|---|---|
| E-007/F-001 | [Fundament repozytorium: kontekst i ustawienia](./features/F-001-repository-foundation/README.md) | `in_progress` |
| E-007/F-002 | [Zabezpieczenia: uprawnienia i hooki](./features/F-002-guardrails-and-hooks/README.md) | `done` |
| E-007/F-003 | [Skille projektu](./features/F-003-project-skills/README.md) | `ready` |
| E-007/F-004 | [Wyspecjalizowane subagenty](./features/F-004-specialised-subagents/README.md) | `in_progress` |
| E-007/F-005 | [Proces dostarczania zmian i review w CI](./features/F-005-delivery-workflow/README.md) | `draft` |
| E-007/F-006 | [Serwer MCP projektu](./features/F-006-project-mcp-server/README.md) | `parked` |
| E-007/F-007 | [Narzędzia deweloperskie na Claude Agent SDK](./features/F-007-agent-sdk-tooling/README.md) | `parked` |
| E-007/F-008 | [Adopcja, dokumentacja i pomiar](./features/F-008-adoption-and-measurement/README.md) | `draft` |
| E-007/F-009 | [Porządki w repozytorium i dokumentacji](./features/F-009-repository-cleanup/README.md) | `in_progress` |
| E-007/F-010 | [Steward repozytorium: cykliczny przegląd przejrzystości i kontekstu](./features/F-010-repository-steward/README.md) | `draft` |
| E-007/F-011 | [Workflowy wieloagentowe](./features/F-011-multi-agent-workflows/README.md) | `draft` |
| E-007/F-012 | [Jeden język dokumentacji: polski](./features/F-012-polish-documentation/README.md) | `in_progress` |

Numery feature'ów nie wyrażają kolejności (zob. [zasady.md](../zasady.md)); kolejność wyznacza plan rolloutu poniżej.

## Plan rolloutu

Epic jest wprowadzany etapami. Każdy etap da się używać samodzielnie i jest sprawdzany na prawdziwej pracy, zanim zacznie się następny.

| Etap | Features | Dowód wartości |
|---|---|---|
| 0 · Czysta baza | F-009 etapy 0–2, F-012 etapy 1–2 | Błędy z audytu są naprawione, CI uruchamia nowe deterministyczne kontrole, ogólna dokumentacja zgadza się z kodem, a każdy utrzymywany dokument jest po polsku. F-009 etapy 3–5 i F-012 etap 3 trwają równolegle z etapami 1–2 (D-005, D-019) |
| 1 · Fundament | F-001, F-002 | Nowa sesja Claude Code zna komendy i inwarianty projektu bez wprowadzenia, a zablokowana akcja (np. odczyt `.env`) jest odrzucana przez konfigurację |
| 2 · Procedury i review | F-003, F-004 | Następny task E-006 korzysta z co najmniej dwóch skilli i z review subagenta przed PR |
| 3 · Pętla dostarczania | F-005 | Następny task E-006 jest dostarczony od początku do końca w tym procesie: plan, worktree, kontrole z dowodami, review, PR |
| 4 · Stała higiena i orkiestracja | F-010, F-011 | Steward działa według harmonogramu, a jego ustalenia są rozpatrywane; workflow `repo-audit` odtwarza audyt z 13 grudnia |
| 5 · Integracja (odłożona) | F-006, F-007 | Zaczyna się dopiero, gdy zajdzie warunek zapisany w każdym z feature'ów (D-016). Wtedy: agent odpowiada na pytanie o LSP lub odmiany przez serwer MCP zamiast czytać pliki, a ocena Agent SDK ma spisaną decyzję |
| 6 · Pomiar | F-008 | Cztery tygodnie danych i krótka retrospektywa w `sources/` |

Prace nad E-006 trwają jako **obciążenie pilotażowe**: jego taski służą do sprawdzenia każdego etapu zamiast sztucznych przykładów.

## Zależności

- **Start:** brak. Epic zmienia narzędzia i dokumentację; F-009 dodatkowo usuwa martwy kod i naprawia błędy wymienione w audycie.
- **Integracja:** [`scripts/ci_check.py`](../../../scripts/ci_check.py) i [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) muszą pozostać jedynym źródłem komend weryfikacyjnych. Skille i hooki je wywołują; nie wymyślają równoległych kontroli.
- **Ograniczenia z innych epików:** inwarianty chronione przez [E-002](../E-002-szybka-nauka/README.md) (etapy nauki, limity importu, brak pętli odpytywania) i [E-005](../E-005-wspolna-tresc-kart/README.md) (wspólna treść kart) są wejściem dla `CLAUDE.md`, zabezpieczeń i subagentów review.

## Decyzje

Zatwierdzone:

- **D-001** Claude Code jest głównym środowiskiem pracy z agentami od 13 grudnia 2026. Inne asystenty nadal mogą być używane, ale czytają to samo źródło prawdy ([F-001](./features/F-001-repository-foundation/README.md)).
- **D-002** Zasady, których nie wolno złamać, są egzekwowane przez uprawnienia lub hooki. `CLAUDE.md` wyjaśnia; konfiguracja egzekwuje.
- **D-003** Agenci nigdy nie dostają prawa zapisu na produkcji i nigdy nie scalają PR-ów.
- **D-004** E-006 jest obciążeniem pilotażowym rolloutu.
- **D-005** F-009 etapy 0–2 (błędy, deterministyczne kontrole, ogólna dokumentacja) są zrobione, zanim powstanie `CLAUDE.md`, żeby kontekst opisywał prawdziwą bazę. F-009 etapy 3–5 trwają równolegle z etapami rolloutu 1–2, a `CLAUDE.md` jest ponownie przeglądany, gdy F-009 ma status `done` ([F-001](./features/F-001-repository-foundation/README.md)).
- **D-006** Przejrzystość repozytorium i kontekst AI są przeglądane stale przez subagenta stewarda (F-010), a nie tylko raz.
- **D-007** Review Claude w CI zastępuje review Copilota; plik instrukcji Copilota odsyła do wspólnego źródła prawdy ([F-005](./features/F-005-delivery-workflow/README.md)).
- **D-008** Jedno poświadczenie w CI obsługuje review PR-ów i stewarda: token OAuth subskrypcji Claude (`CLAUDE_CODE_OAUTH_TOKEN`), który według dokumentacji GitHub Actions działa w planach Pro, Max, Ultra, Team i Enterprise (to repozytorium korzysta z Max). Token jest związany z subskrypcją osoby, która go wygenerowała; pasuje to do repozytorium z jednym opiekunem. Przy większej liczbie opiekunów albo sekrecie współdzielonym między repozytoriami zastępuje go klucz API z miesięcznym limitem. Każde uruchomienie ma ograniczoną liczbę tur i limit czasu.
- **D-009** Serwer MCP projektu udostępnia tylko dane z repozytorium i nie ma dostępu do bazy danych. Joby importu i inne treści bazy mogą zawierać dane użytkowników, więc każde narzędzie bazodanowe wymaga osobnej decyzji z jawną granicą danych ([F-006](./features/F-006-project-mcp-server/README.md)).
- **D-010** Narzędzia na Agent SDK są pisane w Pythonie i korzystają z modułów backendu ([F-007](./features/F-007-agent-sdk-tooling/README.md)).
- **D-011** Konkretne budżety i ceny dostawców są usuwane z dokumentów publicznych; mechanizmy i nazwy zmiennych zostają ([F-009](./features/F-009-repository-cleanup/README.md#decyzje)).
- **D-012** Nieosiągalne ekrany Androida są usuwane ([F-009](./features/F-009-repository-cleanup/README.md#decyzje)).
- **D-013** Tymczasowy tryb `persist_words = false` jest usunięty ([F-009](./features/F-009-repository-cleanup/README.md#decyzje)).
- **D-014** Steward działa jako cotygodniowy cron w GitHub Actions z możliwością ręcznego uruchomienia oraz jako comiesięczne pogłębione uruchomienie w lokalnej sesji właściciela. Ustalenia dotyczące bezpieczeństwa i prywatności nigdy nie trafiają do publicznych issues ani logów ([F-010](./features/F-010-repository-steward/README.md#decyzje)).
- **D-015** Możliwość Claude Code jest przyjmowana tylko wtedy, gdy rozwiązuje nazwany problem w tym repozytorium; [mapa możliwości](./sources/claude-code-capability-map-2026-12-13.md) zapisuje każdą przyjętą, odroczoną i odrzuconą możliwość z powodem.
- **D-016** F-006 i F-007 mają status `parked` zgodnie z D-015: potrzeba nie jest jeszcze udowodniona przy jednym opiekunie, a F-006 zależy od niescalonego kodu E-006. Każdy z tych feature'ów zapisuje warunek wznowienia; projekty zostają zachowane.
- **D-017** Claude pisze specyfikacje (epiki, feature'y, taski) i zgłoszenia błędów przez skille z [F-003](./features/F-003-project-skills/README.md); tylko właściciel ustawia `ready`. Małe błędy żyją w GitHub Issues, większe stają się taskiem lub feature'em w epiku, do którego należą. Błędy istotne dla bezpieczeństwa są zgłaszane prywatnie przez GitHub security advisories, nigdy jako publiczne issues; błąd możliwy do wykorzystania jest naprawiany w prywatnym forku advisory i publikowany razem z wdrożeniem.
- **D-018** Jedno źródło prawdy dla każdego rodzaju pracy: specyfikacje i ich status w `docs/epics/`, błędy i raporty stewarda w GitHub Issues, praca w toku w PR-ach. Tablica GitHub Projects jest automatycznie wypełnianym widokiem na issues i PR-y, a nie drugim rejestrem statusów; tytuły PR-ów zachowują styl conventional commits i zawierają ID taska; przyjęte błędy mają etykietę `accepted`, więc `ready` ma jedno znaczenie ([F-005](./features/F-005-delivery-workflow/README.md#śledzenie-pracy-decyzja-d-018)). Do ponownego rozpatrzenia, gdy dołączy drugi stały współtwórca.
- **D-019** Wszystko, co czyta człowiek, jest po polsku: utrzymywane dokumenty Markdown, kontekst AI (`CLAUDE.md`, reguły, skille, subagenty), szablony, nowe i zmieniane komentarze oraz docstringi w kodzie, opisy commitów i PR-ów oraz komentarze w review. Wszystko, co czyta maszyna lub narzędzie, zostaje bez zmian: identyfikatory, tokeny formalne (statusy, ID, typy commitów), nazwy produktów; wersje językowe tekstów prawnych są poza zakresem. Ta decyzja zastępuje wcześniejszy wybór angielskiego dla E-007; terminy ustala słownik. Do ponownego rozpatrzenia, gdy dołączy drugi stały współtwórca ([F-012](./features/F-012-polish-documentation/README.md)).
- **D-020** Testerzy dostają wyłącznie podpisaną alfę z `build-alpha.ps1`. Skrypt buildu debug dla testerów (`build-apk.ps1`) jest usunięty, a build debug służy tylko do pracy lokalnej. Skill `tester-apk` z [F-003](./features/F-003-project-skills/README.md) używa tej ścieżki ([F-009](./features/F-009-repository-cleanup/README.md#decyzje)).
- **D-021** Praca zatwierdzona w planie jest commitowana, wypychana i zgłaszana jako PR bez pytania właściciela (18 grudnia 2026). „Zatwierdzona” znaczy: gałąź ma typ i ID w nazwie, a najbardziej szczegółowy dokument tego ID w `docs/epics/` ma status `ready` albo `in_progress`, który ustawia tylko właściciel. Warunek sprawdza strażnik powłoki; poza nim push i PR wymagają potwierdzenia, push na `main` jest zablokowany, a scalanie pozostaje decyzją człowieka (D-003). Zasada „nie zaczynaj następnego kroku bez polecenia” zostaje w `AGENTS.md`, bo konfiguracja nie widzi polecenia właściciela ([F-002](./features/F-002-guardrails-and-hooks/README.md)).

Dawne pytania Q-001 do Q-004 rozstrzygają decyzje D-007 do D-010. Żadne pytanie nie blokuje startu rolloutu. Poniższe decyzje są celowo odłożone, każda z właścicielem i pracą, którą blokuje:

| Odłożona decyzja | Właściciel | Blokuje |
|---|---|---|
| Progi sukcesu | [F-008](./features/F-008-adoption-and-measurement/README.md) | Przejście epica do `ready` |
| Limit kosztu jednego uruchomienia workflow | [F-008](./features/F-008-adoption-and-measurement/README.md), razem z [F-011](./features/F-011-multi-agent-workflows/README.md) | Przejście F-011 do `ready` |
| Sandbox i devcontainer | [F-002](./features/F-002-guardrails-and-hooks/README.md) | Pierwsze lokalne uruchomienie bez nadzoru (`/batch`, workflowy) |
| Wznowienie F-006 i F-007 | Warunek w każdym z feature'ów (D-016) | Etap rolloutu 5 |

## Ryzyka

| Ryzyko | Ograniczenie |
|---|---|
| `CLAUDE.md` rozrasta się w drugi zestaw dokumentacji i marnuje kontekst w każdej sesji | Twardy limit rozmiaru i zasada przeglądu w F-001; szczegóły trafiają do skilli i reguł przypisanych do ścieżek |
| Hooki spowalniają każdą edycję albo blokują uprawnioną pracę | Przy edycji tylko szybkie hooki; pełne kontrole na zakończenie albo na żądanie; mierzone w F-008 |
| Zbyt szerokie ustawienia pozwalają agentowi uruchamiać niszczące komendy | Lista zakazów dla produkcji, force-push i sekretów w F-002; przegląd przed `ready` |
| Prompt injection przez serwery MCP albo pobrane treści | Serwer MCP projektu (po wznowieniu) działa tylko do odczytu i udostępnia tylko dane z repozytorium (D-009); serwery zewnętrzne wymagają jawnej zgody |
| Zdublowane zasady rozjeżdżają się między Claude, Copilotem i Cursorem | Jedno źródło prawdy; pozostałe pliki tylko do niego odsyłają (F-001) |
| Koszt review w CI przy każdym PR | Decyzja D-008; review tylko dla PR-ów z kodem i konfiguracją zabezpieczeń; ograniczona liczba tur i limit czasu |
| Porządki kolidują z trwającą pracą nad E-006 | Etapy F-009 to małe PR-y; etap 4 jest uzgadniany z otwartym PR E-006 |
| Steward produkuje szum, którego nikt nie rozpatruje | Przyjęte wyjątki są przenoszone dalej; powtarzające się ustalenia stają się deterministycznymi kontrolami; częstotliwość ustala D-014 |

## Kryteria zamknięcia

Epic ma status `done`, gdy każdy feature ma status `done` albo jest jawnie wyłączony z podanym powodem, miary sukcesu mają zapisane wartości, a retrospektywa z dowodami jest zapisana w [`sources/`](./sources/).

## Źródła

- [Punkt wyjścia pracy z pomocą AI z 13 grudnia 2026](./sources/baseline-2026-12-13.md)
- [Oficjalne materiały Claude Code użyte w tym epiku](./sources/references-2026-12-13.md)
- [Audyt repozytorium z 13 grudnia 2026](./sources/repository-audit-2026-12-13.md)
- [Mapa możliwości Claude Code z 13 grudnia 2026](./sources/claude-code-capability-map-2026-12-13.md)
- [Kontrole F-001 etap a z 18 grudnia 2026](./sources/f-001-kontrole-etap-a-2026-12-18.md)
- [Kontrole F-001 etap b z 18 grudnia 2026](./sources/f-001-kontrole-etap-b-2026-12-18.md)
- [Kontrole F-002 etap a z 18 grudnia 2026](./sources/f-002-kontrole-etap-a-2026-12-18.md)
- [Kontrole F-002 etap b z 18 grudnia 2026](./sources/f-002-kontrole-etap-b-2026-12-18.md)
- [Kontrole F-002 etap c z 18 grudnia 2026](./sources/f-002-kontrole-etap-c-2026-12-18.md)
- [Kontrole F-004 etap a z 19 grudnia 2026](./sources/f-004-kontrole-etap-a-2026-12-19.md)

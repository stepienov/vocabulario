# E-007/F-010 · Steward repozytorium: cykliczny przegląd przejrzystości i kontekstu

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

[Audyt z 13 grudnia 2026](../../sources/repository-audit-2026-12-13.md) pokazał, jak repozytorium się rozjeżdża, gdy nikt tego nie pilnuje: dokumentacja napisana przed implementacją, której potem nikt nie zaktualizował, kod po wycofanych funkcjach, zdublowane funkcje pomocnicze, nieaktualne instrukcje dla agentów. Jednorazowe porządki ([F-009](../F-009-repository-cleanup/README.md)) naprawiają dzisiejszy stan, ale te same siły działają przy każdej zmianie. Praca z agentami to pogarsza: agenci szybko produkują tekst i kod, a każdy nieaktualny fakt w repozytorium staje się błędnym kontekstem dla następnego agenta.

## Rezultat

Osobny subagent **steward repozytorium** przegląda repozytorium według stałego harmonogramu i po dużych zmianach. Szuka rozjazdów, których deterministyczne kontrole nie widzą, zgłasza je z dowodami i proponuje poprawki jako małe PR-y do review przez człowieka. Kontekst AI projektu (`CLAUDE.md`, reguły, skille, agenci, dokumentacja) pozostaje dokładny, zwięzły i zgodny z kodem.

## Dwie warstwy

| Warstwa | Co wyłapuje | Kiedy działa | Właściciel |
|---|---|---|---|
| Deterministyczne kontrole | Zepsute linki i kotwice, niezgodności nagłówka, statusu i indeksu epików, `.env.example` względem `Settings`, `ruff`, kontrole tekstów i lokalizacji, limity rozmiaru dokumentów | Każdy PR w CI | [F-009](../F-009-repository-cleanup/README.md) etap 1 |
| Subagent steward | Rozjazdy znaczeniowe: dokumenty, które błędnie opisują kod, martwy lub nieosiągalny kod, zdublowana logika, sprzeczności między dokumentami, nieaktualne stwierdzenia „dziś”, pozostałości wycofanych funkcji, informacje prywatne, rozdęty lub sprzeczny kontekst AI | Według harmonogramu i na żądanie | Ten feature |

Steward nigdy nie powtarza tego, co już egzekwuje deterministyczna kontrola. Gdy dwa razy znajdzie ten sam rodzaj problemu, proponuje dla niego deterministyczną kontrolę.

## Obowiązki stewarda

1. **Prawdziwość dokumentacji.** Wybierz próbkę ścieżek plików, funkcji, endpointów, ustawień i komend wymienionych w `docs/`, `README.md`, `CONTRIBUTING.md` i instrukcjach dla agentów i sprawdź je względem kodu. Najpierw dokumenty zmienione od poprzedniego uruchomienia i dokumenty podlinkowane z `CLAUDE.md`.
2. **Stan kontekstu AI.** Sprawdź `CLAUDE.md` i `.claude/rules/` pod kątem rozmiaru, sprzeczności, zdublowanych zasad, instrukcji niezgodnych już z kodem i zasad, które powinny być hookami. Sprawdź, czy skille i agenci nadal odwołują się do istniejących skryptów i ścieżek.
3. **Martwy kod i pozostałości.** Znajdź moduły, funkcje, ustawienia, zależności, ekrany i skrypty, do których nic się nie odwołuje; pozostałości feature'ów oznaczonych `cancelled`; pliki generowane bez nagłówka.
4. **Dublowanie i niespójność.** Znajdź logikę zaimplementowaną w kilku miejscach (np. zestawy w backendzie i w Androidzie), sprzeczne wartości w różnych dokumentach (adresy, liczby, limity) i dwa sposoby wykonania tego samego zadania.
5. **Zasady dokumentacji.** Znaczenie statusów z [zasady.md](../../../zasady.md) wymagające oceny (np. `done` bez dowodów), źródła działające jak drugi backlog, dokumenty, które przerosły swój cel.
6. **Spójność śledzenia pracy.** Task `in_progress` bez commitów na gałęzi i bez aktywności w PR przez 14 dni (porzucona praca; task bez PR jest normalny w krokach 2–5 z F-005), scalony PR, którego task nie został zaktualizowany, PR bez ID taska (w tytule albo w „Powiązany task”) lub bez `Fixes #N`, issue błędu bez etykiety albo zalegające w Accepted ([F-005](../F-005-delivery-workflow/README.md#śledzenie-pracy-decyzja-d-018)).
7. **Prywatność.** Dane osobowe, ścieżki zależne od komputera, identyfikatory produkcyjne lub budżety trafiające do publicznych plików.

## Proponowany projekt

- **Definicja agenta:** `.claude/agents/repo-steward.md`. Narzędzia tylko do odczytu (Read, Grep, Glob i Bash ograniczony do komend Git tylko do odczytu i istniejących skryptów kontrolnych). Bez Edit i Write; poprawki powstają w osobnej, zwykłej sesji.
- **Wejście każdego uruchomienia:** diff od poprzedniego uruchomienia, lista dokumentów podlinkowanych z `CLAUDE.md`, poprzednie ustalenia i przyjęte wyjątki, żeby znane ustalenia się nie powtarzały.
- **Stan między uruchomieniami:** runner GitHub Actions startuje pusty, więc stan jest tylko w miejscach, które przetrwają. Ostatnie issue stewarda (znajdowane przez `gh` po etykiecie `steward`) zapisuje SHA commita bazowego i ustalenia z tego uruchomienia. Przyjęte wyjątki są w commitowanym pliku `.claude/steward/exceptions.md`, więc przyjęcie wyjątku jest zmianą po review. Każde uruchomienie odtwarza oba przed startem. Artefakty i cache Actions nie służą do przechowywania stanu, bo wygasają.
- **Wynik:** datowany raport Markdown z ustaleniami (waga, miejsce, dowód, proponowane działanie), zastosowanymi wyjątkami i propozycjami nowych deterministycznych kontroli. Raport jest treścią nowego GitHub issue z etykietą `steward`, które zawiera też SHA commita bazowego dla następnego uruchomienia; poprzednie issue stewarda jest podlinkowane.
- **Poufne ustalenia:** ustalenia dotyczące bezpieczeństwa i prywatności (możliwa podatność, wyciek sekretu lub danych osobowych) nigdy nie pojawiają się w publicznym issue ani w publicznym logu Actions. Uruchomienie według harmonogramu nie wypisuje swojej transkrypcji; publiczny raport podaje tylko, ile ustaleń wstrzymano, i że właściciel powinien uruchomić `/repo-review` lokalnie. Właściciel przegląda je w lokalnej sesji, a prawdziwe zgłasza jako prywatne advisory ([F-003](../F-003-project-skills/README.md#zgłoszenia-błędów)).
- **Częstotliwość:**
  - cotygodniowe uruchomienie według harmonogramu;
  - na żądanie przez skill (`/repo-review`) przed wydaniem albo po dużym scaleniu;
  - właściwe części działają w ramach review przed PR z [F-005](../F-005-delivery-workflow/README.md) dla PR-ów dotykających dokumentacji albo konfiguracji agentów.
- **Mechanizm harmonogramu (decyzja D-014):** workflow GitHub Actions z cotygodniowym cronem i `workflow_dispatch`, uruchamiający Claude Code bez interakcji z uprawnieniami do repozytorium tylko do odczytu i prawem do otwarcia issue. Konfiguracja jest wersjonowana w repozytorium, a logi można sprawdzić. Zadania harmonogramu w chmurze nie są używane: są w fazie research preview, są powiązane z kontem osobistym i niewidoczne w repozytorium.
- **Audyt instrukcji:** każde uruchomienie obejmuje `/doctor prompt-audit` dla `AGENTS.md`, `CLAUDE.md`, reguł i skilli.
- **Pogłębione uruchomienie:** raz w miesiącu właściciel uruchamia workflow `repo-audit` z [F-011](../F-011-multi-agent-workflows/README.md) w lokalnej sesji zamiast cotygodniowej próbki. Obejmuje ono przegląd błędów, który znalazł ustalenie audytu 1.2, więc jego ustalenia trafiają najpierw do właściciela; do publicznego issue stewarda trafia tylko oczyszczone podsumowanie.
- **Proponowana praca:** steward może w raporcie proponować nowe taski albo issues błędów. Nie tworzy ich sam: dokumenty powstają przez skille specyfikacji z [F-003](../F-003-project-skills/README.md) dopiero wtedy, gdy opiekun przyjmie propozycję, więc backlog nie rośnie sam.
- **Dalsze kroki:** opiekun rozpatruje issue; przyjęte ustalenia są poprawiane w małych PR-ach, które przechodzą zwykłą pętlę dostarczania. W pierwszej wersji steward sam nie otwiera PR-ów zmieniających kod.
- **Zabezpieczenia:** bez dostępu do produkcji, bez sekretów, bez scalania. Cotygodniowe uruchomienie na modelu średniej wielkości z około 30 turami i limitem czasu 20 minut; comiesięczne pogłębione uruchomienie na największym modelu. Poświadczenie jest współdzielone z F-005 (decyzja D-008).

## Związek z innymi feature'ami

- [F-004](../F-004-specialised-subagents/README.md) `docs-steward` sprawdza dokumenty jednego PR względem zasad. Steward repozytorium przegląda całe repozytorium w czasie. Oba korzystają z tych samych zasad dokumentacji; nie są łączone, bo różnią się wejściem i częstotliwością.
- [F-008](../F-008-adoption-and-measurement/README.md) używa raportów stewarda jako jednej z miar: liczba ustaleń na uruchomienie powinna spaść po F-009 i pozostać niska.

## Zakres

- Agent steward, skill `/repo-review`, uruchomienie według harmonogramu, format raportu i procedura rozpatrywania ustaleń.
- Pierwsze uruchomienie bazowe po tym, jak F-009 ma status `done`.

## Poza zakresem

- Samodzielne zmiany kodu albo PR-y z uruchomienia według harmonogramu.
- Testy penetracyjne i skanowanie podatności zależności (obejmują je narzędzia GitHub, a nie ten agent).

## Kryteria akceptacji

1. Steward działa według harmonogramu bez uruchamiania przez człowieka i tworzy raport oraz issue.
2. Na podstawionej gałęzi z nieaktualnym odwołaniem w dokumencie, funkcją, do której nic się nie odwołuje, zdublowaną stałą i sprzecznym adresem steward zgłasza wszystkie cztery z miejscami wystąpienia.
3. Ustalenie przyjęte jako wyjątek w `.claude/steward/exceptions.md` nie jest zgłaszane ponownie w następnym uruchomieniu według harmonogramu, które startuje na nowym runnerze.
4. Uruchomienie mieści się w uzgodnionym limicie tur i kosztu i nie ma prawa zapisu do zawartości repozytorium.
5. Na podstawionej gałęzi z fałszywym sekretem uruchomienie według harmonogramu wstrzymuje ustalenie: publiczne issue pokazuje tylko ich liczbę, a log Actions nie zawiera ustalenia.
6. Po czterech cotygodniowych uruchomieniach co najmniej jeden powtarzający się rodzaj ustaleń został zamieniony na deterministyczną kontrolę.

## Weryfikacja

Testy na podstawionych gałęziach dla kryteriów 2 i 5; linki do pierwszych czterech raportów i issues; koszt każdego uruchomienia zapisany w tym README.

## Decyzje

| ID | Decyzja |
|---|---|
| D-014 | Cotygodniowy cron w GitHub Actions (poniedziałek rano) plus ręczne uruchomienie i uruchomienie po zamknięciu każdego epica; limity jak w punkcie o zabezpieczeniach; comiesięczne pogłębione uruchomienie z `repo-audit` w lokalnej sesji właściciela, bo może ujawnić ustalenia dotyczące bezpieczeństwa |

## Zależności

- **Start:** [F-009](../F-009-repository-cleanup/README.md) etap 1 (deterministyczne kontrole) i [F-001](../F-001-repository-foundation/README.md) (`CLAUDE.md` do sprawdzania).
- **Integracja:** [F-004](../F-004-specialised-subagents/README.md) (konwencje agentów), [F-005](../F-005-delivery-workflow/README.md) (poświadczenie CI, decyzja D-008), [F-011](../F-011-multi-agent-workflows/README.md) (workflow `repo-audit`).

# E-006/F-001 · Koniec płatnych zapytań o odmianę bez wyniku

**Status:** `done` · **Epic:** [E-006](../../README.md).

## Cel

Nie płacić za osobne wywołanie odmiany dla rzeczowników i przymiotników ani dla chińskich i wietnamskich czasowników. Brak takiej odmiany nie blokuje pełnego przygotowania karty, jeśli pozostała treść jest gotowa. Zwykłe znaczenia i przykłady pozostają bez zmian.

To **tymczasowe wyłączenie** odmiany rzeczowników i przymiotników: docelowo zapewni ją [E-006/F-006](../F-006-odmiany-wszystkich-czesci-mowy/README.md). F-001 nie dodaje darmowych źródeł ani nie zmienia widoku karty; wyświetlanie jest zakresem [E-006/F-007](../F-007-odmiany-w-androidzie/README.md).

Skutek dla chińskich i wietnamskich czasowników: bez wygenerowanej koniugacji nie powstanie obecna tabela odmiany. Zwykłe przykłady zdań nadal są przygotowywane. F-001 nie wprowadza w jej miejsce nowej sekcji.

## Task

| Pełne ID | Zakres | Status |
|---|---|---|
| E-006/F-001/T-001 | [Wyłączenie zbędnych zapytań o odmianę](./tasks/T-001-wylaczenie-zbednych-zapytan.md) | `done` |

## Zakres i kryteria akceptacji

1. Dla znanego POS `noun`/`adj` w 16 językach oraz `verb` w `zh`/`vi` brak wywołania `inflection`, również przy ponawianiu brakujących części.
2. Karta z tych grup może osiągnąć `ready`, gdy ma wymagane znaczenia, przykłady, powiązania i podobne słowa. Same znaczenia bez przykładów nie pozwalają na naukę; brak pozostałych wymaganych części nadal blokuje `ready` i zapis pełnego wpisu.
3. Dla czasownika w pozostałych 14 kodach L2 odmiana i obsługa jej błędów pozostają dostępne. Frazy i konstrukcje zachowują dotychczasowe zasady; nie zakładamy, że każda fraza jest czasownikiem.
4. Zmiana lemma/POS podczas przygotowania nie przypisuje odmiany innej tożsamości ani nie pozostawia oznaczenia „nie dotyczy” na czasowniku wymagającym odmiany. Szczegóły współbieżności i ograniczenia oszczędności opisuje task.
5. Testy z fałszywym LLM, w tym testy gotowości i ponowień, potwierdzają powyższe. Nie uruchamiamy płatnych wywołań dla testów. Dokładne przypadki i środowisko: task.

## Zależności i granice

- **Rozpoczęcie:** bez zależności od innych features. Implementacja wymaga osobnego zlecenia.
- **Integracja i odbiór:** zachować [E-002/F-004](../../../E-002-szybka-nauka/features/F-004-karty/README.md) (etapy nauki, brak pętli) oraz [E-002/F-005](../../../E-002-szybka-nauka/features/F-005-import/README.md) (limity i kolejka importu); pełna treść pozostaje wspólna zgodnie z [E-005/F-001](../../../E-005-wspolna-tresc-kart/features/F-001-wspolna-tresc/README.md).
- **Poza zakresem:** nowe odmiany, darmowe źródła, zmiany Androida, przenoszenie ani uzupełnianie obecnych kart testowych. Jednorazowy reset obecnej bazy to odrębna decyzja wydaniowa [epiku](../../README.md#decyzje), nie część taska.

## Weryfikacja i decyzje

Zakres produktu opisany powyżej nie wymaga dalszej decyzji. Kolejność testów, scenariusze awarii, dane i wyniki odbioru są w tasku. `done` oznacza wykonanie i weryfikację lokalnego drzewa, **nie deploy**.

**Dowody ukończenia:** [wynik F-001/T-001](./tasks/T-001-wylaczenie-zbednych-zapytan.md#zależności-i-odbiór). Pozostaje późniejsza integracja nowych odmian w F-006; ten feature nie zmieniał Androida ani istniejących danych.

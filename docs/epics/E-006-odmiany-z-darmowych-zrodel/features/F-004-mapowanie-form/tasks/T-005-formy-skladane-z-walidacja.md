# E-006/F-004/T-005 · Formy składane regułą z walidacją i awaryjnym AI

**Status:** `blocked` — czeka na wynik i zatwierdzony zakres [T-004](./T-004-analiza-form-skladanych.md) · **Priorytet:** przed weryfikacją kosztów F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Backend sam tworzy brakujące formy, które T-004 zakwalifikował do klas A–D. Każda forma z reguły przechodzi walidację. Gdy reguła nie może dać pewnego wyniku, pole zostaje brakiem i trafia do AI tak jak dziś. Reguły mają obniżyć liczbę pól w `inflection_gaps` bez utraty jakości dla rzadkich i nieregularnych słów.

## Zakres zatwierdzony po T-004

_Uzupełnia T-004: lista identyfikatorów reguł, języków i kolejność wdrożenia. Bez tej listy taska nie zaczynamy._

## Kontrakt

1. **Miejsce w przebiegu.** Reguły działają po mapowaniu źródła, a przed liczeniem braków w `_fetch_checked_inflection` (`backend/app/lsp/enrichment.py`).
   - Kolejność: formy ze źródła → formy z reguł → poprzednie odpowiedzi AI → kontrola braków → `inflection_gaps` tylko dla pozostałych pól.
   - Formy z reguł trafiają do promptu jako `known`, tak jak formy ze źródła.
2. **Pierwszeństwo.** Forma ze źródła nigdy nie jest nadpisywana przez regułę.
   - Jeśli źródło i reguła dają różne teksty dla tego samego slotu, wygrywa źródło.
   - Różnica jest logowana jako `rule_mismatch`, z identyfikatorem reguły i językiem, ale bez lematu.
3. **Walidacja wejścia.** Reguła daje wynik tylko wtedy, gdy:
   - wszystkie formy wejściowe są poświadczone w indeksie dla tego leksemu i tej części mowy;
   - każde wejście ma dokładnie jeden tekst, bez konfliktu w mapperze;
   - leksem nie jest oznaczony jako defektywny ani nie ma wariantu wykluczonego przez siatkę;
   - źródło nie zwróciło błędu.

   W każdym innym przypadku reguła odmawia. Pole pozostaje brakiem, a odmowa jest liczona w telemetrii z powodem.
4. **Walidacja wyniku.** Wynik jest:
   - niepusty i jednoliniowy, bez placeholderów;
   - w tym samym piśmie co lemat;
   - zgodny z wzorcem reguły, np. zaczyna się od właściwej formy posiłkowego;
   - przypisany tylko do slotów, do których reguła się stosuje według `slot_applicability`.

   Wynik niezgodny z tymi warunkami jest odrzucany jako odmowa reguły, nie jako forma.
5. **Klasa C — posiłkowy zależny od leksemu:**
   - posiłkowy z danych zakwalifikowanych w T-004, jeśli istnieją;
   - w przeciwnym razie jedno wąskie pytanie do AI o posiłkowy, z dozwolonym zbiorem odpowiedzi, np. `avoir|être|both`;
   - odpowiedź spoza zbioru, `both`, błąd albo brak odpowiedzi oznacza, że wszystkie zależne sloty wracają do zwykłego `inflection_gaps`;
   - pytanie o posiłkowy i `inflection_gaps` nie mogą razem kosztować więcej niż samo `inflection_gaps` przed tym taskiem. Jeśli mogą, w klasie C zostaje dzisiejszy przebieg.
6. **Pochodzenie.**
   - Pola z reguły mają `provenance = {"source": "rule", "rule": "<id>", "inputs": [...]}`, gdzie `inputs` to klucze slotów i źródła form wejściowych.
   - Atrybucja F-008 obejmuje źródła tych form wejściowych.
   - Posiłkowy ustalony przez AI jest zapisany w `provenance` jako `aux_source: "ai"`.
7. **Telemetria.**
   - `check` w karcie i `icheck.log_outcome` dostają liczniki `rule_forms` i `rule_refusals`.
   - `llm_usage` dostaje osobny cel dla pytania o posiłkowy, np. `inflection_aux`.
8. **Deterministyczność.** Te same dane indeksu dają te same formy niezależnie od użytkownika, zgodnie z zasadą wspólnych kart. Reguły nie zależą od ustawień profilu poza parą języków.
9. **Włączanie.**
   - Reguła działa tylko wtedy, gdy jej identyfikator jest na liście zatwierdzonych reguł w kodzie, a język jest w `INFLECTION_CHECK_LANGS`.
   - Reguła trafia na listę dopiero po walidacji wsadowej z punktu 10.
   - Wyłączenie reguły to usunięcie jej z listy. Nie dodajemy nowej zmiennej środowiskowej bez uzasadnienia w tym tasku.
10. **Walidacja wsadowa przed włączeniem reguły.**
    - Skrypt offline na pełnym lokalnym indeksie, ze skryptem i raportem w `.local/`, obejmuje próbkę z T-004 i co najmniej 2000 czasowników na język.
    - **Zgodność:** tam, gdzie źródło ma formę dla tego samego slotu, wynik reguły musi się z nią zgadzać. Próg to ≥ 99,5% zgodności; każdy rozjazd jest przejrzany i opisany.
    - **Przegląd właściciela:** właściciel przegląda losową próbkę 30 form na regułę.
    - Reguła poniżej progu albo z nieprzejrzanymi rozjazdami nie trafia na listę zatwierdzonych.
11. **Bez zmian:**
    - `learnable` ≠ `ready`;
    - `content_is_complete`, zapis `lexical_entries` i gotowość karty działają jak dotąd;
    - przy pustym `INFLECTION_CHECK_LANGS` przebieg jest identyczny jak przed taskiem.

**Poza zakresem:**
- nowe źródła bez kwalifikacji T-004;
- UI, które robi F-007;
- części mowy poza zakresem F-006;
- włączenie na becie lub produkcji, które wymaga F-008 i decyzji właściciela.

## Kryteria akceptacji

1. **Testy jednostkowe każdej reguły:** regularny, nieregularny i rzadki przypadek; każdy warunek odmowy; konflikt ze źródłem (wygrywa źródło, `rule_mismatch`); walidacja wyniku.
2. **Testy przebiegu `_fetch_checked_inflection`:**
   - pola z reguł nie trafiają do `requested` dla AI;
   - przy odmowie reguły pole trafia do `inflection_gaps`;
   - błąd lub nieprawidłowa odpowiedź pytania o posiłkowy daje dzisiejszy przebieg;
   - pusta flaga nie zmienia zachowania.
3. **Testy klasy C:** odpowiedź spoza zbioru, `both`, wyjątek LLM i limit kosztu.
4. **Raport walidacji wsadowej** z punktu 10 dla każdej zatwierdzonej reguły jest dołączony do dowodów, a właściciel przejrzał próbki.
5. **Pełne `python scripts\ci_check.py`** z PostgreSQL i `REQUIRE_PG_TESTS=1` przechodzi.
6. **Staging** (okno testowe według runbooka [T-003](./T-003-indeks-na-stagingu-railway.md#runbook)):
   - powtórzony smoke test B7 na tych samych 8 czasownikach oraz co najmniej 10 rzadkich lub nieregularnych z T-004;
   - zapisano formy ze źródła, z reguł i od AI, odmowy, koszt karty i koszt `inflection_gaps` w porównaniu z T-003/B7;
   - po teście `railway down`.

## Zależności

- **Twarda:** wynik i zatwierdzony zakres [T-004](./T-004-analiza-form-skladanych.md).
- Mapper [T-002](./T-002-formy-wszystkich-jezykow.md), indeks na stagingu [T-003](./T-003-indeks-na-stagingu-railway.md), kontrola braków [F-005/T-001](../../F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md).
- Porównanie kosztów w weryfikacji [F-005](../../F-005-kontrola-i-uzupelnianie/README.md) robimy po tym tasku.

# E-006/F-004/T-005 · Formy składane regułą z walidacją i awaryjnym AI

**Status:** `blocked` — zakres zaproponowany przez [T-004](./T-004-analiza-form-skladanych.md); czeka na zatwierdzenie właściciela i decyzje 1–5 · **Priorytet:** przed weryfikacją kosztów F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Backend sam tworzy brakujące formy, które T-004 zakwalifikował do klas A–D. Każda forma z reguły przechodzi walidację. Gdy reguła nie może dać pewnego wyniku, pole zostaje brakiem i trafia do AI tak jak dziś. Reguły mają obniżyć liczbę pól w `inflection_gaps` bez utraty jakości dla rzadkich i nieregularnych słów.

## Zakres zatwierdzony po T-004

**Status zakresu:** propozycja z [analizy T-004](../../../sources/formy-skladane-2026-11-30.md) z 30 XI 2026. Taska nie zaczynamy, dopóki właściciel nie zatwierdzi zakresu i nie podejmie decyzji 1–5 z raportu. Specyfikacje reguł, przykłady i odsetki odmów są w raporcie.

**Etap 1 — naprawy mappera (klasa D).** Wchodzą w `backend/app/services/inflection_mapping.py` i wybór wartości w `_fetch_checked_inflection`, a nie w moduł reguł. Formy pochodzą ze źródła, więc `provenance` zostaje źródłowe.

| Id | Język | Zmiana |
|---|---|---|
| `es.map_imperfecto_subjuntivo` | es | Mapuje `SBJV;PST;LGSPEC1` (forma *-ra*) na `imperfecto_subjuntivo`; decyzja 1. |
| `es.map_futuro_subjuntivo` | es | Mapuje `SBJV;FUT` na `futuro_subjuntivo`. |
| `es.voseo_filter` | es | W polu tú odrzuca wariant *vos* według wzoru z raportu. Porównanie akcentów nie może usuwać tyldy z *ñ*. |
| `en.constructions` | en | Konstrukcje dla pól, o które pyta kontrola braków. Stosowalność wynika z pól karty, a nie z cech, których `_fetch_checked_inflection` nie przekazuje. *be* odmawia. |
| `pl.map_praet_agl` | pl | Tagi `praet…:agl` / `:nagl` (*mógł*/*mogł-*). |
| `pl.map_pant`, `pl.map_pcon` | pl | `imieslow_przeszly` = `pant`, `imieslow_przyszly` = `pcon`. |
| `pl.aspect_absent` | pl | Pola nieobecne według aspektu; zob. punkt 12 kontraktu. |
| `de.imperativ_du_variant` | de | Para *X*/*Xe* → forma krótka; decyzja 4. Pozostałe warianty odmawiają. |
| `it.variant_filter` | it | Odrzuca apokopy (*-o*, *-no*) i enklityki; participio presente nie trafia do gerundio. |
| `ja.masu_persons` | ja | Slot `masu` kopiowany do 6 pól osobowych. |

**Etap 1 — reguły A/B** (moduł reguł, `provenance.source = "rule"`):

| Id | Język | Wynik |
|---|---|---|
| `es.haber_compound` | es | 24 pola złożone |
| `en.conditional_would` | en | `conditionals`; decyzja 2 |
| `pl.past_person` | pl | 8 pól czasu przeszłego 1./2. os. |
| `pl.conditional` | pl | 13 pól trybu przypuszczającego |
| `pl.future_imperfective` | pl | 9 pól; decyzja 3 i zmiana `paradigm_rules` pl pkt 4 |
| `de.futur_i` | de | 6 pól |
| `fr.gerondif` | fr | 1 pole |
| `ja.imperative` | ja | 1 pole |

**Etap 2 — klasa C:** `fr.compound_aux` z zamkniętą, przejrzaną listą *être* i decyzją 5. Wchodzi po etapie 1 i własnej walidacji wsadowej z punktu 10.

**Nie wchodzi do T-005:**
- DE i IT czasy złożone zostają przy AI, bez wąskiego pytania o posiłkowy. Punkt 5 kontraktu dotyczy tylko ewentualnego osobnego taska.
- Źródła dla JA, EN, DE i FR (czasowniki bez paradygmatu, czasowniki mocne, nieregularne participe passé) wymagają osobnych tasków kwalifikacji.
- Formy analityczne przymiotników należą do F-006.

**Kolejność:**
1. Naprawy D wraz z testami.
2. Reguły A/B język po języku: es, pl, en, fr, de, ja; każda po walidacji wsadowej.
3. `fr.compound_aux`.
4. Staging według kryterium 6.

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
5. **Klasa C — posiłkowy zależny od leksemu.** Zatwierdzony zakres używa tylko listy *être*. Pytanie do AI opisane niżej obowiązuje tylko wtedy, gdy wróci jako osobny task:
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
12. **Pola nieobecne z reguły.**
    - Reguła może oznaczyć pole jako nieobecne dla leksemu, np. pl czas teraźniejszy czasownika dokonanego, tylko przy jednoznacznym aspekcie ze źródła.
    - Takie pole nie trafia do `inflection_gaps` i ma `provenance` reguły.
    - Jeśli źródło ma formę dla pola oznaczonego jako nieobecne, reguła odmawia.
13. **Stałe tablice posiłkowych** (*haber*, *werden*, *być*, *avoir/être*) mają test porównujący je z paradygmatem posiłkowego w indeksie. Znane rozjazdy są opisane w teście, np. *ha*/*hay*.
14. **Reguły bez formy referencyjnej w źródle** (pl 1./2. os., es i en złożone) przechodzą próg zgodności z punktu 10 na polach, które źródło ma. Pozostałe pola sprawdza przegląd właściciela; opcjonalnie porównanie z wcześniejszymi odpowiedziami AI z kart.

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

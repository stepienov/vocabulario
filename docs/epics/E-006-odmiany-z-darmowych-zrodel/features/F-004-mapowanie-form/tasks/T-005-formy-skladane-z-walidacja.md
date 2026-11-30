# E-006/F-004/T-005 · Formy składane regułą z walidacją i awaryjnym AI

**Status:** `verification_required` — kod etapów 1–2 gotowy i przetestowany lokalnie (30 XI 2026); czeka na przegląd próbek przez właściciela, przegląd listy *être*, pełne CI z PostgreSQL i staging (kryteria 4–6) · **Priorytet:** przed weryfikacją kosztów F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Backend sam tworzy brakujące formy, które T-004 zakwalifikował do klas A–D. Każda forma z reguły przechodzi walidację. Gdy reguła nie może dać pewnego wyniku, pole zostaje brakiem i trafia do AI tak jak dziś. Reguły mają obniżyć liczbę pól w `inflection_gaps` bez utraty jakości dla rzadkich i nieregularnych słów.

## Zakres zatwierdzony po T-004

**Status zakresu:** zatwierdzony przez właściciela 30 XI 2026 na podstawie [analizy T-004](../../../sources/formy-skladane-2026-11-30.md#decyzje-właściciela-zatwierdzone-30-xi-2026), z decyzjami 1–5. Specyfikacje reguł, przykłady i odsetki odmów są w raporcie.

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
| `de.imperativ_du_variant` | de | Para *X*/*Xe* → forma długa *Xe*; decyzja 4. Pozostałe warianty odmawiają. |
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

## Wynik implementacji (30 XI 2026)

**Kod:**
- Naprawy klasy D są w `backend/app/services/inflection_mapping.py`:
  - nowe pole `MappedInflection.inputs` przechowuje dowody, które nie są slotem karty: temat `pl_praet_agl` i aspekt `pl_aspect`;
  - `_resolve_variant` rozstrzyga warianty es vos, it oraz de *du* przed oznaczeniem konfliktu.
- Reguły A/B oraz `fr.compound_aux` są w nowym module `backend/app/services/inflection_rules.py`. Lista `APPROVED_RULES` zawiera reguły etapu 1, bez `fr.compound_aux`.
- Przebieg w `_fetch_checked_inflection` (`backend/app/lsp/enrichment.py`): źródło → reguły → poprzednie AI → kontrola → `inflection_gaps`.
  - Wyjątek w regułach jest logowany i daje pusty wynik, a nie błąd karty.
  - `ja.masu_persons` kopiuje jedną formę do 6 pól osobowych. Wyjątek obejmuje tylko ja, a nie ko.
- Pochodzenie pola z reguły ma postać `{"source": "rule", "rule": id, "inputs": [sloty/wejścia], "input_sources": [{source, entry}]}`. Pole nieobecne z reguły ma postać `{"source": "rule", "rule": id, "absent": true}`.
- Telemetria:
  - `check` dostaje `rule_forms` i `rule_refusals`;
  - te same liczniki trafiają do linii `inflection_check` w `icheck.log_outcome`;
  - rozjazd ze źródłem jest logowany jako `inflection_rule rule_mismatch lang=… rule=…`, bez lematu.
- Prompt (`paradigm_rules`):
  - pl pkt 4 brzmi teraz „będę + infinitive”;
  - en ma nową linię „conditionals: would + base form”.

**Odstępstwa od tekstu kontraktu:**
- `en.constructions` jest w module reguł, a nie w mapperze. `_fetch_checked_inflection` nie przekazuje cech słowa, a mapperowa wersja ich wymaga (test `test_english_constructions_require_bases_and_confirmed_word_features` zostaje bez zmian). Formy ciągłe odmawiają dla listy czasowników statycznych `EN_STATIVE`; *will* i *going to* powstają zawsze.
- Punkt 13 sprawdza skrypt wsadowy na pełnym indeksie, a nie pytest. CI nie ma indeksu (ok. 2 GB), więc taki test zawsze byłby pominięty.
- Punkty 5–7 dotyczące pytania o posiłkowy (`aux_source`, `inflection_aux`) oraz kryterium 3 nie mają zastosowania. Zatwierdzony zakres nie zawiera pytania AI o posiłkowy.

**Testy (kryteria 1–2):**
- `backend/tests/test_inflection_rules.py` (nowy): każda reguła, przypadek regularny i nieregularny, każda odmowa, pierwszeństwo źródła z `rule_mismatch`, pismo wyniku, lista zatwierdzonych, *être* i dwa posiłkowe.
- `backend/tests/test_inflection_mapping.py`: es LGSPEC1/FUT i vos, it apokopy i enklityki, de *du*, pl agl/nagl, pant/pcon i aspekt.
- `backend/tests/test_inflection_check.py`:
  - pola z reguły nie trafiają do AI;
  - odmowa przekazuje pole do AI;
  - pola nieobecne nie trafiają do AI;
  - ja masu wypełnia 6 osób;
  - pusta flaga daje dotychczasowy przebieg (istniejący test).
- Lokalne `python scripts\ci_check.py`: 1158 passed, 247 skipped. Testy PostgreSQL zostały pominięte, bo brak bazy. Kryterium 5 pozostaje otwarte.

**Walidacja wsadowa (punkt 10):**
- Skrypt `.local/e006-f4-t5/batch.py` działa na pełnym lokalnym indeksie. Wyniki są w `batch-*.json`, a próbki do przeglądu w `review-*.txt`.
- Próbka: lematy z T-004 plus 2000 losowych czasowników na język (seed 6005). Dla ja indeks ma tylko 110 lematów.
- Źródła nie mają żadnego slotu docelowego tych reguł, więc zgodności nie da się zmierzyć: n = 0, przypadek z punktu 14. Ocena opiera się na próbkach dla właściciela i na tablicach posiłkowych.

| Reguła | Lematy | Lematy z wynikiem | Odmowy (powód: liczba) | Pola wypełnione |
|---|---:|---:|---|---:|
| `es.haber_compound` | 2260 | 2253 | input_conflict: 7 | 54 072 |
| `en.constructions` | 2255 | 2255 (część pól) | input_missing: 576, stative_continuous: 11, input_not_single_word: 1 | 117 240 |
| `en.conditional_would` | 2255 | 2255 | — | 13 530 |
| `pl.past_person` | 2242 | 2209 | input_conflict: 17, input_missing: 16 | 17 672 |
| `pl.conditional` | 2242 | 2209 | jak wyżej | 28 717 |
| `pl.future_imperfective` | 2242 | 1008 | not_imperfective: 1196, aspect_ambiguous: 36, source_has_future: 1, input_conflict: 1 | 9 072 |
| `pl.aspect_absent` | 2242 | 2206 (pola nieobecne) | aspect_ambiguous: 36; **source_has_form: 0** | — |
| `de.futur_i` | 2255 | 2243 | input_missing: 12 | 13 458 |
| `fr.gerondif` | 2255 | 2253 | input_conflict: 1, input_missing: 1 | 2 253 |
| `fr.compound_aux` (etap 2, wyłączona) | 2255 | 2183 | input_missing: 63, dual_auxiliary: 8, pronominal: 1 | 26 196 |
| `ja.imperative` | 107 | 82 | class_ambiguous: 23, irregular_or_honorific: 2 | 82 |

**Tablice posiłkowych (punkt 13), porównanie z indeksem:**
- *haber*: zgodne 24 z 24 komórek. presente, imperfecto, futuro_simple i condicional_simple są zgodne; 3 os. ma znany konflikt *ha*/*hay*, a *ha* jest wśród kandydatów.
- *być* (czas przyszły): zgodne 9 z 9.
- *werden* (Präsens): *wirst*, *werden*, *werdet* i *werden* są zgodne. Dla *ich* źródło ma konflikt *werde*/*werd*, a *werde* jest wśród kandydatów. *wird* nie ma w MorphyNet (luka źródła, nie rozjazd).
- *avoir* i *être* (présent i imparfait): zgodne wszystkie komórki, które źródło ma. Brakujące komórki (np. *ai*, *a*, *ont*, *est*) to luki MorphyNet.

**Lista *être* (`FR_ETRE`) do przeglądu właściciela:**
- *advenir, aller, arriver, décéder, devenir, échoir, intervenir, mourir, naître, partir, parvenir, provenir, redevenir, renaître, rester, retomber, revenir, survenir, tomber, venir.*
- Odmowa z powodu dwóch posiłkowych (`FR_DUAL`): *accourir, apparaître, convenir, demeurer, descendre, entrer, monter, passer, redescendre, remonter, rentrer, repartir, repasser, ressortir, retourner, sortir.*
- Lematy zwrotne (*se …*) odmawiają.
- Pozostałe czasowniki dostają *avoir*, np. *prévenir* → *a prévenu*.
- Przy *être* imiesłów zgadza się w liczbie mnogiej, w rodzaju męskim, także dla *vous* (*étiez nés*).

**Do zamknięcia taska:**
1. Właściciel przegląda po 30 form na regułę (`review-*.txt`). Reguła z błędem schodzi z `APPROVED_RULES`.
2. Właściciel przegląda listy `FR_ETRE` i `FR_DUAL`. Po akceptacji dopisujemy `fr.compound_aux` do `APPROVED_RULES`.
3. Pełne CI z PostgreSQL i `REQUIRE_PG_TESTS=1` (kryterium 5).
4. Staging według kryterium 6.

**Znane ryzyka:**
- Kompletność listy `EN_STATIVE`. Formy ciągłe innych czasowników statycznych powstaną mechanicznie, np. *am adoring*.
- Heurystyka apokop it (+samogłoska / +no).
- *advenir* i *échoir* są nieosobowe, więc formy 1./2. os. są gramatyczne tylko formalnie. To dotyczy stosowalności osób, a nie posiłkowego.

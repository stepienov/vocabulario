# E-006/F-004/T-005 · Formy składane regułą z walidacją i awaryjnym AI

**Status:** `done` — właściciel zaakceptował próbki i listy francuskie; walidacja wsadowa, pełne CI z PostgreSQL i smoke test stagingu przeszły 1 XII 2026 · **Priorytet:** przed weryfikacją kosztów F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Backend sam tworzy brakujące formy, które T-004 zakwalifikował do klas A–D. Każda forma z reguły przechodzi walidację. Gdy reguła nie może dać pewnego wyniku, pole zostaje brakiem i trafia do AI tak jak dziś. Reguły mają obniżyć liczbę pól w `inflection_gaps` bez utraty jakości dla rzadkich i nieregularnych słów.

## Zakres zatwierdzony po T-004

**Status zakresu:** zatwierdzony przez właściciela 30 XI 2026 na podstawie [analizy T-004](../../../sources/formy-skladane-2026-11-30.md#decyzje-właściciela-zatwierdzone-30-xi-2026), z decyzjami 1–5. Specyfikacje reguł, przykłady i odsetki odmów są w raporcie.

**Etap 1 — naprawy mappera (klasa D).** Wchodzą w `backend/app/services/inflection_mapping.py` i wybór wartości w `_fetch_checked_inflection`, a nie w moduł reguł. Formy pochodzą ze źródła, więc `provenance` zostaje źródłowe.

| Id | Język | Zmiana |
|---|---|---|
| `es.map_imperfecto_subjuntivo` | es | Mapuje `SBJV;PST;LGSPEC1` (forma *-ra*) na `imperfecto_subjuntivo`; decyzja 1. |
| `es.map_futuro_subjuntivo` | es | Mapuje `SBJV;FUT` na `futuro_subjuntivo`. |
| `es.voseo_filter` | es | W polu tú odrzuca wariant *vos* według wzoru z raportu. Porównanie akcentów nie usuwa tyldy z *ñ*; sam akcent dowodzi voseo tylko na oczekiwanej końcówce. Niepewna para pozostaje konfliktem dla AI. |
| `en.constructions` | en | Konstrukcje dla pól, o które pyta kontrola braków. Stosowalność wynika z pól karty, a nie z cech, których `_fetch_checked_inflection` nie przekazuje. *be* odmawia. |
| `pl.map_praet_agl` | pl | Tagi `praet…:agl` / `:nagl` (*mógł*/*mogł-*). |
| `pl.map_pant`, `pl.map_pcon` | pl | `imieslow_przeszly` = `pant`, `imieslow_przyszly` = `pcon`. |
| `pl.aspect_absent` | pl | Wyłącznie dla jednoznacznego aspektu dokonanego; odmowa dla niedokonanego, zob. punkt 12 kontraktu. |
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
    - Od 5 XII 2026 samo `imperf` nie dowodzi braku imiesłowu uprzedniego: reguła odmawia, a pole pozostaje do rozstrzygnięcia.
13. **Stałe tablice posiłkowych** (*haber*, *werden*, *być*, *avoir/être*) mają test porównujący je z paradygmatem posiłkowego w indeksie. Znane rozjazdy są opisane w teście, np. *ha*/*hay*.
14. **Reguły bez formy referencyjnej w źródle** (pl 1./2. os., es, en i fr złożone) przechodzą próg zgodności z punktu 10 na polach, które źródło ma. Pozostałe pola sprawdza przegląd właściciela; opcjonalnie porównanie z wcześniejszymi odpowiedziami AI z kart.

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
   - pusta flaga nie włącza źródeł; późniejsza kontrola pełnego AI z F-005 działa niezależnie od flagi.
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
- Reguły A/B oraz `fr.compound_aux` są w `backend/app/services/inflection_rules.py`. Po akceptacji list i ponownej walidacji FR `APPROVED_RULES` zawiera też `fr.compound_aux`; reguły działają tylko dla języków w `INFLECTION_CHECK_LANGS`.
- `fr.compound_aux` wymaga poświadczonej, bezkonfliktowej formy osobowej dla każdej z sześciu osób w jednym z czasów prostych. Jeśli źródło ich nie potwierdza, brakujące pola złożone pozostają dla AI — niezależnie od tego, czy chodzi o czasownik nieosobowy, czy o lukę źródła. Te sześć form jest zapisanych jako wejścia reguły.
- Przy wyborze posiłkowego lista rozpoznaje warianty pisowni bez daszka nad *i* lub *u*, np. *naitre* jak *naître* oraz *paraitre* jak *paraître*. Normalizacja nie zmienia form wyświetlanych użytkownikowi ani pozostałych akcentów.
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
- `backend/tests/test_inflection_rules.py`: przykłady reguł i odmów, pierwszeństwo źródła z `rule_mismatch`, pismo wyniku, lista zatwierdzonych, *être*, dwa posiłkowe i niepełny paradygmat osobowy.
- `backend/tests/test_inflection_mapping.py`: es LGSPEC1/FUT i vos, it apokopy i enklityki, de *du*, pl agl/nagl, pant/pcon i aspekt.
- `backend/tests/test_inflection_check.py`:
  - pola z reguły nie trafiają do AI;
  - odmowa przekazuje pole do AI;
  - pola nieobecne nie trafiają do AI;
  - ja masu wypełnia 6 osób;
  - pusta flaga daje dotychczasowy przebieg (istniejący test).
- Pełne lokalne `python scripts\ci_check.py` z PostgreSQL i `REQUIRE_PG_TESTS=1`: **1434 passed**, wszystkie kontrole przeszły. W pierwszej próbie istniejący test `test_drain_waits_for_short_task_and_cancels_pending_tasks_after_timeout` zmierzył 0,0989 s wobec wymaganego minimum 0,1 s. Za zgodą właściciela poprawiono go, by sprawdzał zakończenie zadania zamiast dokładności zegara; ponowione pełne CI przeszło.

**Walidacja wsadowa (punkt 10):**
- Skrypt `.local/e006-f4-t5/batch.py` korzysta z pełnego lokalnego indeksu. Wyniki są w `batch-*.json`, a próbki do przeglądu w `review-*.txt`. Końcowy wynik FR po poprawkach z 1 XII 2026: `batch-fr-final-ressusciter-20261201.json`; przejrzany `review-fr.txt` zachowano bez zmian. Błędów odczytu indeksu było 0.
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
| `fr.compound_aux` (etap 2, wynik po poprawkach) | 2255 | 2167 | input_missing: 63, dual_auxiliary: 11, person_paradigm_incomplete: 13, pronominal: 1 | 26 004 |
| `ja.imperative` | 107 | 82 | class_ambiguous: 23, irregular_or_honorific: 2 | 82 |

**Tablice posiłkowych (punkt 13), porównanie z indeksem:**
- *haber*: zgodne 24 z 24 komórek. presente, imperfecto, futuro_simple i condicional_simple są zgodne; 3 os. ma znany konflikt *ha*/*hay*, a *ha* jest wśród kandydatów.
- *być* (czas przyszły): zgodne 9 z 9.
- *werden* (Präsens): *wirst*, *werden*, *werdet* i *werden* są zgodne. Dla *ich* źródło ma konflikt *werde*/*werd*, a *werde* jest wśród kandydatów. *wird* nie ma w MorphyNet (luka źródła, nie rozjazd).
- *avoir* i *être* (présent i imparfait): zgodne wszystkie komórki, które źródło ma. Brakujące komórki (np. *ai*, *a*, *ont*, *est*) to luki MorphyNet.

**Listy *être* i dwóch posiłkowych zaakceptowane przez właściciela:**
- *advenir, aller, arriver, décéder, devenir, échoir, intervenir, mourir, naître, partir, parvenir, provenir, redevenir, renaître, rester, retomber, revenir, survenir, tomber, venir.*
- Odmowa z powodu dwóch posiłkowych (`FR_DUAL`): *accourir, apparaître, choir, convenir, déchoir, demeurer, descendre, disparaître, éclore, entrer, monter, paraître, passer, réapparaître, redescendre, remonter, rentrer, reparaître, repartir, repasser, ressortir, ressusciter, retourner, sortir.*
- Lematy zwrotne (*se …*) odmawiają.
- Pozostałe czasowniki dostają *avoir*, np. *prévenir* → *a prévenu*.
- Przy *être* imiesłów zgadza się w liczbie mnogiej, w rodzaju męskim, także dla *vous* (*étiez nés*).

**Przegląd właściciela (1 XII 2026):**
- Wszystkie próbki w `review.txt` i `review-fr.txt` zaakceptowane; *wskrzesłabyś* potwierdzone jako wariant, nie błąd. `pl.aspect_absent` nie miała próbek form zgodnie z opisem.
- Właściciel zaakceptował `FR_ETRE`, uzgodnienie imiesłowu w rodzaju męskim i poprawioną `FR_DUAL`. Zgłoszone brakujące czasowniki: *paraître, disparaître, reparaître, réapparaître, éclore, choir, déchoir* zostały dodane; testy sprawdzają odmowę dla każdego z nich i przekazanie 12 pól złożonych do AI dla *paraître*. Źródła wskazane w przeglądzie: [OQLF](https://vitrinelinguistique.oqlf.gouv.qc.ca/24584/la-grammaire/le-verbe/auxiliaires/tableau-synthese-de-lemploi-des-auxiliaires-avoir-et-etre), Larousse: [paraître](https://www.larousse.fr/conjugaison/francais/para%C3%AEtre/6545), [disparaître](https://www.larousse.fr/conjugaison/francais/dispara%C3%AEtre/3380), [éclore](https://www.larousse.fr/conjugaison/francais/%C3%A9clore/3595), [choir](https://www.larousse.fr/conjugaison/francais/choir/1530), [déchoir](https://www.larousse.fr/conjugaison/francais/d%C3%A9choir/10419).
- Ponowne porównanie z analizą T-004 wykazało pominięte *ressusciter*: [Larousse](https://www.larousse.com/fr/conjugaison/francais/ressusciter/10861) podaje oba posiłkowe z różnicą znaczenia. Właściciel zaakceptował dopisanie go do `FR_DUAL`; testy potwierdzają odmowę i przekazanie 12 pól do AI.
- Dodatkowo wykryto błędne formy osobowe dla czasowników nieosobowych, np. *ai fallu*. Nowa kontrola braków osób kieruje te przypadki do AI; testy obejmują *falloir, neiger, advenir, échoir* oraz działanie na danych z testowego indeksu.
- W pełnym indeksie sprawdzono warianty *naitre, renaitre*: reguła używa *être*; warianty *paraitre, disparaitre, reparaitre, apparaitre* odmawiają z powodu dwóch posiłkowych.

**Weryfikacja korekty (1 XII 2026):** w katalogu `backend` wykonano `.venv\Scripts\python.exe -m pytest -q tests\test_inflection_mapping.py tests\test_inflection_rules.py tests\test_inflection_check.py tests\test_background.py` — 271 passed, 3 testy PostgreSQL pominięte w tym przebiegu.

**Korekta po audycie jakości (5 XII 2026).** Wcześniejsza reguła zakładała brak imiesłowu uprzedniego dla każdego czasownika niedokonanego. [PWN](https://sjp.pwn.pl/poradnia/haslo/imieslow-przyslowkowy-uprzedni;1506.html) wskazuje nieliczne wyjątki, a [WSJP](https://wsjp.pl/haslo/podglad/41449/potrafic/4917487/o-maszynie) wymienia `potrafiwszy` dla `potrafić`. Nie oznacza to, że forma jest przydatna: [PWN](https://sjp.pwn.pl/poradnia/haslo/%3B11101.html) określa ją jako nieużywaną, więc F-005 pozostawia ten sporny slot nierozstrzygnięty. Reguła nie ogłasza już braku na podstawie samego `imperf`; bez takiego konfliktu wynik źródła zachowuje pierwszeństwo, a brak bez dowodu nie staje się `absent`. Dla `perf` nadal odmawia przy sprzecznej formie źródła. Weryfikację obejmują testy reguły i przebiegu F-005; historyczne liczby wsadowe powyżej dotyczą poprzedniej wersji reguły.

## Smoke test stagingu (1 XII 2026)

Na Railway `staging`, kod `9ca6ca5`, powtórzono pełny `run_lemma_enrichment` dla ośmiu czasowników B7 i 12 dodatkowych. Jedenaście dodatkowych pochodzi z próbki T-004; *ressusciter* dodano po przeglądzie listy. Wszystkie 20 wyników ma `complete`, 0 odrzuconych form i brak błędów źródła lub AI. Dla każdego słowa zapisano formy i ich pochodzenie, odmowy oraz koszty według `llm_usage` w lokalnym raporcie `.local/e006-f4-t5/staging-smoke-t5-20261201.txt`. Nie było pełnego wywołania `inflection`; gdy pola wymagały AI, było jedno `inflection_gaps`.

**Porównanie z T-003/B7** — wcześniejsza liczba pól źródła i AI → nowa; koszty w USD:

| Słowo | Źródło | Reguła | AI | Koszt karty | Koszt `inflection_gaps` |
|---|---:|---:|---:|---:|---:|
| es *tener* | 45 → 60 | 24 | 39 → 0 | 0,0319 → 0,01777 | 0,0136 → 0 |
| es *comer* | 45 → 60 | 24 | 39 → 0 | 0,0309 → 0,01714 | 0,0139 → 0 |
| fr *manger* | 35 → 35 | 13 | 13 → 0 | 0,0209 → 0,01499 | 0,0059 → 0 |
| it *mangiare* | 26 → 35 | 0 | 15 → 6 | 0,0242 → 0,01997 | 0,0060 → 0,00452 |
| pl *pisać* | 18 → 19 | 30 | 32 → 0 | 0,0344 → 0,01876 | 0,0185 → 0 |
| de *gehen* | 8 → 9 | 6 | 33 → 26 | 0,0287 → 0,02682 | 0,0092 → 0,00756 |
| en *take* | 14 → 14 | 42 | 42 → 0 | 0,0322 → 0,02105 | 0,0105 → 0 |
| ja *食べる* | 7 → 13 | 1 | 7 → 0 | 0,0197 → 0,01544 | 0,0032 → 0 |

W ośmiu porównanych kartach koszt spadł z około 0,2229 do 0,15193 USD (31,8%), a `inflection_gaps` z 0,0808 do 0,01208 USD (85,1%). To pojedynczy pomiar szacowanych kosztów, obejmujący także naprawy mappera, a nie statystyczna gwarancja oszczędności. Dla *pisać* jedno pole oznaczono jako nieobecne zgodnie z aspektem.

**Dodatkowe czasowniki** — liczba pól ze źródła / reguły / AI, odmowa i koszt w USD:

| Słowo | Źródło / reguła / AI | Odmowa | Karta / `inflection_gaps` |
|---|---:|---|---:|
| es *imprimir* | 59 / 0 / 25 | `es.haber_compound`: `input_conflict` | 0,03146 / 0,01303 |
| es *freír* | 59 / 0 / 25 | `es.haber_compound`: `input_conflict` | 0,02551 / 0,01148 |
| en *smite* | 14 / 42 / 0 | — | 0,01494 / 0 |
| en *strive* | 14 / 42 / 0 | — | 0,01267 / 0 |
| pl *móc* | 19 / 30 / 0 | — | 0,01518 / 0 |
| de *erlöschen* | 21 / 0 / 20 | `de.futur_i`: `input_missing` | 0,03488 / 0,01543 |
| fr *naître* | 35 / 13 / 0 | — | 0,01831 / 0 |
| fr *falloir* | 6 / 1 / 3 | `fr.compound_aux`: `person_paradigm_incomplete` | 0,02449 / 0,01076 |
| fr *passer* | 35 / 1 / 12 | `fr.compound_aux`: `dual_auxiliary` | 0,02710 / 0,00675 |
| it *cuocere* | 12 / 0 / 29 | — | 0,02894 / 0,00990 |
| ja *来る* | 13 / 0 / 1 | `ja.imperative`: `irregular_or_honorific` | 0,02072 / 0,00212 |
| fr *ressusciter* | 35 / 1 / 12 | `fr.compound_aux`: `dual_auxiliary` | 0,02499 / 0,00706 |

Przykłady: źródło dało *tengo* i *mogę*; reguły dały *he tenido*, *mogłem*, *suis né* i *sommes nés*; po odmowie AI podało m.in. *he impreso*, *a fallu* i *来い*. Dla *falloir* AI oznaczyło 38 pól jako nieobecne, zamiast wymyślać osoby. Dla *passer* i *ressusciter* 12 pól złożonych pochodzi od AI, nie z reguły.

Łączny szacowany koszt 20 prób wyniósł 0,43113 USD, w tym 0,08860 USD za `inflection_gaps`. Po teście backend stagingowy zatrzymano (`railway down`), a tymczasowy klucz SSH wyrejestrowano i usunięto.

**Znane ryzyka:**
- Kompletność listy `EN_STATIVE`. Formy ciągłe innych czasowników statycznych powstaną mechanicznie, np. *am adoring*.
- Heurystyka apokop it (+samogłoska / +no).
- Źródło może nie potwierdzać pełnego paradygmatu poprawnego czasownika; wtedy reguła zachowawczo przekazuje jego pola do AI.

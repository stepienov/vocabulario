# E-006/F-005/T-001 · Sprawdzanie i uzupełnianie odmiany

**Status:** `done` — lokalnie, dla obecnego kontraktu odmiany czasowników · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-005](../README.md).

**Uwaga (6 XII 2026):** zdanie „kompletne dane nie wywołują AI” opisuje kontrolę strukturalną tego tasku: brak uzupełniania luk, gdy siatka jest pełna. Nie jest już zasadą gotowości. Źródło opisuje lemat, nie znaczenie. Powiązanie niezależnych form ze znaczeniami jest w [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md); spory rozstrzyga [T-003](./T-003-ai-rozstrzyga-spory.md).

## Cel

Dla nowej karty sprawdzić formy z F-004 względem siatki F-002 i poprosić AI tylko o te wymagane formy, których brakuje. Jeśli darmowe dane są kompletne albo odmiana nie dotyczy słowa, nie wywoływać AI do odmiany.

## Punkt wyjścia przed implementacją

- [`has_required_inflection`](../../../../../../backend/app/lsp/enrichment.py) sprawdza obecnie głównie niepusty blok; [`validate_inflection`](../../../../../../backend/app/lsp/validate.py) nie sprawdza pełnych siatek rzeczowników i przymiotników.
- [`fetch_lsp_inflection` i `finish_side_jobs`](../../../../../../backend/app/lsp/enrichment.py) uczestniczą w pobraniu odmiany i ponowieniach; obecny [prompt](../../../../../../backend/app/lsp/prompts.py) prosi o pełną odmianę.
- [`content_is_learnable` i `content_is_complete`](../../../../../../backend/app/services/card_jobs.py) rozróżniają dostępność nauki i pełną treść. Nowa kontrola nie może utożsamić tych etapów.

## Kontrakt

1. Dla końcowego języka, lematu, części mowy i cech słowa ocenić dane według F-002. Wynik zawiera `complete`, `partial`, `missing` lub `not_applicable`, dokładne klucze brakujących form i wykryte nieznane klucze. Nieznane lub błędne pola nie liczą się do kompletu.
2. Odróżnić brak danych od formy, która nie istnieje dla konkretnego słowa, oraz od nieodmienności. Wyjątki stosować tylko przy wystarczających danych; nieznana cecha, błąd źródła lub pusta odpowiedź nie dowodzą `not_applicable` ani nieistnienia formy.
3. `complete` i uzasadnione `not_applicable` nie wywołują AI. Przy `partial` przekazać posiadane formy jako kontekst i zażądać tylko brakujących pól; przy `missing` zażądać wymaganej odmiany. Odpowiedź sprawdzić ponownie; nie nadpisywać poprawnych form ze źródła ani nie przyjmować dodatkowych, niezamówionych pól.
4. Zapisać pochodzenie poszczególnych form i wynik kontroli. Jeśli AI nadal nie uzupełniło braków, zachować częściowy wynik i jawny stan; zachować istniejące ograniczenia i obsługę błędów side jobs, bez nieskończonego ponawiania. Awarii źródła nie udawać jako braku danych i nie wysyłać na tej podstawie bezwarunkowo całej odmiany do AI.
5. Użytkownik może uczyć się po znaczeniach i przykładach, bez czekania na odmianę. Pełna gotowość i wspólny `lexical_entries` wymagają kompletnej odmiany lub uzasadnionego `not_applicable` oraz wszystkich pozostałych wymaganych treści. Nowy wymóg włączać dla danej kategorii dopiero, gdy działa cały przebieg; dotychczasowe zasady obowiązują do przełączenia.
6. Wynik wiązać z końcowym lematem, POS i językiem. Zmiana tożsamości albo równoległe zadania nie mogą dokleić starych form, błędnego statusu ani utracić poprawnych danych. Zachować obecne zasady fraz, adaptive i importu; samo przygotowanie siatek nie włącza nowych części mowy — to F-006.
7. Zachować możliwość włączania według języka, mierzyć liczbę wywołań i odmian bez AI według języka i części mowy, bez danych użytkownika w logach. Próg oszczędności nie jest warunkiem użycia darmowego źródła.

Przed implementacją wykonawca zapisuje kontrakt kontroli i oznaczania wyjątków, wejścia i wyniku F-004, promptu, scalania, ponowień oraz bezpiecznego przełączania. Format opiera na modelu F-002; jeżeli brakuje danych do wiarygodnego rozstrzygnięcia wyjątku, nie wymyśla odpowiedzi.

**Poza zakresem:** badanie i podłączanie źródeł, ocena językowej poprawności formy i korekta danych źródła przez AI — przejmuje to [T-002](./T-002-weryfikacja-jakosci-form.md); wyświetlanie oraz naprawa obecnych kart testowych.

## Projekt wykonawcy (zapisany przed implementacją)

**Kontrola.** Moduł [`inflection_check.py`](../../../../../../backend/app/services/inflection_check.py) ocenia dowolną kategorię siatki F-002. Wejście: kategoria, mapa `pole → slot`, wartości pól, cechy słowa i pola jawnie oznaczone jako nieistniejące. Pole jest wymagane, gdy `slot_applicability` slotu nie jest `False`; wartość `None`, czyli cecha nieznana, oznacza, że pole jest wymagane, a nie wykluczone. Wynik:

| Pole | Znaczenie |
|---|---|
| `status` | `complete`, `partial`, `missing` lub `not_applicable` |
| `missing` | wymagane pola bez wartości |
| `absent` | wymagane pola jawnie oznaczone jako nieistniejące |
| `excluded` | pola wykluczone przez znane cechy |
| `unknown` | klucze spoza siatki; są odrzucane i nie liczą się do kompletu |

`not_applicable` daje kategoria `invariant`, znana cecha `paradigm=invariant` albo fraza/konstrukcja, dla której wszystkie pola jawnie oznaczono jako nieistniejące. Pusta odpowiedź, nieznana cecha i błąd źródła nie dają tego statusu.

**Pola karty.** Dopóki F-006 nie rozszerzy formatu karty, przebieg działa dla czasowników, czyli dla wszystkiego, dla czego `inflect_pos_key` zwraca `verb`. Adresy pól mają postać `tenses/<czas>/<osoba>` i `non_finite/<klucz>`, czyli dokładnie tę, której używa dziś karta i Android. Pole wskazuje slot `catalog_*` według reguły audytu w [`lsp_sync.py`](../../../../../../scripts/lsp_sync.py). W ja/ko jeden slot bez osi osoby może obejmować kilka pól. Źródło wypełnia pole jednoznaczne oraz wszystkie sześć pól japońskiego `masu`, które mają tę samą formę. Innych wieloosobowych przypisań, np. ko imperative `neo`/`uri`, nie zgadujemy.

**Wejście z F-004.** Kontrola korzysta z `lookup_mapped_inflection` z kwalifikowanymi źródłami. Sloty z konfliktem źródeł są nierozstrzygnięte, niewidoczne i nie są przekazywane do AI. `SourceDataError`, np. brak lub uszkodzenie indeksu, daje stan `source_error`: bez wywołania AI i bez gotowości. Wcześniejsze częściowe dane o tej samej tożsamości mogą pozostać widoczne, ale nie stają się dowodem kompletności. Kolejną próbę wykonuje istniejący, ograniczony mechanizm `finish_side_jobs`. Język bez źródła daje zwykły status `missing`.

**Prompt braków.** Prompt składa się z dwóch części:
- statycznej, cache'owanej osobno dla każdej pary języków;
- dynamicznej, zawierającej lemat, znane formy jako kontekst oraz listę żądanych pól z etykietami czasu i osoby.

Odpowiedź ma postać `{"forms": {"<pole>": "forma" | null}}`. `null` jest jawną deklaracją modelu, że forma nie istnieje dla tego słowa. Takie pole zapisujemy w `absent` z pochodzeniem `ai`, chyba że forma jest poświadczona przez znany wzorzec albo pole jest nierozstrzygnięte. Brak klucza oznacza nadal brak danych.

**Japońskie odczyty.** Manifest wymaga odczytu kana. Forma ze źródła lub reguły zawierająca kanji bez odczytu pozostaje w `verbs` do częściowego wyświetlenia, lecz nie liczy się do kompletu. W tym samym wywołaniu `inflection_gaps` AI dostaje jej zapis i prośbę tylko o pełny odczyt kana. Te same sloty o identycznym zapisie, w tym sześć pól `masu` oraz odpowiedniki `te`/`ta`, wymagają jednej odpowiedzi na grupę. Po walidacji zapis ma postać `forma（kana）`, a `provenance` zachowuje źródło/regułę i dodaje `reading_source: "ai"`. Forma zapisana samą kana nie wymaga dodatkowego odczytu.

`null`, zmieniony zapis, niepoprawne znaki, odczyt ograniczony do samej końcówki kana i odczyt niezgodny z końcową kana formy są odrzucane: źródło zostaje, pole pozostaje w `missing`, nie w `absent`. Nowa forma całkowicie z AI zawierająca kanji też musi mieć odczyt. Walidacja sprawdza format i zgodność końcówki, **nie dowodzi poprawnej ani pełnej wymowy kanji**; potrzebny jest również przegląd językowy. Jeśli wcześniejszy odczyt AI ma tę samą tożsamość, źródło/regułę i niezmienioną formę, ponowienie może go użyć bez ponownego pytania.

Pola japońskie reprezentujące ten sam slot (`masu`, `te`, `ta`) nie mogą zawierać sprzecznych form, odczytów lub jednocześnie formy i `absent`. Równoważny zapis kana/kanji z tym samym odczytem jest dopuszczony. Przy sprzecznych poprzednich odczytach przywracana jest forma źródłowa i ponawiane jest pytanie o odczyt; sprzeczne formy AI nie dają gotowości.

**Scalanie.** Przyjmujemy tylko żądane pola z niepustą, jednoliniową formą bez placeholderów. Pola niezamówione, pola znane ze źródła i błędne wartości odrzucamy i liczymy. Formy ze źródła nigdy nie są nadpisywane. Po scaleniu kontrola wykonuje się ponownie. Dla `verb` zestaw złożony wyłącznie z pól nieistniejących, bez żadnej formy, ma status `missing`. Dla frazy lub konstrukcji z pustym wynikiem źródła, w której AI jawnie oznaczyło wszystkie pola jako nieistniejące, wynik to `not_applicable`, zgodnie z obecną zasadą zwrotów.

Weryfikowane wzorce [WSJP dla `pójść`](https://wsjp.pl/haslo/podglad/11657/pojsc/5066188/na-przemian) i [PWN dla `potrafić`](https://sjp.pwn.pl/poradnia/haslo/%3B11101.html) chronią wybrane pola: `idź` nie jest imperatywem `pójść`, a prosty czas przyszły `potrafię` jest preferowany nad spornym złożonym. Błędne wartości i `null` z AI pozostają brakami do ograniczonego ponowienia; sprzeczna wartość źródła albo reguły zostaje nierozstrzygnięta, a nie nadpisana. Dwa sporne imiesłowy `potrafić` są ukryte i nie trafiają do AI.

**Zapis.** `inflection.check` przechowuje:
- status, `missing`, `absent`, `excluded`, `unknown`, `grid_version`;
- tożsamość wyniku: język, lemat i kubełek POS;
- liczniki;
- znacznik `source_error` albo `ai_error`.

`inflection.provenance[pole]` zawiera `{"source": id, "entry": …}` albo `{"source": "ai"}`. `inflection.sources[id]` zawiera rewizję, SHA-256, licencję, URL i atrybucję. `verbs` budujemy wyłącznie z pól siatki, więc nieznane klucze odpadają.

**Ponowienia i tożsamość.**
- Wyjątek AI, w tym timeout, zachowuje formy ze źródła ze statusem `partial` lub `missing` i znacznikiem `ai_error`.
- `finish_side_jobs` przekazuje poprzedni wynik. Odpowiedzi AI są ponownie użyte tylko przy zgodnej tożsamości, wersji siatki, trybie źródła i pochodzeniu; deklaracja nieistnienia dodatkowo wymaga `absent: true` w provenance.
- `has_required_inflection` ponownie sprawdza faktyczne wartości, status, tożsamość, wersję siatki, pochodzenie, wykluczenia, brak pól nierozstrzygniętych i zgodność `conjugation`. Stary lub sprzeczny cache nie daje gotowości.
- Restart przy zmianie lematu lub POS pozostaje jak dotąd.

**Przełączanie.** `INFLECTION_SOURCE_INDEX` wskazuje indeks F-004, a `INFLECTION_CHECK_LANGS` wybiera języki używające źródeł. Domyślnie lista jest pusta. Dla pozostałych języków z odmianą czasownika pełne AI także przechodzi kontrolę siatki i zapisuje pochodzenie; ponowienia pytają tylko o brakujące pola. Dotyczy to 14 kodów z odmianą czasownika, nie nieodmiennych `zh` i `vi`. Wyjątki i zależności od znaczenia zachowują dodatkowe zabezpieczenia.

**Telemetria.** Logger `app.services.inflection_check` zapisuje jedną linię na przebieg z językiem, kubełkiem POS, statusem przed i po AI, liczbą form ze źródła i z AI, liczbą żądanych i odrzuconych pól oraz informacją, czy było wywołanie AI. Linia nie zawiera lematu ani treści. Dla ja `check.ai_readings` liczy pola wzbogacone odczytem AI, włącznie z duplikatami pól tego samego slotu; nie jest liczbą zapytań. `ai_forms=0` nie oznacza braku użycia AI do odczytu. Koszt wywołań widać w `llm_usage` pod celem `inflection_gaps`.

## Kryteria i testy

1. Dla każdej siatki testy obejmują komplet, pojedynczy brak z dokładnym kluczem, brak wszystkich danych i uzasadnione `not_applicable`. Nieznane klucze są wskazywane i odrzucane.
2. Testy wyjątków obejmują słowo bez pojedynczej liczby, nieznane cechy oraz nieistniejącą formę. Brak informacji nie przechodzi jako potwierdzony wyjątek.
3. Fałszywy LLM z licznikiem potwierdza zero wywołań dla `complete` i `not_applicable`, wyłącznie brakujące pola w zapytaniu dla `partial` oraz wymagane pola dla `missing`. Niepoprawne, dodatkowe lub niepełne odpowiedzi są ponownie oceniane; formy źródła nie zmieniają się.
4. Testy błędu, timeoutu, restartu, ponowienia i pracy równoległej potwierdzają ograniczenie prób, jawny błąd i zachowanie właściwej tożsamości. Sprawdzić zmianę POS/lematu po rozpoczęciu odmiany i brak błędnego dziedziczenia `not_applicable`.
5. Bez przykładów nie ma nauki; po znaczeniach i przykładach nauka jest dostępna mimo oczekiwania na odmianę. `ready` i pełny cache nie powstają przed spełnieniem wszystkich wymagań. Zachowane są reguły importu i obecne działające odmiany czasowników.
6. Flaga wybiera źródło, ale nie wyłącza kontroli kompletności pełnego AI; telemetryczne liczniki pokazują źródło wyniku i wywołania AI bez sekretów i treści użytkowników.

Uruchomić ukierunkowane testy [`test_enrichment_pipeline.py`](../../../../../../backend/tests/test_enrichment_pipeline.py), [`test_enrichment_retry.py`](../../../../../../backend/tests/test_enrichment_retry.py), [`test_enrich_meanings_split.py`](../../../../../../backend/tests/test_enrich_meanings_split.py), testy LSP oraz odpowiednie testy gotowości, importu i współdzielonego zapisu. Testy bazodanowe wymagają lokalnej testowej bazy; pominięcie nie jest dowodem. Następnie `python scripts\ci_check.py`; bez produkcji i prawdziwego LLM.

## Zależności i dowody

- **Przygotowanie:** można projektować przypadki wcześniej; konkretne siatki i kontrakt wyjątków z [E-006/F-002](../../F-002-siatki-odmian/README.md).
- **Integracja:** wynik [E-006/F-004/T-001](../../F-004-mapowanie-form/tasks/T-001-obsluga-zrodel.md) i [E-006/F-004/T-002](../../F-004-mapowanie-form/tasks/T-002-formy-wszystkich-jezykow.md). Zależności nie wymagają ukończenia F-005 przed odbiorem F-004.
- **Dowody:** poniżej.

## Dowody wykonania

**Kod.** [`inflection_check.py`](../../../../../../backend/app/services/inflection_check.py) zawiera kontrolę siatek i mapowanie pól karty na sloty. Integracja jest w [`enrichment.py`](../../../../../../backend/app/lsp/enrichment.py) (`has_required_inflection`, `fetch_lsp_inflection`, `_fetch_checked_inflection`). Prompt braków to `build_inflection_gap_prompt_parts` w [`prompts.py`](../../../../../../backend/app/lsp/prompts.py). Wywołanie AI to `generate_lsp_inflection_gaps` w [`llm.py`](../../../../../../backend/app/services/llm.py), z celem `inflection_gaps`. Ustawienia `INFLECTION_CHECK_LANGS` i `INFLECTION_SOURCE_INDEX` są w [`config.py`](../../../../../../backend/app/core/config.py).

**Testy przed poprawkami z 4 XII.** [`test_inflection_check.py`](../../../../../../backend/tests/test_inflection_check.py) obejmuje kryteria 1–6. Ówczesne pełne `python scripts\ci_check.py` z lokalnym PostgreSQL 18 i `REQUIRE_PG_TESTS=1` przeszło: 1352 testy backendu, bez pominięć pg. Przeszły też kontrole UI strings, LSP sync i testy skryptów. Nie jest to dowód dla późniejszych zmian. Testy nie używały produkcji ani prawdziwego LLM.

**Historyczny pomiar na pełnym indeksie F-004/T-002 (fałszywy LLM, przed F-004/T-005).** Tabela pokazuje udział wymaganych pól karty wypełnionych surową formą ze źródła. Nie uwzględnia późniejszych reguł ani wymaganych odczytów ja.

| Język | Słowo | Ze źródła |
|---|---|---|
| es | hablar | 54% (45/84) |
| es | tener / venir / poner / querer | 54% (45/84) — po dodaniu segmentacji UniMorph; wcześniej 0%, bo główny plik `spa` nie zawiera tych lematów |
| fr | parler / aller | 73% / 67% |
| de | gehen / machen | 20% / 51% |
| it | parlare | 63% |
| en | go / walk | 25% |
| pl | pisać / zrobić | 36% |
| ja | 食べる | 50% |
| ru | читать | 0% — brak kwalifikowanego źródła |

Historyczny wniosek dotyczył samego źródła, przed regułami: część konstrukcji analitycznych wymagała AI. Nie należy przenosić podanych udziałów pól wprost na oszczędność kosztu ani na obecny przebieg.

### Porównanie stagingowe i wykryte problemy (4 XII 2026)

Na Railway `staging`, rewizja `05a79c35ca6ccf94113806418f214d2af512118f`, model `gpt-5.6-terra`: 21 czasowników, po jednym przebiegu pełnego AI i źródło → reguły → AI dla każdego. Rosyjski był kontrolą bez kwalifikowanego źródła. Szacowany koszt z `llm_usage`, nie faktura:

| Próbka | Pełne AI | Źródło + reguły + AI | Różnica |
|---|---:|---:|---:|
| 21 słów | 0,420777 USD; 21 wywołań | 0,0845115 USD; 11 wywołań | 79,92% |
| Bez kontroli ru: 20 słów | 0,407493 USD; 20 wywołań | 0,0785235 USD; 10 wywołań | 80,73% |

Łączny szacunek obu przebiegów to 0,5052885 USD. To pojedyncza, mała próbka **przed poniższymi poprawkami**, bez kosztu ich dodatkowych zapytań; nie jest prognozą rachunku ani dowodem jakości. Kontrola siatki na tamtych wynikach wskazała strukturalne `complete` dla 21/21 nowych wyników, ale pomijała brak odczytów ja i nie oceniała poprawności językowej. Statusów pełnego AI liczonych tym kontrolerem nie należy utożsamiać ze starym warunkiem gotowości produkcji.

- **DE `erlöschen`:** MorphyNet przypisał mu bezokolicznik `löschen` oraz formy innego czasownika. Poprawka lokalna odrzuca cały paradygmat czasownika z tego źródła, gdy zwykły bezokolicznik przeczy lematowi; zapisuje diagnostykę i zostawia braki dla AI. Nie jest to gwarancja poprawności pozostałych lematów ani przypadków bez bezokolicznika.
- **ES `freír`:** samo przesunięcie akcentu nie dowodzi voseo. Warianty `frías`/`frias` pozostają konfliktem i trafiają do AI, zamiast automatycznie wybierać błędny wariant. Poświadczone `friais` i `frio` nie są automatycznie odrzucane jako błędne.
- **JA `食べる` i `来る`:** słownikowe formy miały kanji bez wymaganego odczytu. Właściciel wybrał zachowanie form ze źródła i pobieranie przez AI tylko brakujących odczytów; lokalne rozwiązanie opisano wyżej. W pełnym indeksie `unimorph-jpn` 10 828 z 12 687 rekordów zawiera kanji bez odczytu, a 1859 jest zapisanych kana.

Backend stagingu zatrzymano po teście; tymczasowy klucz SSH wyrejestrowano. Produkcji nie zmieniano. Poprzedni szacunek około 0,30 USD miesięcznie dotyczy samego zajętego miejsca na wolumenie, nie całkowitego kosztu infrastruktury produkcyjnej.

**Weryfikacja lokalnych poprawek.** Weryfikator mapowania na pełnym indeksie przeszedł 33/33 przypadki i zachował pokrycie 112 kombinacji. Test przebiegu na tym indeksie z fałszywym LLM potwierdził: DE `erlöschen` nie pobiera błędnych form, ES `freír` przekazuje sporne pole do AI, a JA `食べる` i `来る` otrzymują po jednym żądaniu dla każdego z siedmiu różnych slotów. Było to przed późniejszą decyzją, że konflikt źródeł pozostaje nierozstrzygnięty i nie trafia do AI. Odpowiedzi kana w tym teście były przygotowane ręcznie: nie jest to wynik prawdziwego modelu ani pomiar kosztu.

**Końcowe lokalne CI po poprawkach (4 XII).** `python scripts\ci_check.py` z lokalnym PostgreSQL 18 i `REQUIRE_PG_TESTS=1`: 1469 testów backendu bez pominięć pg, 4 testy skryptów oraz kontrole UI strings i LSP sync przeszły. Testy nie używały produkcji ani prawdziwego LLM.

### Ponowne porównanie po poprawkach (4 XII 2026)

Ponowiono 21 par przebiegów na Railway `staging`, z modelem `gpt-5.6-terra` i tym samym zestawem czasowników. Wykonano bezpośrednio przebieg odmiany, nie pełne wzbogacanie karty. Bazą była rewizja `05a79c35ca6ccf94113806418f214d2af512118f`, a cztery niezacommitowane moduły uruchomiono w odizolowanym procesie, nie wdrażając ich do usługi. Sumy SHA-256 wykonanych modułów, zgodne z ówczesnymi plikami lokalnymi:

- `app.lsp.enrichment`: `4e4bc5412958328944b2ff2e6f3651d1b59d397f04b454655a61e72bc694003f`;
- `app.lsp.prompts`: `cb28d501aa1b7436f32f3861e667f6095333bad9caddd6aa5f09a426d13aa039`;
- `app.services.inflection_check`: `9837c3c99e638b71294b9e844687a49a8a64da5adcca8f81e7c62b10832314e9`;
- `app.services.inflection_mapping`: `1027286532f1939ca7ab07462f1814f00887760b3a553477ad798a34a3b8ac31`.

SHA-256 stagingowego indeksu: `99072c9bf22fcbca915f006d9283f51abd625f8b1d60da2b22a633724d24cc9f`. Kontrolny `ru`, bez kwalifikowanego źródła, włączono tylko w procesie testowym. Wszystkie 42 przebiegi zakończyły się bez zgłoszonego błędu źródła lub AI; liczba par, rekordy użycia i ich suma zostały sprawdzone.

| Próbka | Pełne AI | Źródło + reguły + AI | Różnica |
|---|---:|---:|---:|
| 21 słów | 0,422205 USD; 21 wywołań | 0,098167 USD; 12 wywołań | 76,75% |
| Bez kontroli ru: 20 słów | 0,410049 USD; 20 wywołań | 0,090955 USD; 11 wywołań | 77,82% |

Dla 9/21 słów nowy przebieg nie wywołał AI. Łączny szacunek 33 wywołań wyniósł 0,520372 USD; nie stwierdzono dodatkowych wywołań w agregacie stagingowym w tym oknie. Symulacja kosztu bez odczytu i zapisu cache daje odpowiednio 78,78% i 79,78% różnicy. To szacunki z `llm_usage`, nie faktura; nie obejmują pozostałego wzbogacania ani kosztu infrastruktury. Pojedyncza, mała próbka i zmienność odpowiedzi AI nie pozwalają prognozować rachunku. Wcześniejszy pomiar wykonano przed poprawkami i nie należy go porównywać jako kontrolowanego pomiaru wyłącznie kosztu odczytów.

Nowy kontroler uznał 21/21 wyników za strukturalnie `complete`, a wyniki pełnego AI za `complete` dla 16/21. To wynik kontroli pól obecnej karty, z uwzględnieniem jawnie oznaczonych braków i wymogu formatu odczytu ja, a nie ocena językowa ani porównanie ze starym warunkiem gotowości.

**Przegląd nowych próbek:**

- **DE `erlöschen`:** błędny paradygmat źródła nie trafił do wyniku; wszystkie 41 pól uzupełniło AI. Sprawdzone formy, w tym `ihr erlöscht`, odpowiadają [DWDS](https://www.dwds.de/lemma/flexion/erl%C3%B6schen). W pełnym AI `ihr erlischt` było niepoprawne dla tej osoby.
- **ES `freír`:** sporne `tú frías` pochodzi z AI i zgadza się z [odmianą RAE](https://dle.rae.es/fre%C3%ADr). Wykorzystane `freído` w czasach złożonych jest poprawnym wariantem; [RAE](https://www.rae.es/dpd/fre%C3%ADr) dopuszcza także częstsze `frito`.
- **JA `食べる`, `来る`:** sprawdzono różne zapisy z odczytami, także nieregularne `来る（くる）`, `来た（きた）`, `来ない（こない）` i `来られる（こられる）`. Sześć pól `masu` w każdym wyniku miało tę samą formę. Odpowiednio 14 i 13 pól zachowało źródło lub regułę z odczytem AI; `来い（こい）` w całości podało AI. Kontrola formatu nie dowodzi poprawności odczytów innych słów.
- **IT `cuocere` i RU `читать`:** sprawdzone formy, m.in. `cuociate` i `читай`, są poprawne; rosyjski wynik pochodził w całości z AI.
- **FR `falloir`:** AI oznaczyło 38 pól jako nieistniejące zamiast wymyślać osoby; np. `il faut` i `il a fallu` są właściwe. `en fallant` wymaga ostrożności: [CNRTL](https://www.cnrtl.fr/morphologie/falloir/verbe) podaje tę formę, ale [Larousse](https://www.larousse.com/en/conjugation/french/falloir/4605) oznacza imiesłów czasu teraźniejszego jako nieużywany.
- **PL `móc`:** źródło podało `móż`, `móżmy`, `móżcie`, a pełne AI również podało te formy. [WSJP](https://wsjp.pl/haslo/podglad/35513/moc/3884666/obiektywna-mozliwosc) określa tryb rozkazujący jako nieużywany. To problem przydatności istniejący także w pełnym AI, nie dowód nowej regresji; nie należy bez decyzji utożsamiać formy nieużywanej z nieistniejącą.
- **FR `passer` i `ressusciter`:** reguła słusznie odmówiła wyboru posiłkowego, ale AI zwróciło tylko formy z `avoir`, podobnie jak w pełnym AI. Same te formy mogą być poprawne, jednak brakuje ważnych użyć z `être`; [OQLF](https://vitrinelinguistique.oqlf.gouv.qc.ca/24224/la-grammaire/le-verbe/auxiliaires/emploi-des-auxiliaires-avoir-et-etre) i [Larousse](https://www.larousse.com/fr/conjugaison/francais/ressusciter/10861) opisują oba warianty i różnice użycia. Prompt żąda jednej formy i nie dostaje znaczenia karty, więc `complete` nie dowodzi wyboru odpowiedniego posiłkowego dla jej znaczenia.

Pozostałe pokazane próbki nie ujawniły kolejnych pewnych błędów; przegląd nie obejmuje każdej formy wszystkich słów ani innych lematów. Status pozostaje `verification_required`: próbki wymagają odbioru właściciela, a sposób prezentowania form nieużywanych i istotnych wariantów zależnych od znaczenia wymaga rozstrzygnięcia. Po pomiarze zatrzymano wskazany staging, wyrejestrowano i usunięto tymczasowy klucz SSH; produkcji nie zmieniano.

### Szeroki audyt jakości (4 XII 2026)

Na stagingu sprawdzono 166 czasowników w 16 językach: 112 przebiegów źródło → reguły → AI dla języków z kwalifikowanym źródłem, 50 pełnych przebiegów AI bez takiego źródła oraz cztery kontrole języków bez siatki (`zh`, `vi`). Kontroler uznał 152/166 wyników za strukturalnie `complete`, 10 za `partial`, a 4 za `not_applicable`. Wszystkie 112 przebiegów kontrolowanych były kompletne; w pełnym AI niekompletne były 5/8 rosyjskich i 5/8 brazylijskich portugalskich wyników. `complete` nie dowodzi poprawności form.

Przegląd potwierdził, że:

- AI wygenerowało nieużywane formy imparfait dla francuskiego `clore` (`je closais` itd.; [Larousse](https://www.larousse.com/en/conjugation/french/clore/1635) oznacza ten czas jako `inusité`), mimo statusu `complete`;
- pełne AI podało błędne `я побежу` dla rosyjskiego `победить`, podczas gdy [Gramota](https://gramota.ru/meta/pobedit-131358) nie podaje formy 1. osoby;
- reguła `fr.gerondif` utworzyła `en fallant` dla `falloir`, chociaż [Larousse](https://www.larousse.com/en/conjugation/french/falloir/4605) oznacza participe présent jako `inusité`;
- w pełnym AI kontroler rozpoznał dla `pt-br/fazer` 8 z 43 pól, a dla `ser` 15 z 43; inne klucze mogą zawierać poprawne formy pod aliasami, więc nie są to liczby wszystkich zwróconych form.

Wyniki zależne od znaczenia (`paraître`, `passer`, `ressusciter`, angielskie `lie`/`hang`) nadal wymagają kontekstu karty albo obsługi wielu wariantów. Audyt obejmował tylko czasowniki i nie potwierdza jakości wszystkich form ani pozostałych części mowy. Szacunek kanonicznych 166 wyników wyniósł 1,4989 USD; łączne użycie w tym zadaniu, wliczając odrzucone próby kodowania i ponowienia, wyniosło około 1,59 USD według `llm_usage` (nie faktura). Nie wyliczano oszczędności procentowej, ponieważ to nie było sparowane porównanie metod na tych samych przypadkach.

Szczegóły metody, per-language statusów, wyników, źródeł i ograniczeń zapisano w prywatnym raporcie roboczym. Wniosek pozostaje negatywny dla odbioru jakości: sama kompletność siatki ani niższy koszt nie wystarczają do zamknięcia T-001. Po teście usunięto tymczasowy overlay, deployment stagingowy oraz dedykowany klucz SSH; produkcji nie zmieniano.

### Kontrola celowana po audycie (4 XII 2026)

Po dopisaniu pięciu wzorców celowanych do pełnodanego [weryfikatora F-004](../../../../../../scripts/verify_inflection_mapping.py) ponowiono go na lokalnym indeksie 1,83 GiB: **38/38 przypadków**, pokrycie 112 komórek, zero niezakwalifikowanych źródeł. Nowe przypadki sprawdzają odrzucenie niemieckiego paradygmatu `erlöschen` z błędnym infinitivem, zachowanie konfliktu `frías`/`frias` dla hiszpańskiego `freír` oraz formy źródłowe `食べる` i `来る`. Ukierunkowane testy mappera, reguł, kontroli i przebiegu przeszły: **394 passed**.

Niezależna kontrola punktowa kilku wpisów z `review.txt` potwierdziła `have underpaid` ([Collins](https://www.collinsdictionary.com/conjugation/english/underpay)), `przyszedłem` ([WSJP PAN](https://wsjp.pl/haslo/podglad/18526/przyjsc/4972243/do-pracy)), `du wirst dürfen` ([Larousse](https://www.larousse.com/de/konjugation/deutsch/d%C3%BCrfen/4640)) i `浴びろ` ([Nihongo to Japan](https://www.nihongotojapan.com/en/conjugation/%E6%B5%B4%E3%81%B3%E3%82%8B)). Dla `freír` RAE potwierdza warianty participio `frito` i `freído` ([DLE](https://dle.rae.es/fre%C3%ADr)); mapper zachowuje nierozstrzygnięty konflikt źródłowy `frías`/`frias` w subjuntivo. Dla `erlöschen` DWDS podaje m.in. `erlosch` i `erloschen` ([DWDS](https://www.dwds.de/lemma/flexion/erl%C3%B6schen)). To mała, celowana próbka, nie dowód całej jakości 16 języków.

| Próbka z `review.txt` | Pole i forma sprawdzona | Niezależne źródło | Wynik |
|---|---|---|---|
| EN `underpay` | Present perfect, 2 os.: `you have underpaid` | [Collins](https://www.collinsdictionary.com/conjugation/english/underpay) | Potwierdzona |
| PL `przyjść` | Przeszły, 1 os. lp. m.: `przyszedłem` | [WSJP PAN](https://wsjp.pl/haslo/podglad/18526/przyjsc/4972243/do-pracy) | Potwierdzona |
| DE `dürfen` | Futur I, 2 os. lp.: `du wirst dürfen` | [Larousse](https://www.larousse.com/de/konjugation/deutsch/d%C3%BCrfen/4640) | Potwierdzona |
| JA `浴びる` | Tryb rozkazujący: `浴びろ` | [Nihongo to Japan](https://www.nihongotojapan.com/en/conjugation/%E6%B5%B4%E3%81%B3%E3%82%8B) | Potwierdzona; sama poprawność formy nie rozstrzyga jej przydatności w UI |

Pozostałe sprawdzone przykłady `食べる` i `来る` potwierdzają mapowanie wybranych form źródłowych, ale nie pełny paradygmat ani poprawność odczytów wszystkich kanji. Kontrola `falloir` nadal jest nierozstrzygnięta: Larousse oznacza `fallant` jako `inusité`, natomiast [CNRTL](https://www.cnrtl.fr/morphologie/falloir/verbe) publikuje `fallant` i `en fallant`. Nie uruchomiono prawdziwego LLM ani stagingu i nie poniesiono nowego kosztu API.

Ten ówczesny przegląd nie zamykał walidacji F-004/F-005. Dla japońskiego `ある` indeks daje `あれる`, które występuje też w innych koniugatorach; późniejszą ocenę i zabezpieczenie opisano w [ponownym odbiorze](#ponowny-odbiór-lokalny-5-xii-2026).

Po decyzji właściciela z 4 XII: konfliktowe pola źródłowe nie są wysyłane do AI, nie przyjmują poprzedniej odpowiedzi AI i pozostają brakujące/nierozstrzygnięte. Do istniejącego wywołania AI przekazywane są glosy karty; nie dodano wywołania. Prompt doprecyzowano o dokładny lemat/POS, zakaz zgadywania i pozostawianie pola brakującym, gdy nie można bezpiecznie wybrać wariantu. Nie stanowi to automatycznej weryfikacji semantycznej odpowiedzi AI. Test regresji sprawdza konflikt `frías`/`frias` po wcześniejszej odpowiedzi AI oraz obecność glos w promptach. Ukierunkowany zestaw `test_inflection_check`, `test_inflection_rules`, `test_inflection_mapping` i `test_enrichment_pipeline` przeszedł: **395 passed**.

**Ograniczenia i przekazanie dalej.**

- Flaga jest domyślnie pusta; po wdrożeniu opisane celowane wyjątki będą działać również bez niej. Włączenie wymaga dostępnego indeksu F-004 (~1,83 GiB). Na stagingu wybrano wolumen Railway; decyzja o włączeniu i pełnym koszcie produkcji pozostaje otwarta.
- Wymagane są tylko pola, które zapisuje obecna karta (manifest `verbs` × `person_grids`). Sloty katalogu F-002 bez adresu na karcie przechodzą do [E-006/F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md), razem z rzeczownikami, przymiotnikami oraz czasownikami zh/vi. Przykłady takich slotów: de `konjunktiv_i`/`futur_ii`, en `future_continuous`, ar `jussive`, es `subjuntivo_perfecto`.
- ja: `masu` wypełnia sześć pól jedną formą, ale formy z kanji wymagają też odczytu. Komórki osób ko nie są zgadywane i trafiają do AI.
- Formy, co do których źródła są sprzeczne, nie trafiają do wyniku F-004. Kontrola liczy je jako brak.
- Poprawki nie naprawiają automatycznie wcześniej zapisanych kart ani wspólnych wpisów. Nie wykonano ich usunięcia ani odtworzenia.

### Kontrola po poprawkach jakościowych (5 XII 2026)

Offline’owy przegląd poprzednich 10 wyników stagingowych potwierdził 10 wywołań i 10 rekordów użycia bez błędów meteringu; szacowany koszt wyniósł 0,1181115 USD. W tej próbce AI ponownie wygenerowało nieużywane `je closais` dla `clore` i błędne `я побежу` dla `победить`, mimo strukturalnego `complete`. Glosy pomogły rozróżnić `lie` (`lay/lain` vs `lied`) i `hang` (`hung` vs `hanged`). Próbka `freír` zachowała konflikt jako nierozstrzygnięty. Błąd końcowego sprzątania prywatnego skryptu audytu nie zmienił zapisanych wyników ani rekordów użycia; skrypt poprawiono bez ponawiania tych 10 płatnych wywołań.

Wprowadzono w promptach konkretne wskazówki źródłowe dla `clore`, `falloir` i `победить`. W kontrolowanym przebiegu F-005 pola imparfait `clore` i spornego gérondif `falloir` pozostają jawnie nierozstrzygnięte, nie są pobierane ze źródła, poprzedniej odpowiedzi AI ani nowej odpowiedzi AI. Dla `победить` ścieżka kontrolowana oznacza brakującą formę 1. osoby czasu przyszłego jako `absent` na podstawie [Gramota](https://gramota.ru/meta/pobedit-131358); pozostałe pełne AI otrzymuje tę samą wskazówkę w promptach.

**Ponowny staging, bez deploymentu (5 XII 2026).** Lokalny kod uruchomiono jednorazowo z konfiguracją środowiska `staging` i publicznym URL-em stagingowego PostgreSQL. `PERSIST_WORDS=false` i `LLM_STORE_PAYLOADS=false`; aplikacja stagingowa pozostała w stanie `Failed`, baza `Postgres` była `Online`. Dwa wywołania modelem `gpt-5.6-terra` kosztowały łącznie 0,0187075 USD według `llm_usage`, poniżej lokalnego limitu 0,25 USD dla tej próbki:

| Przypadek | Tryb | Wynik |
|---|---|---|
| FR `clore` | kontrola siatki + brakujące pola | `partial`; wszystkie 6 pól imparfait oznaczono jako nierozstrzygnięte i nie zwrócono ich w formach |
| RU `победить` | pełne AI — tak jak staging, gdzie RU nie ma włączonej kontroli siatki | pierwsza osoba liczby pojedynczej czasu przyszłego została pominięta; nie pojawiło się `я побежу` ani `я победю` |

Drugi wynik rosyjski jest pojedynczą odpowiedzią po aktualizacji promptu, nie niezależnym dowodem poprawności ani gwarancją przyszłych odpowiedzi. W tym pomiarze ścieżka pełnego AI dla `ru` jeszcze nie zapisywała statusu `absent`; późniejsze zabezpieczenie opisano niżej. Oba audyty stagingowe dały łącznie 12 wywołań i szacunkowo 0,136819 USD; koszt nie jest fakturą. Zapisane wyniki i skrypt audytu pozostają w ignorowanym `.local/e006-f5-postchange/`.

**Weryfikacja lokalna po poprawkach.** Ukierunkowane testy odmian, mappera, reguł i pipeline’u: **401 passed**. Obejmują obecność źródłowych wskazówek w promptach, utrzymanie pól francuskich jako nierozstrzygniętych bez AI oraz oznaczenie rosyjskiego pola `absent` z pochodzeniem i URL-em Gramota. Nie wykonano deploymentu ani zmian produkcyjnych.

### Dodatkowe zabezpieczenia i kontrola gotowości

Celowane zabezpieczenia `clore`, `falloir` i `победить` zastosowano także do pełnego AI, niezależnie od flagi kontroli siatki. `clore` nie pokazuje sześciu pól imparfait, `falloir` pozostawia gérondif nierozstrzygnięty, a `победить` oznacza przyszłą 1. osobę jako `absent` zgodnie z Gramota i wyklucza czas teraźniejszy dla aspektu dokonanego. Stary wpis wspólnego cache nie omija tych wymagań; status `learnable` nadal wymaga znaczeń i przykładów, nie pełnej odmiany.

Jedenaście celowanych przebiegów lokalnego kodu z konfiguracją stagingu wymagało 11 wywołań i kosztowało szacunkowo **0,15090960 USD** według `llm_usage`. `clore` i `falloir` pozostały `partial` bez blokowanych form, `победить` miało strukturalne `complete` z udokumentowanym `absent`, bez `побежу`. Dwa kontekstowe `lie` i dwa `hang` w tym pomiarze wymuszały pełne AI; same nie sprawdzały włączonej na stagingu ścieżki angielskiego źródła. Kontekstowe `passer` i `ressusciter` w kontrolowanej ścieżce otrzymały odpowiednio `être` i `avoir`.

**Dawna blokada pt-br.** W osobnej próbce z 5 XII, nadal na starej siatce 43 pól, rozpoznano 8 kluczy dla `fazer` oraz 41 dla `ser`, z odpowiednio 28 i 2 nieznanymi aliasami. Wcześniejszy szeroki audyt z 4 XII rozpoznał dla `ser` 15/43: to inne wywołanie, nie sprzeczny wynik tego samego pomiaru. Dodano celowaną kontrolę pełnego AI dla `pt-br` i wersję siatki 41 pól: pięć domyślnych grup osób, osobowy bezokolicznik i formy nieosobowe. Bezpieczne aliasy zgodności (`você/ele/ela/a gente` → 3. os. lp.; `vocês/eles/elas` → 3. os. lm.; `nos` → `nós`) są normalizowane. Sprzeczne formy aliasu i klucza kanonicznego pozostają nierozstrzygnięte; nieznane klucze są odrzucane. Wariant `pt_br` jest jawny, a `vós` pozostaje opcjonalną komórką katalogu, nie domyślnym polem ani deklaracją nieistnienia. Niepełna odmiana, również ze starego cache bez kontroli, nie uzyskuje `ready`, ale nie blokuje `learnable`. Testy struktury nie zastępują językowej oceny form; nowej siatki nie sprawdzono na stagingu.

**Znaczenie a angielskie źródło.** Dodatkowa próbka czterech znaczeń `lie`/`hang` w ścieżce kontrolowanej, włączonej w konfiguracji stagingu, przed zabezpieczeniem nie wykonała żadnego wywołania AI i oznaczyła wyniki `complete`: `lie` dla „kłamać” dostało `lay/lain` zamiast `lied` ([Cambridge](https://dictionary.cambridge.org/grammar/british-grammar/word-choice-lay-and-lie)), a `hang` dla egzekucji `hung` zamiast typowego w tym znaczeniu `hanged` ([Merriam-Webster](https://www.merriam-webster.com/grammar/hung-or-hanged), który zaznacza też występowanie obu form). Samo przekazanie glos do promptu nie pomaga, gdy źródło pozornie wypełnia wszystkie pola.

Zabezpieczenie nie wykorzystuje nieprzypisanych do znaczenia form `past_simple`, imiesłowu przeszłego ani konstrukcji perfect z tych form. Dla jednej glosy prosi AI o brakujące pola z jej kontekstem; przy braku glosy lub wielu glosach pozostawia pola nierozstrzygnięte. Konflikt źródeł nie trafia do AI. Poprzednie odpowiedzi zależne od sensu są używane ponownie tylko przy zgodnym kontekście i pochodzeniu; stary niezweryfikowany cache nie daje gotowości, także dla wcześniej przypiętego wpisu z niepełną tożsamością w treści.

Po tej poprawce cztery analogiczne próbki wykonały po jednym wywołaniu `inflection_gaps` i zwróciły `lay/lain`, `lied`, `hung` i `hanged` dla odpowiednich pojedynczych znaczeń; szacunkowy koszt czterech wywołań to **0,02922050 USD**. Kontrola wielu glos, ponowień, awarii źródła oraz starego cache odbywa się w testach z fałszywym AI. Nie jest to semantyczny walidator ani gwarancja dla innych słów czy wszystkich możliwych glos.

W ostatniej próbce SHA-256 modułu `app.lsp.enrichment` wynosił `1e596dbcf5d138a292eac926337207fa9e9d8d3d719c17ae614cc4182b71f586`, modułu `app.services.card_jobs` `c2e631f2b76cef7ea77dd14fde90dd3e051c44c6c4c7fb9ad799f1e0c94aacd1`, a lokalnego indeksu `6b3cc6388697d26a855b39754c4a3da3ce6aedaa8b4e2ec82809076e2fb43fd1`. Późniejsze zabezpieczenie przypiętego cache testowane jest lokalnie, bez ponawiania próby AI.

**Weryfikacja lokalna.** Ukierunkowane testy odmian, mapowania, reguł, pipeline’u, ponowień i współdzielonego cache: **486 passed**, z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1`, bez pominiętych testów bazy. Obejmują m.in. brak i zmianę kontekstu, odmowę przy konflikcie, awarię źródła oraz stary przypięty i nieprzypięty cache. Pełnego CI nie uruchomiono w tej turze.

Łącznie ostatnie 15 wywołań kosztowało szacunkowo **0,18013010 USD**; łączny dotychczasowy metering audytów to około **2,93 USD** plus konserwatywna rezerwa **0,13 USD** na jedną wcześniejszą nieoszacowaną nieudaną próbę, poniżej limitu 10 USD. To metering, nie faktura. Uruchomiono lokalny kod z konfiguracją stagingu, nie wdrożono aplikacji ani nie zapisano kart i payloadów AI; produkcji nie zmieniano. Raporty robocze pozostają w ignorowanym `.local/e006-f5-postchange/`. `verification_required` pozostaje bez zmian.

### Ponowny odbiór lokalny (5 XII 2026)

- Pełne AI `pt-br` i `ru` ponownie sprawdza rzeczywiste wartości siatki, tożsamość, wykluczenia, deklaracje `absent` i ich pochodzenie oraz zgodność starszego `conjugation`. Sprzeczny lub niepełny zapis nie uzyskuje `ready`; `learnable` nadal wymaga znaczeń i przykładów, nie pełnej odmiany.
- Ponowienie niepełnego pełnego AI dla tych dwóch języków prosi `inflection_gaps` tylko o rozstrzygalne braki, zachowuje wcześniejsze formy i konflikty, jawnie oznacza błąd AI oraz podlega istniejącemu limitowi side jobs. Rosyjskiego aspektu nie wywnioskowuje z samych `null`; oznaczenie `perfective` musi mieć pochodzenie AI i być zgodne z formami, poza udokumentowanym wyjątkiem `победить`.
- W lokalnej próbce 16 przypadków wykonano 15 wywołań (0,199053 USD); sześć przypadków ponowiono po poprawkach (0,075390 USD). Po korekcie `móc` tryb rozkazujący i uprzedni imiesłów przysłówkowy są wykluczone z odpowiednim uzasadnieniem; dla `passer` i `ressusciter` w kontrolowanych pojedynczych znaczeniach pojawiły się właściwe `être`/`avoir`. W retestach `сказать` i `сделать` aspekt dokonany wykluczył czas teraźniejszy. Są to pojedyncze odpowiedzi i strukturalne kontrole, nie gwarancja językowej poprawności wszystkich pól.
- W starszym przebiegu japońskie `ある` otrzymało źródłowe `あれる` i `complete`. Automatyczny [Reverso](https://conjugator.reverso.net/conjugation-japanese-verb-%E3%81%82%E3%82%8B.html) podaje tę formę, ale [materiał dla nauczycieli japońskiego](https://nihongokyoin-planet.com/oshiekata/bunkei/kanoukei) odradza formę potencjalną dla egzystencjalnego `ある`. Dlatego dla `ある`, `有る`, `在る` pole pozostaje nierozstrzygnięte, nie trafia do żądania braków ani na kartę i nie daje `ready`; pełny prompt prosi o jego pominięcie. Nie oznacza to dowodu nieistnienia formy. Testy obejmują oba przebiegi, ponowienie, awarię źródła i stary cache; osobna próba z pełnym indeksem i fałszywym LLM potwierdziła odfiltrowanie formy ze źródła.
- **Ówczesna blokada:** przy pustym `INFLECTION_CHECK_LANGS` stara ścieżka 12 języków uznawała niepusty blok za wystarczający. Przykładowo sam `present_simple/I` dla angielskiego `go` mógł dać `ready`. Późniejsze zabezpieczenie wszystkich 14 języków opisuje najnowszy odbiór poniżej.
- W arabskim obecna karta ma pojedyncze `3du`, a siatka rozróżnia rodzaj męski i żeński. Zmiana kontraktu danych i widoku jest jawnie przekazana do F-006/F-007; obecny wynik `complete` nie dowodzi pełnej odmiany arabskiej.

**Walidacja kodu:** pełne `python scripts\ci_check.py` z własnym izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1`: **1528 testów backendu** bez pominięć pg, cztery testy skryptów oraz kontrole 17 lokalizacji i synchronizacji 16 języków. Dodatkowe testy japońskiego wyjątku, starego cache i awarii źródła: **12 passed**. Zmiany Androida przeszły `testDebugUnitTest`, `lintDebug`, `assembleDebug` i `assembleDebugAndroidTest`. Testy automatyczne nie używały prawdziwego LLM.

Konserwatywna łączna kwota całego audytu, z rezerwą i zaokrągleniami, pozostawała wtedy poniżej **3,53 USD** z limitu **10 USD**. To oszacowanie, nie faktura. Nie wdrożono zmian i nie usunięto kart. Na tym etapie F-005 pozostawał `verification_required`.

#### Ówczesne warunki dokończenia F-005

1. Dla 12 wymienionych języków opracować i przetestować pełną kontrolę fallbacku AI niezależnie od dostępności indeksu źródeł. Przed przełączeniem każdego języka potwierdzić jego siatkę, stosowalność pól, warianty i wyjątki; pojedyncza forma nie może dać `ready`. Nie uznawać niepewności ani braku odpowiedzi za nieistnienie formy.
2. Zachować pochodzenie, rzeczywiste wartości i zgodność starszego `conjugation`, bezpieczne ponowienia braków, konflikty, zmianę tożsamości i znaczenia. Testować również stary cache, błędy źródła i AI oraz `learnable` po znaczeniach i przykładach. Dla japońskiego wymagane są pełne odczyty kana; dla arabskiego rozszerzony kontrakt `3du` należy wykonać w F-006/F-007.
3. Uruchomić testy z fałszywym LLM dla każdego języka oraz udokumentować ręcznie sprawdzoną próbkę jakości po zmianach. `complete` pozostaje stanem strukturalnym, nie automatycznym dowodem semantycznym. Dodatkowe płatne próby muszą pozostać w niewykorzystanej części istniejącego limitu 10 USD.

### Końcowa kontrola fallbacku i jakości (5 XII 2026)

- Kontrola pełnego AI działa dla wszystkich 14 języków z odmianą czasownika również przy pustym `INFLECTION_CHECK_LANGS`: ocenia pola, tożsamość, wersję siatki, pochodzenie, wykluczenia i zgodność `conjugation`. Wymaga też jawnego pochodzenia `absent`. Ponowienia proszą tylko o rozstrzygalne braki i podlegają dotychczasowemu limitowi side jobs.
- Stary wynik AI jest ponownie używany tylko przy zgodnej tożsamości, wersji siatki, trybie źródła i pochodzeniu. Dla japońskiego sprawdzane są odczyty i zgodność pól tego samego slotu; dla polskiego forma imiesłowu musi pasować do rodzaju slotu. Jawny aspekt dokonany PL/RU jest przyjmowany tylko, gdy zgadza się z widocznymi formami.
- W próbce pełnego AI obejmującej 15 przypadków w 14 językach wykonano 17 wywołań za około **0,28 USD**. Po późniejszych poprawkach odtworzenie tej samej próbki przez aktualną kontrolę daje 14 strukturalnie kompletnych wyników i `partial` dla `czytać`; wcześniejszy model podał dla niego niewłaściwy imiesłów. Porównano wybrane formy z niezależnymi słownikami, nie wszystkie pola wszystkich paradygmatów.
- Kolejny retest ośmiu polskich czasowników wykrył dla `pójść` rozkazujące `idź`/`idźmy`/`idźcie` od innego lematu oraz wymagającą ostrożności odmianę `potrafić`. Po sprawdzeniu [WSJP](https://wsjp.pl/haslo/podglad/11657/pojsc/5066188/na-przemian) i [PWN](https://sjp.pwn.pl/poradnia/haslo/%3B11101.html) dodano ograniczenia opisane w kontrakcie i testy obu ścieżek. W pierwotnym retestcie `robić` pozostało `partial` po jednej próbie uzupełnienia.
- Ostatni pomiar rzeczywistego modelu po poprawkach: `pójść` ma `pójdź`/`pójdźmy`/`pójdźcie`, a dla `robić` AI zadeklarowało brak uprzedniego imiesłowu. Oba wyniki są strukturalnie `complete`; deklaracja AI nie jest niezależnym dowodem nieistnienia formy. `potrafić` ma prosty przyszły `potrafię` itd. i pozostaje `partial`: dwa sporne imiesłowy są nierozstrzygnięte, niewidoczne i nie są oznaczone jako nieistniejące. Próba objęła 3 słowa, 5 wywołań i około **0,06 USD**.

Po pomiarze usunięto z ogólnego promptu przykład spornego `potrafiwszy`; wskazówka dla tego lematu była już obecna w teście. Zapisane odpowiedzi ponownie przetworzono przez końcową kontrolę, bez kolejnych płatnych zapytań.

Koszt całego zatwierdzonego audytu, z konserwatywną rezerwą, pozostaje poniżej **4,25 USD** z limitu **10 USD**. To oszacowanie, nie faktura. Próbki używały lokalnego kodu bez zapisu kart ani payloadów AI; nie wdrażano zmian i nie usuwano danych produkcyjnych. `complete` nadal oznacza kompletność strukturalną, a nie niezależne potwierdzenie wszystkich form. Szczegóły jakości i ograniczenia są w [T-002](./T-002-weryfikacja-jakosci-form.md#końcowy-przegląd-jakości-5-xii-2026).

**Końcowa walidacja lokalna.** `python scripts\ci_check.py` z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1`: **1583 testy backendu**, bez pominiętych testów pg, cztery testy skryptów, kontrola 17 lokalizacji oraz synchronizacji 16 języków. Wcześniej przeszły androidowe `testDebugUnitTest`, `lintDebug`, `assembleDebug` i `assembleDebugAndroidTest`. Testy automatyczne nie używały prawdziwego LLM. F-005 i oba jego taski zakończono lokalnie; nierozstrzygnięte konflikty i ograniczenia jakościowe pozostają opisane wyżej.

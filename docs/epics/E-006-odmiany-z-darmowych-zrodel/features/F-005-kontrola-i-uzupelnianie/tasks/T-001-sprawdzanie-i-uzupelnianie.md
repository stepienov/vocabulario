# E-006/F-005/T-001 · Sprawdzanie i uzupełnianie odmiany

**Status:** `done` — lokalnie, flaga domyślnie wyłączona, bez deployu · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-005](../README.md).

## Cel

Dla nowej karty sprawdzić formy z F-004 względem siatki F-002 i poprosić AI tylko o te wymagane formy, których brakuje. Jeśli darmowe dane są kompletne albo odmiana nie dotyczy słowa, nie wywoływać AI do odmiany.

## Punkt wyjścia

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

**Poza zakresem:** badanie i podłączanie źródeł, ocena językowej poprawności formy, korekta danych źródła przez AI, wyświetlanie oraz naprawa obecnych kart testowych.

## Projekt wykonawcy (zapisany przed implementacją)

**Kontrola.** Moduł [`inflection_check.py`](../../../../../../backend/app/services/inflection_check.py) ocenia dowolną kategorię siatki F-002. Wejście: kategoria, mapa `pole → slot`, wartości pól, cechy słowa i pola jawnie oznaczone jako nieistniejące. Pole jest wymagane, gdy `slot_applicability` slotu nie jest `False`; wartość `None`, czyli cecha nieznana, oznacza, że pole jest wymagane, a nie wykluczone. Wynik:

| Pole | Znaczenie |
|---|---|
| `status` | `complete`, `partial`, `missing` lub `not_applicable` |
| `missing` | wymagane pola bez wartości |
| `absent` | wymagane pola jawnie oznaczone jako nieistniejące |
| `excluded` | pola wykluczone przez znane cechy |
| `unknown` | klucze spoza siatki; są odrzucane i nie liczą się do kompletu |

`not_applicable` daje wyłącznie kategoria `invariant` albo znana cecha `paradigm=invariant`. Pusta odpowiedź, nieznana cecha i błąd źródła nie dają tego statusu.

**Pola karty.** Dopóki F-006 nie rozszerzy formatu karty, przebieg działa dla czasowników, czyli dla wszystkiego, dla czego `inflect_pos_key` zwraca `verb`. Adresy pól mają postać `tenses/<czas>/<osoba>` i `non_finite/<klucz>`, czyli dokładnie tę, której używa dziś karta i Android. Pole wskazuje slot `catalog_*` według reguły audytu w [`lsp_sync.py`](../../../../../../scripts/lsp_sync.py). W ja/ko jeden slot bez osi osoby obejmuje wszystkie osoby czasu. Forma ze źródła wypełnia takie pola tylko wtedy, gdy siatka osób ma jeden klucz. Inaczej, np. ko imperative `neo`/`uri`, przypisanie formy byłoby zgadywaniem.

**Wejście z F-004.** Kontrola korzysta z `lookup_mapped_inflection` z kwalifikowanymi źródłami. Sloty z konfliktem źródeł traktuje jak brak. `SourceDataError`, np. brak lub uszkodzenie indeksu, daje stan `source_error`: bez wywołania AI, bez form i bez gotowości. Kolejną próbę wykonuje istniejący, ograniczony mechanizm `finish_side_jobs`. Język bez źródła daje zwykły status `missing`.

**Prompt braków.** Prompt składa się z dwóch części:
- statycznej, cache'owanej osobno dla każdej pary języków;
- dynamicznej, zawierającej lemat, znane formy jako kontekst oraz listę żądanych pól z etykietami czasu i osoby.

Odpowiedź ma postać `{"forms": {"<pole>": "forma" | null}}`. `null` jest jawną deklaracją modelu, że forma nie istnieje dla tego słowa. Takie pole zapisujemy w `absent` z pochodzeniem `ai`. Brak klucza oznacza nadal brak danych.

**Scalanie.** Przyjmujemy tylko żądane pola z niepustą, jednoliniową formą bez placeholderów. Pola niezamówione, pola znane ze źródła i błędne wartości odrzucamy i liczymy. Formy ze źródła nigdy nie są nadpisywane. Po scaleniu kontrola wykonuje się ponownie. Dla `verb` zestaw złożony wyłącznie z pól nieistniejących, bez żadnej formy, ma status `missing`. Dla frazy lub konstrukcji z pustym wynikiem źródła, w której AI jawnie oznaczyło wszystkie pola jako nieistniejące, wynik to `not_applicable`, zgodnie z obecną zasadą zwrotów.

**Zapis.** `inflection.check` przechowuje:
- status, `missing`, `absent`, `excluded`, `unknown`, `grid_version`;
- tożsamość wyniku: język, lemat i kubełek POS;
- liczniki;
- znacznik `source_error` albo `ai_error`.

`inflection.provenance[pole]` zawiera `{"source": id, "entry": …}` albo `{"source": "ai"}`. `inflection.sources[id]` zawiera rewizję, SHA-256, licencję, URL i atrybucję. `verbs` budujemy wyłącznie z pól siatki, więc nieznane klucze odpadają.

**Ponowienia i tożsamość.**
- Wyjątek AI, w tym timeout, zachowuje formy ze źródła ze statusem `partial` lub `missing` i znacznikiem `ai_error`.
- `finish_side_jobs` przekazuje poprzedni wynik. Odpowiedzi AI, także deklaracje nieistnienia, są ponownie użyte tylko przy zgodnej tożsamości. Dzięki temu nie pytamy drugi raz o to samo.
- `has_required_inflection` uznaje odmianę za gotową tylko przy `complete` lub `not_applicable` i tożsamości zgodnej z końcowym lematem, POS i językiem.
- Restart przy zmianie lematu lub POS pozostaje jak dotąd.

**Przełączanie.** Przełączanie odbywa się przez ustawienia `INFLECTION_SOURCE_INDEX`, czyli ścieżkę indeksu F-004, oraz `INFLECTION_CHECK_LANGS`, czyli listę kodów L2 oddzielonych przecinkami. Domyślnie lista jest pusta. Język spoza listy działa dokładnie po staremu: pełny prompt i dotychczasowy warunek `has_required_inflection`.

**Telemetria.** Logger `app.services.inflection_check` zapisuje jedną linię na przebieg z językiem, kubełkiem POS, statusem przed i po AI, liczbą form ze źródła i z AI, liczbą żądanych i odrzuconych pól oraz informacją, czy było wywołanie AI. Linia nie zawiera lematu ani treści. Koszt wywołań widać w `llm_usage` pod celem `inflection_gaps`.

## Kryteria i testy

1. Dla każdej siatki testy obejmują komplet, pojedynczy brak z dokładnym kluczem, brak wszystkich danych i uzasadnione `not_applicable`. Nieznane klucze są wskazywane i odrzucane.
2. Testy wyjątków obejmują słowo bez pojedynczej liczby, nieznane cechy oraz nieistniejącą formę. Brak informacji nie przechodzi jako potwierdzony wyjątek.
3. Fałszywy LLM z licznikiem potwierdza zero wywołań dla `complete` i `not_applicable`, wyłącznie brakujące pola w zapytaniu dla `partial` oraz wymagane pola dla `missing`. Niepoprawne, dodatkowe lub niepełne odpowiedzi są ponownie oceniane; formy źródła nie zmieniają się.
4. Testy błędu, timeoutu, restartu, ponowienia i pracy równoległej potwierdzają ograniczenie prób, jawny błąd i zachowanie właściwej tożsamości. Sprawdzić zmianę POS/lematu po rozpoczęciu odmiany i brak błędnego dziedziczenia `not_applicable`.
5. Bez przykładów nie ma nauki; po znaczeniach i przykładach nauka jest dostępna mimo oczekiwania na odmianę. `ready` i pełny cache nie powstają przed spełnieniem wszystkich wymagań. Zachowane są reguły importu i obecne działające odmiany czasowników.
6. Przy wyłączonym nowym przebiegu obecne zachowanie jest zachowane; telemetryczne liczniki pokazują źródło wyniku i wywołania AI bez sekretów i treści użytkowników.

Uruchomić ukierunkowane testy [`test_enrichment_pipeline.py`](../../../../../../backend/tests/test_enrichment_pipeline.py), [`test_enrichment_retry.py`](../../../../../../backend/tests/test_enrichment_retry.py), [`test_enrich_meanings_split.py`](../../../../../../backend/tests/test_enrich_meanings_split.py), testy LSP oraz odpowiednie testy gotowości, importu i współdzielonego zapisu. Testy bazodanowe wymagają lokalnej testowej bazy; pominięcie nie jest dowodem. Następnie `python scripts\ci_check.py`; bez produkcji i prawdziwego LLM.

## Zależności i dowody

- **Przygotowanie:** można projektować przypadki wcześniej; konkretne siatki i kontrakt wyjątków z [E-006/F-002](../../F-002-siatki-odmian/README.md).
- **Integracja:** wynik [E-006/F-004/T-001](../../F-004-mapowanie-form/tasks/T-001-obsluga-zrodel.md) i [E-006/F-004/T-002](../../F-004-mapowanie-form/tasks/T-002-formy-wszystkich-jezykow.md). Zależności nie wymagają ukończenia F-005 przed odbiorem F-004.
- **Dowody:** poniżej.

## Dowody wykonania

**Kod.** [`inflection_check.py`](../../../../../../backend/app/services/inflection_check.py) zawiera kontrolę siatek i mapowanie pól karty na sloty. Integracja jest w [`enrichment.py`](../../../../../../backend/app/lsp/enrichment.py) (`has_required_inflection`, `fetch_lsp_inflection`, `_fetch_checked_inflection`). Prompt braków to `build_inflection_gap_prompt_parts` w [`prompts.py`](../../../../../../backend/app/lsp/prompts.py). Wywołanie AI to `generate_lsp_inflection_gaps` w [`llm.py`](../../../../../../backend/app/services/llm.py), z celem `inflection_gaps`. Ustawienia `INFLECTION_CHECK_LANGS` i `INFLECTION_SOURCE_INDEX` są w [`config.py`](../../../../../../backend/app/core/config.py).

**Testy.** [`test_inflection_check.py`](../../../../../../backend/tests/test_inflection_check.py) obejmuje kryteria 1–6. Pełne `python scripts\ci_check.py` z lokalnym PostgreSQL 18 i `REQUIRE_PG_TESTS=1` przeszło: 1352 testy backendu, bez pominięć pg. Przeszły też kontrole UI strings, LSP sync i testy skryptów. Testy nie używały produkcji ani prawdziwego LLM.

**Pomiar na pełnym indeksie F-004/T-002 (fałszywy LLM).** Tabela pokazuje udział wymaganych pól karty wypełnionych ze źródła. Reszta trafia do AI.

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

Wniosek: przy czasownikach zawsze brakuje części konstrukcji analitycznych, więc pełne pominięcie AI zdarza się rzadko. Oszczędność polega na mniejszej liczbie tokenów wyjściowych, czyli 20–73% pól mniej do wygenerowania. Zero wywołań występuje dla `complete` i `not_applicable`.

**Ograniczenia i przekazanie dalej.**

- Flaga jest domyślnie pusta, więc produkcja zachowuje się jak dotąd. Włączenie wymaga dostępnego indeksu F-004 (~1,83 GiB). Jego hosting nie jest jeszcze rozstrzygnięty.
- Wymagane są tylko pola, które zapisuje obecna karta (manifest `verbs` × `person_grids`). Sloty katalogu F-002 bez adresu na karcie przechodzą do [E-006/F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md), razem z rzeczownikami, przymiotnikami oraz czasownikami zh/vi. Przykłady takich slotów: de `konjunktiv_i`/`futur_ii`, en `future_continuous`, ar `jussive`, es `subjuntivo_perfecto`.
- ja/ko: źródło wypełnia pole tylko wtedy, gdy slot odpowiada jednemu polu karty. Komórki osób ko nie są zgadywane i trafiają do AI.
- Formy, co do których źródła są sprzeczne, nie trafiają do wyniku F-004. Kontrola liczy je jako brak.

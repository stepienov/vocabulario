# E-006/F-005/T-002 · Weryfikacja jakości i przydatności form

**Status:** `done` — lokalne zabezpieczenia i ocena próbek, bez gwarancji poprawności każdego słowa · **Priorytet:** po weryfikacji mapowania F-004 · **Feature:** [E-006/F-005](../README.md).

> **Zastąpione częściowo (6 XII 2026):** zasady „konflikt źródeł nie trafia do AI i pozostaje nierozstrzygnięty” oraz osłony dla konkretnych słów (`clore`, `falloir`, `ある`, `móc`, `pójść`, `potrafić`, `победить`, `lie`/`hang`) zastępuje decyzja właściciela: gdy źródła nie ustalą formy, decyduje AI, bez list wyjątków dla słów. Realizacja: [T-003](./T-003-ai-rozstrzyga-spory.md). Kompletna tabela lematu nie jest formą ustaloną dla znaczenia karty; powiązanie opisuje [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md). Poniższy opis to stan historyczny.

## Problem

T-001 sprawdza kompletność strukturalną, ale `complete` nie dowodzi poprawności językowej. Audyt 166 czasowników wykazał m.in. nieużywaną formę AI `je closais` dla `clore`, błędne rosyjskie `я побежу` dla `победить`, regułę tworzącą francuskie `en fallant` oraz niepełne wyniki pełnego AI dla rosyjskiego i portugalskiego brazylijskiego. Źródła i reguły również mogą zawierać dane nieprzydatne lub sprzeczne. Nie ma narzędzia automatycznie potwierdzającego semantyczną poprawność każdej odpowiedzi AI; prompt i walidacja strukturalna ograniczają ryzyko, ale nie są dowodem prawdziwości.

## Rezultat

Backend zachowuje pochodzenie form i rozdziela dane źródłowe od uzupełnień AI. Kwalifikowane źródła i reguły mają pierwszeństwo, a AI wypełnia wyłącznie ich rzeczywiste braki. Konflikt źródeł pozostaje jawny, nie jest wysyłany do AI i nie może zostać rozwiązany przez poprzednią odpowiedź AI. Odpowiedź AI może uzupełnić brak po przejściu walidacji strukturalnej; nie jest niezależnie zweryfikowana semantycznie i dokumentacja nie może twierdzić inaczej.

## Zakres

- zachowanie pochodzenia dla każdej formy: kwalifikowane źródło, reguła albo AI;
- jawne rozróżnienie: pole nie dotyczy słowa, znany brak formy, brak danych oraz nierozstrzygnięty konflikt źródeł;
- prompt AI ukierunkowany na dokładny lemat/POS, żądane cechy, standardową formę dla uczącego się i brak zgadywania; do istniejącego wywołania przekazywane są glosy karty, aby rozróżniać warianty zależne od znaczenia;
- walidacja struktury odpowiedzi, dokładnych kluczy, placeholderów i ograniczeń językowych; nie jest to semantyczny weryfikator;
- zachowanie wariantów zależnych od znaczenia zamiast arbitralnego wyboru, w tym przekazanie znaczenia karty do weryfikacji, jeśli jest potrzebne;
- wyłączenie konfliktowych pól z wartości, ponowień i odpowiedzi AI; pozostają jawnie nierozstrzygnięte i nie mogą dać `complete`;
- ograniczone ponowienia oraz jawny stan nierozstrzygnięty, bez wymyślania form i bez pętli;
- pierwsza weryfikacja czasowników z audytu T-001; rozszerzenie na pozostałe części mowy wymaga siatek i przebiegu F-006.

**Poza zakresem:** budowa automatycznego semantycznego weryfikatora dla wyników AI, zmiana siatek F-002, nowe źródła bez kwalifikacji F-003, naprawianie wcześniej zapisanych kart, UI. Statusy nauki nie są zmieniane: `learnable` nadal zależy od istniejących warunków nauki, a `ready` i zapis do wspólnego cache nie mogą uznać odmiany niekompletnej lub konfliktowej za kompletną.

## Przypadki wymagane

- `clore`: nie przyjmować `je closais` i podobnych form oznaczonych jako nieużywane;
- `победить`: nie przyjmować `я побежу`; poprawnie odróżnić formę nieistniejącą od braku danych;
- `falloir`: źródła sprzeczne — Larousse oznacza participe présent jako `inusité`, a CNRTL publikuje `fallant` i `en fallant`; nie wybierać formy automatycznie ani przez AI;
- `pt-br`: sprawdzić mapowanie aliasów, ponowienia i gotowość dla niepełnych lub niemapowalnych wyników, m.in. `fazer` i `ser`; liczba rozpoznanych kluczy nie jest liczbą wszystkich zwróconych form;
- warianty zależne od znaczenia: francuskie `passer`/`ressusciter`, angielskie `lie`/`hang`; AI dostaje glosy karty w tym samym wywołaniu. Dla `lie`/`hang` formy źródłowe nieprzypisane do znaczenia i ich pochodne nie wypełniają pól zależnych od sensu; przy braku glosy lub wielu glosach pola pozostają nierozstrzygnięte;
- japońskie zapisy z kanji: prompt żąda odczytu dokładnej formy, ale automatyczna kontrola odczytu potwierdza tylko zapis/kształt, nie jego leksykalną poprawność;
- japońskie `ある` / `有る` / `在る`: automatyczny koniugator podaje `あれる`, ale materiał dydaktyczny nie zaleca potencjału dla znaczenia egzystencjalnego; pole pozostaje nierozstrzygnięte i niewidoczne, bez deklaracji nieistnienia;
- polskie `móc`: nie prezentować jako użytecznej formy zwykłej odmiany formy oznaczonej jako nieużywana;
- polskie `pójść`: nie przypisywać mu rozkazującego `idź`/`idźmy`/`idźcie` od `iść`;
- polskie `potrafić`: dla przyszłości preferować proste `potrafię` zamiast spornego `będę potrafić`; imiesłowy wymieniane przez WSJP i kwestionowane przez PWN pozostają nierozstrzygnięte, a nie `absent`.

Pełny zakres dowodów i ograniczeń jest w [raporcie audytu](./T-001-sprawdzanie-i-uzupelnianie.md#szeroki-audyt-jakosci-4-xii-2026) i [kontroli celowanej](./T-001-sprawdzanie-i-uzupelnianie.md#kontrola-celowana-po-audycie-4-xii-2026).

## Kryteria akceptacji

1. Dla każdego pola zachowane jest pochodzenie. AI nie nadpisuje form ze źródeł/reguł i nie rozstrzyga konfliktów źródeł.
2. Konflikt źródłowy jest jawny, pozostaje brakującym/nierozstrzygniętym polem i nie może zostać zaliczony jako `complete`, także po ponowieniu ani przez odczyt starej odpowiedzi AI.
3. AI otrzymuje tylko pola bez kwalifikowanej formy lub reguły. Odpowiedzi są ograniczone do żądanych kluczy i walidowane strukturalnie; odpowiedź AI ma provenance `ai`.
4. Prompt zawiera glosy karty w tym samym istniejącym wywołaniu AI, zabrania zgadywania i używania formy podobnego lematu oraz pozostawia pole brakujące, gdy glosy nie wskazują jednego wariantu. Niepewność nie może być oznaczana jako nieistnienie formy.
5. Strukturalny status `complete` nie jest raportowany jako niezależne potwierdzenie poprawności semantycznej AI. Ryzyko AI-only jest jawnie opisane; ewentualna akceptacja jakości wymaga ręcznej próbki kontrolnej.
6. Testy automatyczne nie używają prawdziwego LLM. Ewentualny pomiar stagingowy musi mieścić się w zatwierdzonym limicie audytu 10 USD i nie może modyfikować produkcji.
7. Nie zmieniać warunków `learnable`, `ready`, importu ani kolejki bez odrębnej specyfikacji i testów.

## Zależności i blokady

- Zależy od siatek F-002, kwalifikacji źródeł F-003, zweryfikowanego mapowania F-004 i strukturalnej kontroli T-001.
- **Decyzje właściciela (4 XII 2026):** źródła sprzeczne pozostają nierozstrzygnięte i nie są pokazywane jako forma; AI jest źródłem brakujących danych, a nie narzędziem weryfikującym dane źródłowe. Nie budować osobnego semantycznego walidatora AI. Glosy karty są przekazywane do tego samego istniejącego wywołania; nie dodaje się wywołania AI.
- Jeśli nawet po przekazaniu glosów wiele sensów wymaga różnych form, obecny pojedynczy slot nie pozwala ich bezpiecznie rozdzielić: pole pozostaje brakujące zamiast arbitralnego wyboru. Dla `lie`/`hang` przyjęto zachowawczo brak gotowości również dla wielu glos mogących być synonimami; pojedyncza glosa sama nie stanowi gwarancji semantycznej poprawności AI. Obsługa wielu wariantów wymaga osobnej zmiany schematu/UI.
- F-004 ma lokalny odbiór mapowania, który nie potwierdza językowej poprawności całych paradygmatów. Pełny fallback wszystkich 14 języków z odmianą czasownika jest kontrolowany i zapisuje pochodzenie; próbki nie zastępują semantycznego dowodu dla całego słownictwa.

## Kontrola po poprawkach (5 XII 2026)

Po pierwszej próbce, w której AI ponownie podało `je closais` i `я побежу`, dodano wskazówki źródłowe do pełnego i gap promptu. W ścieżce z kontrolą siatki `clore` pozostawia wszystkie pola imparfait nierozstrzygnięte, a `falloir` pozostawia gérondif nierozstrzygnięty z powodu rozbieżności Larousse/CNRTL; żadne z tych pól nie jest przyjmowane od AI. Dla `победить` kontrolowana ścieżka zapisuje przyszłą formę 1. osoby jako `absent`, zgodnie z tabelą [Gramota](https://gramota.ru/meta/pobedit-131358).

Na stagingu powtórzono wyłącznie `clore` i `победить` (dwa wywołania, szacunkowo 0,0187075 USD). `clore` zakończyło się `partial`, bez sześciu pól imparfait. W pełnym AI dla `победить` model pominął pierwszą osobę czasu przyszłego i nie zwrócił `побежу` ani `победю`; w tym pomiarze był to tylko ręcznie sprawdzony wynik, nie status `absent`. Łącznie pierwsza i celowana próbka kosztowały około 0,136819 USD według `llm_usage`, nie faktura. Nie wdrażano stagingu ani nie zmieniano produkcji; rekordy przechowywania słów i payloadów AI były wyłączone.

Ukierunkowane testy lokalne przeszły: **401 passed**. Na tym etapie zadanie pozostało `verification_required`: próbka obejmowała tylko wybrane czasowniki i jeden nowy przebieg każdego problematycznego lematu. Nie potwierdzała wszystkich form, języków ani zmienności odpowiedzi AI.

Późniejsze zabezpieczenia obejmują również pełne AI dla `clore`, `falloir` i `победить` oraz nieprzypisane do znaczenia formy `lie`/`hang`. Próbka kontrolowana dla czterech znaczeń angielskich po zmianie zwróciła właściwe formy. Dawny problem niepełnego `pt-br` został zabezpieczony; koszty, dalsze poprawki i ograniczenia są w [najnowszej kontroli T-001](./T-001-sprawdzanie-i-uzupelnianie.md#ponowny-odbiór-lokalny-5-xii-2026).

## Próbka lokalna pt-br (5 XII 2026)

Na aktualnym lokalnym kodzie i manifeście `pt-br-1.1.0` wykonano po jednym rzeczywistym wywołaniu OpenAI dla `fazer` i `ser`, z pełną siatką 41 pól. Oba wyniki miały 41 rozpoznanych pól i strukturalny status `complete`, bez braków i nierozstrzygnięć. Wstępne porównanie z tabelami [Collins: fazer](https://www.collinsdictionary.com/conjugation/portuguese/fazer) i [ser](https://www.collinsdictionary.com/conjugation/portuguese/ser) nie wykazało różnic poza imperatywem `faze` dla `tu`; [Conjugação.com.br](https://www.conjugacao.com.br/verbo-fazer/) wymienia `faz` i `faze` jako warianty, podczas gdy Collins podaje `faz`.

Próbka kosztowała około **$0.03**; przed wywołaniami górna granica oszacowana dla obu razem była poniżej **$0.25**, przy lokalnym limicie próby **$1**. Test użył kodu lokalnego, nie zapisywał kart ani telemetrii do bazy i nie był testem stagingowym. Surowe wyniki pozostają w ignorowanym `.local/`. Dwa lemata i pojedyncze odpowiedzi nie potwierdzały szerokiej jakości ani powtarzalności, więc ówczesny status `verification_required` pozostał bez zmian.

## Końcowy przegląd jakości (5 XII 2026)

Po objęciu pełnego AI kontrolą siatki wykonano lokalną próbkę 15 przypadków z 14 języków. Odtworzenie jej odpowiedzi przez późniejszą kontrolę daje 14 wyników `complete` i jeden `partial` (`czytać`); wybrane formy porównano ze słownikami. Próba wykryła m.in. nieodpowiednie polskie `czytany`, a kolejne odpowiedzi także niepoświadczone `czytawszy` i `pisawszy`. Kontrola kształtu i kontekstu aspektowego odrzuca te znane nieprawidłowości, nie dowodząc ogólnej poprawności językowej.

W następnej próbce `pójść` dostało `idź` zamiast [poświadczonego przez WSJP](https://wsjp.pl/haslo/podglad/11657/pojsc/5066188/na-przemian) `pójdź`. Ponadto [WSJP](https://wsjp.pl/haslo/podglad/41449/potrafic/4917486/umiec) wymienia imiesłowy i złożony czas przyszły `potrafić`, podczas gdy [PWN](https://sjp.pwn.pl/poradnia/haslo/%3B11101.html) wskazuje ich nieporadność lub brak użycia, a [poradnia UW](https://poradniajezykowa.uw.edu.pl/porady/bede-potrafil/) zaleca prosty przyszły `potrafię`. Sam zapis `potrafiwszy` w słowniku nie dowodzi więc jego przydatności dla uczącego się.

Backend wymaga zgodnych ze wzorcem form dla tych konkretnych pól; sprzeczna forma ze źródła pozostaje nierozstrzygnięta, a nie jest poprawiana przez AI. Oba sporne imiesłowy `potrafić` pozostają nierozstrzygnięte i niewidoczne, bez twierdzenia, że nie istnieją. W końcowej próbie `pójść` i `robić` miały strukturalne `complete`, a `potrafić` — `partial` z prostą formą przyszłą i dwoma nierozstrzygniętymi imiesłowami. Szczegóły kosztu i przebiegu są w [T-001](./T-001-sprawdzanie-i-uzupelnianie.md#końcowa-kontrola-fallbacku-i-jakości-5-xii-2026).

To ręczna próbka wybranych słów i pól, nie semantyczna walidacja całej bazy ani gwarancja powtarzalności AI. Konflikty `clore`, `falloir`, egzystencjalnego `ある` i `potrafić` świadomie nie dają pełnej gotowości. Dalsza rozbudowa siatek, w tym arabskiego rozróżnienia rodzaju w 3. osobie liczby podwójnej, należy do F-006/F-007.

**Odbiór lokalny:** wykonano zabezpieczenia i sprawdzono opisane próbki; końcowe CI po ostatnich poprawkach przeszło. Wyniki testów oraz szacowany koszt całego audytu są w [końcowej kontroli T-001](./T-001-sprawdzanie-i-uzupelnianie.md#końcowa-kontrola-fallbacku-i-jakości-5-xii-2026). Zakończenie taska nie oznacza semantycznego zweryfikowania każdej formy AI ani zgody na wydanie.

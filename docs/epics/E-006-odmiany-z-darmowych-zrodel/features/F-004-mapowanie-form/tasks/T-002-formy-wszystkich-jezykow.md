# E-006/F-004/T-002 · Formy ze źródeł dla wszystkich języków

**Status:** `done` — lokalnie, bez aktywacji pipeline'u i deployu · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-004](../README.md).

## Cel

Dla wszystkich języków i części mowy z siatek [F-002](../../F-002-siatki-odmian/README.md) pobrać dostępne formy z podłączonych źródeł i przypisać je do właściwych pól aplikacji. Nie zakładać, że darmowe źródła wypełnią całą siatkę.

## Zakres i kontrakt

- Na podstawie wyników F-003/T-002 i T-003 oraz wstępnej kwalifikacji [F-003/T-004](../../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md) wybrać odpowiednie źródła podstawowe i dodatkowe, nie ograniczając się do pięciu już podłączonych w T-001. Tam, gdzie wybrano dalsze źródło nadające się do lokalnego użycia, rozszerzyć obsługę i testy zgodnie z kontraktem T-001: wersjonowanie, pochodzenie, bezpieczna aktualizacja, wyszukiwanie oraz jawne błędy. Wynik wyboru i powody pominięcia kandydatów zapisać przed implementacją. Istotne niejasności praw lub opłat blokują integrację tego źródła już teraz, nie dopiero wydanie.
- Przygotować konkretne zapytania do lokalnych danych lub wywołania wybranych narzędzi oraz mapowania tagów wybranych źródeł. Obsłużyć główne i dodatkowe źródła tam, gdzie zostały wybrane; nie powielać już uzyskanych form bez uzasadnienia. Źródło wyłącznie przez zewnętrzne API wymaga osobnej decyzji przed zmianą kontraktu lokalnej kopii; nierozstrzygnięte prawa lub inne blokady pozostają jawne.
- Uwzględnić wszystkie 16 kodów językowych, wszystkie części mowy i pola z siatek F-002, w tym odrębne `pt-br` i `pt-pt`. Dla każdego pola zapisać dostępne poprawnie oznaczone formy albo jawny brak źródła/formy. Nie wymagać form, których nie ma dla danego słowa.
- Gdy dane i zweryfikowane reguły pozwalają, tworzyć formy złożone bez AI. Nie dopowiadać nieznanej formy ani nie traktować nieznanego tagu, wariantu regionalnego czy homografu jako pasującego pola. Nieznane tagi raportować do przeglądu.
- Przekazywać dalej formy, ich klucze i pochodzenie w sposób pozwalający F-005 sprawdzić braki; wynik częściowy jest poprawnym wynikiem tego taska, nie dowodem pełnej odmiany.
- Przed kodowaniem na podstawie wyników F-003 oraz siatek F-002 zapisać wybór źródeł, mapowania, reguły i zestawy testowe dla języków. Jeśli nie ma odpowiedniego źródła, odnotować brak; nie wprowadzać płatnych źródeł ani zgadywanych form.

**Poza zakresem:** badanie źródeł — F-003; ponowna realizacja ukończonego pierwszego zakresu T-001; sprawdzanie i uzupełnianie braków przez AI — F-005; włączenie nowych części mowy na kartach — F-006; UI — F-007.

## Wybór i kontrakt przed implementacją — 29 XI 2026

Podstawa: ukończona [kwalifikacja F-003/T-004](../../../sources/wstepna-kwalifikacja-prawna-2026-11-29.md). Wybieramy dane i własne parsery, nie niezweryfikowane generatory ani ich zależności:

| Kod | Wybór do mapowania | Ograniczenie |
|---|---|---|
| `en` | MorphyNet EN | Nie wybieramy UniMorph EN z niejasną proweniencją; mapujemy poświadczone formy, nie zgadujemy stopniowania. |
| `de` | German-nouns + MorphyNet DE | CSV rzeczowników jest główny; dodatkowy TSV wymaga jawnych przypadków i cech. Nie mieszamy rodzajów/homografów. |
| `es` | UniMorph ES | Pełny istniejący TSV; odrzucamy niedopasowane klityki, nieznane tagi i nierozstrzygnięte warianty. |
| `fr` | MorphyNet FR | Prostszy przypięty TSV zamiast drugiego dużego importera GLAWI; GLAWI pozostaje zakwalifikowaną alternatywą, nie obowiązkowym importem. |
| `it` | Morph-it UD, wyłącznie `it_morphit_ud.tsv` | Nie importujemy plików NC ISDT; brak cechy pozostaje brakiem, nie domyślnym rodzajem/liczbą. |
| `ja` | UniMorph JA / te same dane J-UniMorph | Tylko czasowniki. Własna sprawdzona reguła plain past → te; bez kopiowania kamiya-codec. |
| `pl` | PoliMorf 0.6.7 | Własny czytnik gzip/TSV i tagów; bez natywnego Morfeusza ani nowej zależności runtime. |
| `pt-br`, `pt-pt` | Jawna luka regionalna | UniMorph PT pomijamy prawnie; MorphyNet PT jest wstępnie dopuszczony, ale nie dowodzi regionalności. Nie przypisujemy nieznanego wariantu do siatki. |
| `ar`, `hi`, `ko`, `ru`, `tr`, `vi`, `zh` | Brak wybranego źródła form do tego przebiegu | Zachowujemy konkretne blokady/niewybranych kandydatów; `invariant` wyłącznie zgodnie z manifestem. Nie korzystamy z płatnego API ani nierozstrzygniętych danych. |

Odczyt jest jawnie wywoływany z lokalnego indeksu; nie zmieniamy pipeline'u kart, gotowości ani liczby wywołań AI w tym tasku. Nowe źródła mają przypięte wersje i weryfikowane pełne artefakty. Aktualizacja zachowuje transakcje T-001 i pozostawia stare dane przy błędzie.

Wynik mapowania zawiera klucze istniejących slotów F-002, teksty form, wersję/hash/licencję/URL oraz identyfikatory rekordów i zastosowane reguły. Warunków nieznanych nie uznajemy za `not_applicable`; jawnie wykluczone sloty nie otrzymują form. Niejednoznaczne teksty dla tego samego slotu trafiają do konfliktów, nie do poprawnej formy. Nieznane tagi, kwalifikatory i brak informacji o wariancie są raportowane. Dostępne pola i jawne luki dla wszystkich 16 × 7 kombinacji opisuje indeks pokrycia, nie obietnica pełnego paradygmatu.

Własne reguły form złożonych ograniczamy do angielskich konstrukcji z poświadczonymi bazami i jawnie potwierdzoną stosowalnością. Nie wybieramy posiłkowego dla FR/DE/IT ani regionalnej formy PT bez danych. Dane źródłowe i oryginalne wyniki AI pozostają osobnymi warstwami; opis zmian i pochodzenie są zachowywane od pierwszego importu, a F-008 zapewni ich prezentację i notices przed wydaniem.

## Kryteria i testy

1. Istnieje tabela wszystkich 16 kodów × części mowy z F-002, pokazująca podłączone źródła, obsługiwane pola i jawne braki. Brak odmiany i brak danych nie są tym samym.
2. Dla każdej wybranej kombinacji źródło × język × część mowy testy porównują uzyskane formy i klucze z ręcznie przygotowanym wzorcem. Obejmują regularne i nieregularne słowa tam, gdzie występują, oraz nieznane słowo i wynik częściowy.
3. Testy sprawdzają homografy, błędne lub nieznane tagi, niedozwolone warianty i różnice `pt-br`/`pt-pt`. Niepoprawne lub niejednoznaczne dane nie stają się fikcyjną poprawną formą.
4. Dla każdej stosowanej reguły form złożonych testy wykazują poprawny wynik i zachowanie przy braku danych wejściowych. Wynik zachowuje pochodzenie form; błąd źródła nie jest maskowany jako brak.
5. Testy wykonują się na lokalnych syntetycznych fixture'ach bez produkcji i płatnego LLM. Przy braku prawa do publikacji danych fixture zawiera samodzielnie przygotowane przykłady.
6. Każde dodatkowo wybrane źródło ma testy importu, aktualizacji, odtwarzania po błędzie i wyszukiwania zgodnie z T-001; brak możliwości jego podłączenia lub użycia jest jawny.

## Zależności i dowody

- **Przygotowanie:** analiza i przypadki testowe mogą powstać wcześniej; dalszy wybór źródeł wymaga wyników [E-006/F-003/T-002](../../F-003-darmowe-zrodla/tasks/T-002-szerokie-wyszukanie-zrodel.md) oraz [E-006/F-003/T-003](../../F-003-darmowe-zrodla/tasks/T-003-testy-znalezionych-zrodel.md).
- **Implementacja i odbiór:** wyniki F-003/T-002–T-003, kwalifikacja [E-006/F-003/T-004](../../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md), siatki [E-006/F-002](../../F-002-siatki-odmian/README.md) oraz kontrakt i pierwsze źródła [E-006/F-004/T-001](./T-001-obsluga-zrodel.md). Nie wymaga ukończonego F-005; wynik jest sprawdzany na oczekiwanych formach.
- **Wykonano 29 XI 2026:** import, mapowania, testy i pełne lokalne artefakty opisano poniżej. Nie wdrożono danych ani nie zmieniono wywołań OpenAI.

## Implementacja i pokrycie

- [Importer i rejestr źródeł](../../../../../../backend/app/services/inflection_sources.py): dodatkowe MorphyNet EN/DE/FR, PoliMorf i Morph-it UD; przypięte rewizje, weryfikacja SHA-256, atomowa aktualizacja SQLite i notices od pierwszego importu. Pozostałe trzy wybrane źródła korzystają z importerów T-001.
- [Mapper](../../../../../../backend/app/services/inflection_mapping.py): `lookup_mapped_inflection(index, language, lemma, pos, features=..., source_ids=...)`. Odczytuje lokalne rekordy; nie odpytuje sieci ani LLM. Brak wybranego źródła jest jawną luką; brak lub uszkodzenie wybranego indeksu jest błędem, nie fikcyjnym OOV.
- Doprecyzowanie po porównaniu [E-006/F-005/T-001](../../F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md#porównanie-stagingowe-i-wykryte-problemy-4-xii-2026): MorphyNet DE może przypisać formy innego czasownika. Lokalny mapper odrzuca cały paradygmat czasownika tego źródła, jeśli zwykły bezokolicznik nie zgadza się z lematem; diagnostyka wskazuje przyczynę, a F-005 może uzupełnić braki przez AI. To zabezpieczenie nie dowodzi poprawności danych bez takiego bezokolicznika.
- `mapping_coverage()` zwraca tabelę wszystkich 112 kombinacji z `state`, `sources`, pełnymi `slots`, potencjalnie obsługiwanymi `supported_slots` i `limitation`. To lista możliwości mapowania, nie statystyka kompletności korpusu ani obietnica pełnej odmiany każdego słowa.
- `MappedInflection` przekazuje `forms`, `conflicts`, `issues`, `unavailable_slots`, `grid_version` i użyte źródła. Każda forma ma pochodzenie, rewizję, hash, licencję, URL, notices, rekord oraz regułę; `applicability=None` oznacza nierozstrzygnięte cechy słowa. Nie traktować tego jako dowodu pełnej stosowalności w F-005.
- Różne teksty w jednym polu są konfliktem i pozostają niedostępne do automatycznego zaliczenia. Identyczne teksty łączą dowody bez nadpisywania. `unavailable_slots` zawiera wszystkie niezapełnione pola, których nie wykluczono jawnie cechami; nieznany warunek nie staje się `invariant` ani `not_applicable`.

Macierz wyboru źródeł; **M** = MorphyNet danego języka, **G** = German-nouns, **U** = UniMorph, **P** = PoliMorf, **I** = wyłącznie Morph-it UD. **—** oznacza brak wybranego źródła, nie brak odmiany. Stan nieodmienności wynika wyłącznie z manifestu F-002.

| Kod | verb | noun | adj | adv | pron | det | num |
|---|---|---|---|---|---|---|---|
| `ar` | — | — | — | — | — | — | — |
| `de` | M | G + M | M | — | — | — | — |
| `en` | M | M | M | — | — | — | — |
| `es` | U | U | U | — | — | — | — |
| `fr` | M | M | M | — | — | — | — |
| `hi` | — | — | — | — | — | — | — |
| `it` | I | I | I | I | I | I | I |
| `ja` | U | — | — | — | — | — | — |
| `ko` | — | — | — | — | — | — | — |
| `pl` | P | P | P | P | P | — | P |
| `pt-br` | — | — | — | — | — | — | — |
| `pt-pt` | — | — | — | — | — | — | — |
| `ru` | — | — | — | — | — | — | — |
| `tr` | — | — | — | — | — | — | — |
| `vi` | — | — | — | — | — | — | — |
| `zh` | — | — | — | — | — | — | — |

### Obsługiwane pola i celowe luki

| Kod / POS | Mapowanie i ograniczenia |
|---|---|
| EN verb | Poświadczone `base_form`, `present_simple`, `past_simple`, `ing_form`, `past_participle`; 11 własnych konstrukcji continuous/perfect/will/going-to z wymaganymi bazami i potwierdzonymi warunkami. Bez uogólnienia nieregularnego `be` i bez conditional. |
| EN noun/adj | Liczba; poświadczone stopnie syntetyczne. Nie tworzymy `more/most` bez kwalifikacji słowa. |
| DE verb/noun/adj | Jawne osoby, czas/tryb i formy nieosobowe; przypadek/liczba rzeczownika; poświadczone stopniowanie. Nie dobieramy posiłkowego ani kontekstu deklinacji przymiotnika. Rodzaj/homograf wymaga cech lub pozostaje niejednoznaczny. |
| ES/FR/IT verb | Poświadczone formy proste i nieosobowe ze zgodnymi tagami; bez zgadywania posiłkowych i czasów złożonych. Odrzucone lub utracone oznaczenia klityk pozostają diagnostyką/konfliktem. |
| ES/FR/IT noun/adj | Liczba i jawna zgoda rodzaju/liczby; stopień tylko z odpowiadającym tagiem. Formy wymagające kontekstu, np. `bel/bei`, nie są wybierane arbitralnie. |
| IT adv/pron/det/num | Poświadczony stopień/formy z tagów; liczba zaimka przy formie lematycznej i funkcja tylko przy jawnym przypadku; zgoda określnika/liczebnika, jawny `NumType`. Dane często nie łączą różnych zaimków w jeden paradygmat. Brak informacji o akcentowaniu, funkcji klityki lub kontekście rodzajnika pozostaje luką. |
| JA verb | `jisho`, `masu`, `ta`, `nai`, `potential`, `imperative` przy dokładnie zgodnych tagach oraz własne plain past → `te`. Bez przenoszenia reguły na przeszłość grzecznościową. Inne POS bez wybranego źródła. |
| PL verb | `fin/bedzie/impt/inf` oraz samodzielna trzecia osoba przeszłości `praet` z rodzajem/liczbą i zgodnym aspektem. Bez składania pierwszej/drugiej osoby przeszłości, przyszłości analitycznej, warunkowego i imiesłowów. |
| PL noun/adj/adv | Przypadki/liczba; zgoda przymiotnika w stopniu równym; stopniowanie przysłówka. Synkretyzm tagów jest rozwijany, nieznane cechy odrzucane. Stopniowanie przymiotnika i gerundia zapisane pod lematem czasownika pozostają poza tym mapowaniem. |
| PL pron/num | Jawne przypadki, liczba i zgoda z rozpoznanych tagów; warianty akcentowane/przyimkowe i liczebnikowe nie są wybierane bez dowodu. Nieznane modyfikatory i nierozróżnione warianty są luką/konfliktem; liczebnik porządkowy i zbiorowy nie jest domyślnym `cardinal`. |
| Pozostałe kombinacje | Wszystkie pola są jawnie niezapełnione lub nieodmienne zgodnie z manifestem. PT BR/PT zachowują osobną blokadę niezweryfikowanej regionalności. F-005 rozstrzygnie stosowalność i uzupełni brakujące pola, nie ponawiając całego poprawnego wyniku. |

## Pełny import i pomiary lokalne

Pobrano i sprawdzono osiem pierwotnych pełnych artefaktów przypiętych w kwalifikacji, nie tylko próbki; tabela obejmuje też dwa dodane później segmenty ES. Poniżej liczba **przyjętych** rekordów po filtrowaniu POS; nie mylić jej z liczbą wierszy oryginału ani kompletnych paradygmatów.

| Źródło | Rekordy | Import [s] | SHA-256 pełnego artefaktu |
|---|---:|---:|---|
| `morphynet-eng` | 649 591 | 8,500 | `6295cd9a0e72e260298d8d80dc1e512e5d37ea44617dd2df6fbeef02f50bcc3f` |
| `morphynet-deu` | 485 445 | 3,000 | `a5715136406aa37e2b8aa7e1ad4e5f228bc4d9885fd0abe4f29950c4aa020c86` |
| `morphynet-fra` | 453 224 | 3,094 | `191f644875cd64cb0de7d5bf020dc1e4fa6fb7d4fb820c9c06bb8a24810b99b8` |
| `morphit-ud` | 479 008 | 2,531 | `38729f34bcf2897bd91cfa4ed59a46294fd55819a8aa057b594ca7800b958bf7` |
| `polimorf` | 6 281 974 | 35,344 | `e9b2633bf384b7a778bdb4d17dd4c8055b1d040da9f5113dae513718854216b2` |
| `unimorph-spa` | 1 196 224 | 7,234 | `7a165d4b44eb078d23964f3eee3813f5140c5df0ffab0143c806c562e67f8771` |
| `unimorph-spa-seg1` | 539 317 | 3,9 | `accad9db6e5f9b8a4691fc3aefc6af06ef30fbfc6a1b8d42950c8a08ce211f6a` |
| `unimorph-spa-seg2` | 749 983 | 4,3 | `135afd6bfad6c1e2774349cde2eba052a35c5d697e89ae92a526521ede83a057` |
| `unimorph-jpn` | 12 687 | 0,094 | `6ba4589cd43846c8afab5bdf5f4c498e03e32849f95c3e5c9840be2975d4b888` |
| `german-nouns` | 102 444 | 1,609 | `7b34ca76bb753fa5d3d2b683ecc987824ae874b375ac999a797074fafba2768e` |

Pierwotny import bez dwóch segmentów ES: **9 660 597 rekordów**, 210 116 502 B artefaktów i około 61,4 s pierwszych importów bez czasu pobrania. Po ponownym imporcie PoliMorf z pełnymi notices ówczesny indeks zajmował **1 763 332 096 B, około 1,64 GiB**. Pełne artefakty, indeks i szczegóły pomiarów są w ignorowanym `.local\e006-f4-t2`; nie są publicznym załącznikiem ani danymi użytkowników.

Pliki segmentacji dodano 29 XI 2026 podczas F-005/T-001. Główny plik `spa` nie zawiera kilku podstawowych czasowników: `tener`, `venir`, `poner`, `querer`, `escribir`, `recibir`, `recordar`. W tym samym commicie występują one w `spa.segmentations.part1/2`. Segmentacje obejmują 7209 lematów czasowników, a `spa` 6695. Każdy lemat z `spa` jest także w segmentacjach. Format `unimorph_seg` ma 4 kolumny, a separator `|` w tagach jest zamieniany na `;`. Dla 10 wspólnych czasowników (`hablar`, `ser`, `ir`, `hacer`, `estar`, `haber`, `decir`, `saber`, `vivir`, `comer`) mapowanie z segmentacji jest identyczne jak z `spa`: 0 różnic na 46–49 slotach. Po imporcie łącznie **10 949 897 rekordów**, 284 726 195 B artefaktów, a indeks zajmuje **1 964 367 872 B, około 1,83 GiB**. Weryfikator ponownie: 33/33.

Na Windows/Python 3.12 pierwsze odczyty z inicjalizacją manifestów zajmowały około 20–175 ms, dalsze badane odczyty około 1,5–6,5 ms. To pomiar pełnego indeksu lokalnego, nie Railway, SLA ani próba obciążeniowa. Koszt wolumenu stagingowego zaakceptowano w [T-003](./T-003-indeks-na-stagingu-railway.md); całkowity koszt infrastruktury należy ocenić przed produkcyjnym włączeniem. Brak aktywacji w F-005/F-006 oznacza brak nowych oszczędności z tego mappera na produkcji.

## Dowody testów

- [Testy mapowania](../../../../../../backend/tests/test_inflection_mapping.py), [importerów](../../../../../../backend/tests/test_inflection_sources.py) i [siatek](../../../../../../backend/tests/test_lsp_inflection_grids.py): końcowo **163 passed**. Syntetyczne, samodzielnie przygotowane fixture'y obejmują wybrane źródła/POS, pochodzenie, OOV, częściowy wynik, nieznane tagi, homografy, konflikty, warunki, warianty PT, uszkodzony indeks/payload, stare metadane i rollback nowych formatów. Wszystkie 11 konstrukcji EN oraz reguła JA (regularne i nieregularne wejścia, zakończenia `た/だ`) mają wzorce i przypadki brakujących/niewłaściwych wejść. Dodatkowo znane, ale niepasujące oznaczenia EN (np. przeczenie/subjunctive) oraz `to walk` nie wypełniają pól dodatnich ani bare infinitive.
- **Pełne rzeczywiste dane — odtwarzalnie:** [weryfikator](../../../../../../scripts/verify_inflection_mapping.py) zawiera ręcznie zapisane oczekiwania (bez danych źródeł) i sprawdza je na pełnym indeksie: `python scripts\verify_inflection_mapping.py --index <indeks> [--output raport.json]`. Wynik 29 XI 2026: **33/33**, 112 komórek pokrycia, 26 komórek ze źródłem zgodnych z macierzą powyżej, zero niezakwalifikowanych źródeł. Przykłady: EN `went/mice/better` oraz konstrukcje `am going`, `has gone`, `will go`, `are going to go`; DE `Häuser/gehe/besser`; ES `fui/casas/buena`; FR `mangeons/chevaux/belles`; IT `vado/uomini/bella/bene/io/due/la`; JA `行って/食べます`; PL `kota/czytasz/będę/dobrego/lepiej`.
- **Weryfikacja celowana (4 XII 2026):** po dodaniu pięciu oczekiwań F-004 weryfikator pełnego indeksu przeszedł **38/38** przypadków. Nowe przypadki obejmują DE `erlöschen` (odrzucenie złego paradygmatu), ES `freír` (zachowany konflikt `frías`/`frias`) oraz JA `食べる` i `来る`. Wynik potwierdza mapowanie/odmowę i jawny konflikt, nie poprawność każdej formy źródła.
- **Ponowny odbiór (5 XII 2026):** po dodaniu sześciu brakujących słów z listy F-003 weryfikator przeszedł **44/44** oczekiwań. Obejmuje oryginalny lemat każdej z 26 kombinacji ze źródłem i macierz 112 kombinacji; 86 pozostałych kombinacji nie ma wybranego źródła. Pochodzenie oczekiwanych form lub konfliktów potwierdzono dla 31 z 33 wybranych kombinacji źródło × język × POS. Dwie pozostałe to ES noun/adj w `unimorph-spa-seg2`: pełny indeks nie zawiera takich rekordów i weryfikator sprawdza to zapytaniem tylko do odczytu. PL `on` zachowuje konflikt `jemu/mu`, zamiast wybierać wariant bez kontekstu. Siedem ścieżek źródło → kontrola sprawdzono na tym indeksie z fałszywym LLM. Wynik nie dowodzi poprawności całych paradygmatów.
- Konstrukcje EN i rzeczownik PL `kot` wymagają cech słowa potwierdzonych wcześniej (w F-005); weryfikator podaje je jawnie. Bez rodzaju `kot` (PoliMorf: m1 i m2) zostaje bez formy z diagnostyką homografu — to także jest sprawdzany przypadek. Dla PL `ja` (`mię/mnie`) oraz `dwa` (`dwojga/dwu/dwóch`) sprawdzono dokładny zestaw konfliktów i brak zaliczonej formy. Każdy przypadek sprawdza też, że nieistniejący lemat nie daje form ani konfliktów.
- Niezależna kontrola pierwotnego indeksu przed dodaniem segmentów ES: SHA-256 pięciu nowych artefaktów w `.local\e006-f4-t2` policzono ponownie i zgadzają się z tabelą; tabela `sources` zawierała osiem pierwotnych źródeł (rewizja, licencja, URL, atrybucja), a liczby rekordów `forms` były z nimi zgodne. Indeks nie zawiera UniMorph EN/PT.
- [CLI importera](../../../../../../scripts/import_inflection_source.py) sprawdzono bez `--file`: rzeczywiste pobranie przypiętego MorphyNet EN, weryfikacja SHA-256 i import 649 591 rekordów. Ponowny import pełnego PoliMorf do wspólnego indeksu potwierdził aktualizację i zachowanie notices.
- [Pełna regresja CI](../../../../../../scripts/ci_check.py) przeszła na nowej, izolowanej lokalnej bazie PostgreSQL z `REQUIRE_PG_TESTS=1`: **1224 testy backendu + 4 testy skryptów**, UI strings (17 locale / 786 kluczy) i synchronizacja LSP (16 języków). Testów PG nie pominięto; klaster zatrzymano i usunięto.
- Po końcowym doprecyzowaniu odrzucania niepasujących form EN ponowiono wszystkie **163 testy zakresu**, Ruff i weryfikator pełnych danych, z wynikiem pozytywnym. To odrębna końcowa walidacja mappera, nie dodatkowy pełny przebieg CI. Sprawdzono też linki i whitespace dokumentów oraz zgodność wszystkich 112 komórek macierzy z kodem. Dane/indeks do następnego etapu pozostają w ignorowanym `.local`; odtwarza się je poleceniem importera i hashami z tabeli.

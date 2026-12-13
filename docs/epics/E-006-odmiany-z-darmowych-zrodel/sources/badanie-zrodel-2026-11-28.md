# Badanie źródeł odmiany — 2026-11-28

Dowód dla [E-006/F-003/T-001](../features/F-003-darmowe-zrodla/tasks/T-001-wyszukanie-i-testy-zrodel.md). Celem jest wskazanie kierunków dalszej pracy, **nie zatwierdzenie wdrożenia ani opinia prawna**. To badanie nie dowodzi pokrycia słownika ani pełnych paradygmatów dla żadnego języka.

**Uzupełnienie 29 XI 2026 — rosyjski:** [pymorphy3-dicts-ru deklaruje](https://pypi.org/project/pymorphy3-dicts-ru/) CC BY-SA 3.0 dla danych, a [jego projekt](https://github.com/no-plagiarism/pymorphy3-dicts) wskazuje pochodzenie rosyjskiego słownika z OpenCorpora. Jednocześnie [projekt słownika Zalizniaka](https://github.com/gramdict/zalizniak-2010#лицензирование) twierdzi, że komercyjne korzystanie z jego pochodnych, w tym OpenCorpora i pymorphy2, wymaga odrębnej licencji. To sprzeczne informacje o prawach, nie rozstrzygnięcie prawne: **nie kwalifikować pymorphy3/OpenCorpora do komercyjnego wydania bez wyjaśnienia pochodzenia konkretnego artefaktu i konsultacji F-008**. Poniższe wyniki techniczne pozostają ważne, lecz wcześniejsza deklaracja licencji nie wystarcza do potwierdzenia praw.

## Metoda i granice

- Zaczęto od [wcześniejszego zestawienia](./odmiany-i-zrodla-2026-11-27.md), a następnie szukano zbiorów i generatorów w repozytoriach projektów, PyPI, dokumentacji Wikimedia i stronach dostawców. Dla wybranych kandydatów sprawdzono dokumentację, pliki licencji oraz pochodzenie danych. To nie jest twierdzenie, że znaleziono wszystkie istniejące źródła.
- Ręcznie dobrano przykładowe lematy, również nieregularne, wieloznaczne i fikcyjne. Nie używano danych użytkowników ani płatnego modelu. Wynik generatora dla fikcyjnego słowa porównywano z potwierdzonym wpisem słownikowym.
- Dla Kaikki wykonano 109 żądań: po jednym przykładzie siedmiu kategorii dla 15 języków bazowych i cztery dodatkowe próby. Było 107 odpowiedzi 200 oraz dwa 404: fikcyjne hasło angielskie i arabski przysłówek. Sam 200 oznacza znalezienie pliku, **nie** znalezienie odpowiedniego POS ani odmiany. `pt-br` i `pt-pt` korzystały z tych samych danych `pt`; dwie dodatkowe próby rzeczowników nie wykazały rozdziału odmian.
- Wyniki analizowano oddzielnie według POS i tagów. Sprawdzenie `forms` wymaga odsiania metadanych tabel, romanizacji, innych zapisów i `error-unrecognized-form`; liczba elementów nie jest liczbą poprawnych form. Te same formy mogą należeć do kilku różnych slotów. Źródłowe kategorie `article`, `adnominal` i `pron` mogą odpowiadać aplikacyjnemu `det`, ale samo podobieństwo nie wystarcza do mapowania.
- UniMorph `eng`, `spa` i `por` czytano tylko do pierwszych 8 MB pliku; brak słowa w tej próbce **nie** oznacza, że nie ma go w całym zbiorze. Zbiory `pol`, `jpn`, `kor` oraz CSV German-nouns przebadano lokalnie w całości. Oceniono wybrane rekordy, nie rozkład pokrycia. Surowe wyniki i skrypty są lokalnie w ignorowanym `.local/e006-research/`; nie stanowią wymaganej zależności dokumentacji.
- Żaden z dostawców API nie został przetestowany obciążeniowo; nie ustalono SLA, opóźnień produkcyjnych ani kosztu infrastruktury lokalnej. Dostęp i licencję trzeba ponownie sprawdzić dla konkretnej wersji, plików i sposobu użycia. Żaden wynik nie zezwala na pomijanie walidacji lemma/POS/slotu ani rozróżnienia błędu źródła od braku form.

### Wykaz prób

Dla Kaikki kolejność kolumn odpowiada kategorii oczekiwanej przez aplikację, niekoniecznie POS w źródle. Sprawdzono po jednym słowie w każdej komórce:

| Kod | Verb | Noun | Adj | Adv | Pron | Det | Num |
|---|---|---|---|---|---|---|---|
| `ar` | كتب | كتاب | كبير | سريعًا | هو | ال | اثنان |
| `de` | gehen | Haus | schön | schnell | er | der | zwei |
| `en` | go | mouse | good | fast | he | the | two |
| `es` | comer | casa | bueno | bien | él | el | dos |
| `fr` | manger | cheval | beau | bien | il | le | deux |
| `hi` | जाना | लड़का | अच्छा | जल्दी | मैं | यह | दो |
| `it` | mangiare | uomo | bello | bene | lui | il | due |
| `ja` | 食べる | 猫 | 高い | 早く | 彼 | この | 二 |
| `ko` | 먹다 | 집 | 예쁘다 | 빨리 | 나 | 이 | 둘 |
| `pl` | czytać | kot | dobry | szybko | on | ten | dwa |
| `pt-br`, `pt-pt` | comer | casa | bom | bem | ele | o | dois |
| `ru` | читать | дом | хороший | быстро | он | этот | два |
| `tr` | gelmek | ev | güzel | hızlı | ben | bu | iki |
| `vi` | ăn | nhà | tốt | nhanh | tôi | này | hai |
| `zh` | 吃 | 猫 | 好 | 快 | 我 | 这 | 二 |

Dodatkowo: angielskie `book` i fikcyjne `vocabulariozzsyntheticnotaword`, portugalskie `ônibus` i `autocarro`. W `pt` są to te same żądania dla obu kodów aplikacji.

Pozostałe próby: osiem wyszukań Wikidata (`mouse`, `book`, `kot`, hiszpańskie i portugalskie `comer`, `食べる`, `我`, fikcyjne hasło); cztery lematy German-nouns (`Haus`, `Fahrrad`, `Maus`, fikcyjny wyraz); sześć pymorphy3 (`дом`, `кот`, `хороший`, `читать`, `печь`, fikcyjny wyraz); cztery Qutrub (`كَتَبَ`, `ضَرَبَ`, `قَالَ`, fikcyjny `زَقَخَ`); sześć Zemberek (`ev`, `kitap`, `gelmek`, `ben`, `yüz`, fikcyjny wyraz; dziewięć kombinacji morfemów); dziewięć MorphoBr (`autocarro`, `casa`, `ônibus`, `bom`, `bem`, `comer`, `falar`, `certo`, fikcyjny wyraz).

UniMorph pobierano po konkretnej rewizji, odczytując wiersze `lemma → forma → tagi`:

| Zbiór | Rewizja | Sprawdzone lematy | Zakres |
|---|---|---|---|
| `eng` | `66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b` | `eat`, `mouse`, `go`, fikcyjny wyraz | pierwsze 8 MB |
| `spa` | `b9655efb0e5ce0f99809badaa7f4e93017ab8430` | `orar`, `comer` | pierwsze 8 MB |
| `pol` | `021f30fde6529be8433ec2f0e41b062f1c694c4c` | `kot`, `dobry`, `czytać`, fikcyjny wyraz | cały plik `pol`, nie `pol.xz` |
| `por` | `fc2778e08e2da476d9d2f27f15f218b1cbb25ad5` | `comer`, `casa`, `bom` | pierwsze 8 MB |
| `jpn` | `ef6d7bf780d177d4b0802568cff45a76056396e5` | `食べる`, `行く`, `する`, fikcyjny wyraz | cały plik |
| `kor` | `35bbecb10a3045e24b783a6efd2202e844a1ba3d` | `먹다`, `예쁘다`, `돕다`, fikcyjny wyraz | cały plik |

## Wyniki i dostęp

### Kaikki / English Wiktionary

- [Opis zrzutów i licencji](https://kaikki.org/dictionary/rawdata.html), [opis ekstrakcji Wiktextract](https://github.com/tatuylonen/wiktextract). Próbowany zrzut enwiktionary: `2026-10-01`, ekstrakcja `2026-10-30`. Pliki językowe i pojedynczych słów są oznaczone przez dostawcę jako **deprecated**; nie należy projektować adaptera tak, jakby per-word JSONL było gwarantowanym oficjalnym API. Pełny surowy JSONL to około 2,9 GB gzip i potencjalnie duży indeks lokalny.
- Otwarte pobranie nie wymagało klucza ani konta; nie ustalono gwarantowanego limitu, SLA czy polityki produkcyjnych żądań per słowo. W razie użycia trzeba ustalić wersjonowany zrzut, aktualizacje, budżet miejsca i sposób obsługi awarii/rate limiting.
- Przykłady: angielskie `go → went/gone`, `mouse → mice`, polskie `kot → kota/koty`, `dobry → lepszy`, niemieckie `Haus → Häuser`, arabskie `كبير → كَبِيرَة/أَكْبَر`, japońskie `食べる → 食べた`. Kaikki zwróciło też homografy `book` jako rzeczownik i czasownik oraz `пол` jako rzeczownik i czasownik. Fikcyjnego angielskiego hasła nie znaleziono.
- Ograniczenia: `ten` występuje jako `pron`, `この` jako `adnominal`, a chińskie `我` zwróciło `character`, nie paradygmat zaimka. Rosyjskie i włoskie formy mogą mieć słownikowe akcenty; nie wolno automatycznie usuwać wszystkich znaków diakrytycznych. `error-unrecognized-form`, wpis bez poprawnego POS i wpis bez potrzebnego slotu nie są pewnym trafieniem.
- Wiktionary zasadniczo udostępnia treść na [CC BY-SA 4.0](https://en.wiktionary.org/wiki/Wiktionary:Copyrights), przy czym poszczególne materiały mogą mieć własną proweniencję i dodatkowe oznaczenia. Przed użyciem sprawdzić obowiązki autora/atrybucji, źródło danych, ewentualny share-alike i sposób prezentacji. Licencja narzędzia ekstrakcji nie zastępuje licencji danych.

### Wikidata Lexemes

- [Lexemes](https://www.wikidata.org/wiki/Wikidata:Lexicographical_data), [API](https://www.wikidata.org/w/api.php), [zrzuty](https://dumps.wikimedia.org/wikidatawiki/entities/) i [zasady licencji](https://www.wikidata.org/wiki/Wikidata:Licensing). Ustrukturyzowane dane Lexemes objęto CC0; inne przestrzenie nazw, znaki towarowe i zasady dostępu pozostają odrębne. Odczyt nie wymagał klucza ani konta. [Zasady API Wikimedia](https://www.mediawiki.org/wiki/API:Etiquette) wymagają uprzejmego klienta, identyfikacji i obsługi ograniczeń.
- Według [limitów Wikimedia](https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits) sprawdzonych 28 XI 2026 klient niezidentyfikowany ma limit 10 żądań/min, a nieuwierzytelniony bot ze zgodnym `User-Agent` — 200/min; dostawca zastrzega eksperymenty, zmiany i dodatkowe ograniczenia. Zaleca najwyżej trzy równoległe żądania i respektowanie `Retry-After` dla 429/503. Produkcyjny `User-Agent` powinien zawierać dane kontaktowe. Próby wyszukiwania były wykonywane co najmniej sekundę po sobie; nie ustalono, do której grupy dostawca zaklasyfikował tego klienta, ani nie uzyskano SLA.
- W próbach znaleziono m.in. `mouse`/`mice`, rzeczownikowe i czasownikowe `book`, `kot`/`kota`, hiszpańskie `comer` i japońskie `食べる` z formami i identyfikatorami cech. W wyszukaniu chińskiego `我` i fikcyjnego wyrazu nie znaleziono dokładnego wyniku. Odpowiedzi leksemów z 28 XI obejmowały m.in. `L230705`/rewizja `2558512472` i `L545`/rewizja `2381956049`. Leksemy mogą mieć ten sam zapis i różne POS; identyfikatory cech trzeba mapować, a wiele leksemów może odpowiadać zapytaniu.
- Zrzut lokalny jest możliwy, ale jego wielkości dla potrzeb aplikacji, selekcji i częstotliwości aktualizacji nie zmierzono. API i zrzut to kandydaci do F-004, nie dowód kompletności.

### UniMorph — dane różne dla każdego zbioru

- [Katalog zbiorów](https://github.com/unimorph), schemat tagów w [repozytorium projektu](https://github.com/unimorph/unimorph). Pobrano pliki ze wskazanych repozytoriów bez konta/klucza; lokalna kopia i indeks są technicznie możliwe. Stałego limitu ani SLA pobierania nie ustalono.
- Próbki `eng`: `go → went`, `eat → ate/eaten`, `mouse → mice`; `spa`: `orar → oro/orado`; `por`: `comer → como/comido`; `pol`: `kot → kota/koty`, `dobry → dobra`, `czytać → czytam`; `jpn`: `食べる`, nieregularne `行く` i `する`; `kor`: `먹다 → 먹어요`, `예쁘다 → 예뻤어요`, `돕다 → 도와요`. W pełnym `pol` nie znaleziono `lepszy` przy lemacie `dobry`; nie zastępuje to oceny całego języka. Fikcyjnego słowa nie było w pełnych plikach `pol`, `jpn`, `kor` ani w obciętych próbkach pozostałych. Angielskie `eat` ma w próbce tagi `N` i `V`; koreańskie `가다` zawiera wpisy `N;TOP` i `V`, których znaczenie wymaga sprawdzenia, nie automatycznego scalenia. W próbce `spa`/`por` i pełnym `pol`/`jpn` nie znaleziono homografu różnych podstawowych POS. `comer` nie było w próbce `spa`, a `casa` i `bom` w próbce `por`: obcięte pliki nie pozwalają z tego wnioskować o całym zbiorze.
- [Angielski](https://github.com/unimorph/eng), [hiszpański](https://github.com/unimorph/spa) i [portugalski](https://github.com/unimorph/por) wskazują CC BY-SA 3.0; [japoński](https://github.com/unimorph/jpn) wskazuje CC BY 4.0. [Polski](https://github.com/unimorph/pol) ma odrębne źródła: badany plik `pol` pochodzi z Wiktionary, natomiast opis SGJP i CC BY-SA 3.0 odnosi się do osobnego `pol.xz`. Dla [koreańskiego](https://github.com/unimorph/kor) README nie ustala licencji danych — przed użyciem konieczne jest jej wyjaśnienie.
- Tag UniMorph nie zawsze odpowiada bezpośrednio slotowi produktu. Dane `por` nie dowiodły rozróżnienia BR/PT; nie wolno obiecywać regionalności na podstawie samego kodu wejściowego.

### German-nouns

- [Repozytorium i pochodzenie](https://github.com/gambolputty/german-nouns), badana rewizja `da71a2bc519b952b28c9b0b80971cff6efb508f6`: pełny CSV, 102 444 wiersze. `Haus → Häuser/Häusern`, `Fahrrad → Fahrräder`, `Maus → Mäuse`; fikcyjnego hasła nie było. Ograniczenie do rzeczowników samo nie rozstrzyga homografów wewnątrz tego POS.
- Pobranie bez klucza; można utrzymywać wersjonowaną kopię lokalną. Dane pochodzą z Wiktionary, projekt deklaruje CC BY-SA 4.0. Przed integracją sprawdzić atrybucję i warunki dla dokładnego artefaktu; nie przyjmować, że licencja kodu obejmuje automatycznie dane.

### pymorphy3 — rosyjski

- [Kod i dokumentacja](https://github.com/no-plagiarism/pymorphy3), wersja `2.0.6`; kod MIT, użyty [słownik rosyjski](https://pypi.org/project/pymorphy3-dicts-ru/) deklaruje CC BY-SA 3.0. Narzędzie i słownik działają lokalnie, bez klucza i limitu API; przed dystrybucją i użyciem wyników sprawdzić warunki danych.
- `дом`, `кот`, `хороший`, `читать` zwróciły odmiany; `печь` ma analizę rzeczownika i czasownika. Fikcyjne słowo otrzymało przewidywane formy z `is_known=False`. **Generowanie nie dowodzi istnienia słowa:** trzeba sprawdzić słownik, POS, cechy i niejednoznaczność. Test nie rozstrzyga jakości wszystkich paradygmatów.

### Qutrub / libqutrub — arabski

- [Repozytorium](https://github.com/linuxscout/qutrub), badany pakiet `1.2.4.1`; [plik licencji projektu](https://github.com/linuxscout/qutrub/blob/master/COPYING) zawiera GPL v2. Wersję licencji, pochodzenie danych, obowiązki przy planowanej integracji i możliwość utrzymania trzeba rozstrzygnąć w F-008 przed decyzją o użyciu. Biblioteka lokalna nie wymaga klucza ani limitu API.
- `كَتَبَ`, `ضَرَبَ`, `قَالَ` wygenerowały oczekiwane formy; do generowania potrzebna jest m.in. wokalizacja i klasa czasu przyszłego. Narzędzie zwróciło także 107 form fikcyjnego rdzenia, więc nie jest dowodem istnienia hasła ani poprawnej interpretacji bezwokalizowanego homografu. Wymaga wiarygodnego źródła cech wejściowych i testów ekspertów.

### Zemberek NLP — turecki

- [Repozytorium](https://github.com/ahmetaa/zemberek-nlp), [morphology README](https://github.com/ahmetaa/zemberek-nlp/blob/master/morphology/README.md), artefakt `0.20.1`, Java. Kod deklaruje Apache 2.0; pochodzenie i prawa do dołączonego słownika wymagają osobnego sprawdzenia. Badany artefakt wymagał co najmniej JDK 21; użyto lokalnego JDK 25. Nie było klucza ani limitu API.
- Potwierdzono `evler/eve/evim`, `kitabı`, `geliyorum/geldi`, `bana`; `yüz` występowało jako rzeczownik i liczebnik, fikcyjne słowo nie miało wpisu. README opisuje również analizy tworzone dla nieznanych tokenów: aplikacja musi odróżniać wpis słownikowy od `isRuntime()`/`Runtime`. Integracja Java z backendem Python, koszty procesu i aktualizacje nie zostały zaprojektowane.

### MorphoBr — portugalski

- [Repozytorium](https://github.com/LR-POR/MorphoBr/tree/ccd83dbaf6e10c572a085394086388581da0561f) deklaruje Apache 2.0, ale [wskazuje źródła](https://github.com/LR-POR/MorphoBr/blob/ccd83dbaf6e10c572a085394086388581da0561f/README.md#sources), w tym FreeLing/LABEL-LEX. [FreeLing opisuje portugalski słownik LABEL-LEX jako GPLv3](https://github.com/TALP-UPC/FreeLing/blob/master/COPYING). Ta rozbieżność **wymaga wyjaśnienia pochodzenia i konsultacji**, nie jest sama w sobie dowodem naruszenia ani zgodą na użycie.
- Próbki lokalnych słowników potwierdziły formy rzeczowników i przymiotnika; dla przysłówka `bem` znaleziono tylko samo hasło, bez stopniowania. `certo` wystąpiło z tagami `N` oraz `ADV`; fikcyjnego słowa nie było w siedmiu pobranych plikach, co nie dowodzi jego braku w całym zbiorze. `comer` i `falar` nie wystąpiły w badanych plikach form; czasowniki częściowo powstają z reguł Foma, którego nie było w środowisku, więc pełnego generatora nie testowano. Nie potwierdzono rozróżnienia BR/PT. Dostęp repozytorium bez klucza; możliwa kopia, ale przed nią trzeba ustalić prawo do użycia konkretnych danych i narzędzi.

### Kandydaci zablokowani lub niewłączeni do prób wykonawczych

| Kandydat | Warunki i konkretna przyczyna | Dalszy krok |
|---|---|---|
| [Morfeusz 2 / SGJP](https://morfeusz.sgjp.pl/) — PL | Import natywnej biblioteki został zablokowany przez Windows Application Control; pierwotna strona licencji była niedostępna. Nie potwierdzono aktualnej licencji konkretnych danych i kodu. | Sprawdzić warunki oraz wykonać próbę tylko w środowisku dopuszczonym przez właściciela i politykę. Nie obchodzić blokady. |
| [verbecc](https://github.com/bretttolbert/verbecc) — czasowniki wielu języków | Import zależności `_openmp_helpers` zablokowała Windows Application Control. Deklarowana licencja projektu nie rozstrzyga praw do wszystkich słowników/zależności. | Wyjaśnić licencje i powtórzyć próbę w dopuszczonym środowisku. |
| [mlconjug3](https://github.com/Ars-Linguistica/mlconjug3) — wiele języków | Wspólne środowisko miało konflikt wersji NumPy z verbecc; próbę oddzielnego środowiska przerwano po wykryciu blokad systemowych. Dane/model i ich prawa nie zostały zatwierdzone. | Ustalić zależności i licencje, następnie testować wyłącznie w dopuszczonym środowisku. |
| [LemmInflect](https://github.com/bjascob/LemmInflect) — EN | Po instalacji pakietu odkryto dodatkowe warunki dotyczące danych NIH SPECIALIST; pakietu nie uruchomiono. | Sprawdzić dokładny [regulamin danych](https://lhncbc.nlm.nih.gov/LSG/Projects/lexicon/current/web/termsAndConditions.html) i uzyskać decyzję właściciela przed użyciem. |
| [JMdict/EDRDG](https://www.edrdg.org/edrdg/licence.html) i [jconj](https://github.com/yamagoya/jconj) — JA | EDRDG opisuje obowiązki aktualizacji, odpowiedzialność i indemnizację, a użycie danych oznacza przyjęcie warunków; `jconj` wykorzystuje tabele JMdictDB, a licencja repozytorium nie została jednoznacznie ustalona. Danych JMdict nie pobierano ani nie używano. | Zgoda właściciela po ocenie dokładnych warunków i praw do konkretnych tabel; dopiero potem ewentualne próby. |
| [korean_conjugation](https://github.com/max-christian/korean_conjugation/blob/master/COPYRIGHT) — KO | Projekt deklaruje AGPL-3.0-or-later; jego użycie i potencjalne obowiązki dla planowanego serwera nie zostały ocenione. Nie uruchamiano. | Ocena F-008 i decyzja o dopuszczalności przed testem/integracją. |

## Macierz wstępna: 16 kodów × 7 kategorii

To **mapa ręcznie sprawdzonych przykładów i luk**, nie miara pokrycia. `K` = Kaikki, `W` = Wikidata, `U` = UniMorph, `D` = German-nouns, `P` = pymorphy3, `Q` = Qutrub, `Z` = Zemberek, `M` = MorphoBr. Zapis `K`, `W` itd. oznacza, że w badanym przykładzie znaleziono co najmniej jedną odpowiednią formę/analizę; nie oznacza kompletności ani gotowości do użycia. `K?` oznacza kandydata z nieodpowiednim POS, samymi wariantami/zapisami lub brakiem potrzebnej formy. `?` to nadal luka. `—` oznacza, że w tym języku i kategorii nie przewiduje się ogólnego paradygmatu dla badanej klasy, a nie że każde konkretne słowo nigdy się nie zmienia. Warunkowe stopniowanie analityczne oznaczono `an.` — w próbach nie potwierdzono dla niego dostawcy.

| Kod | Verb | Noun | Adj | Adv | Pron | Det | Num |
|---|---|---|---|---|---|---|---|
| `ar` | K, Q | K | K | K? | K | K? | K |
| `de` | K | K, D | K | K? | K | K | — |
| `en` | K, W, U | K, W, U | K | K | K | K? | — |
| `es` | K, W, U | K | K | K | K? | K | — |
| `fr` | K | K | K | K | K | K | — |
| `hi` | K | K | K | K? | K | K | — |
| `it` | K | K | K | K | K? | K | — |
| `ja` | K, W, U | — | K | K? | K? | — | ? |
| `ko` | K, U | — | K, U | K? | K? | — | K? |
| `pl` | K, U | K, W, U | K, U | K | K | K? | K |
| `pt-br` | K, W, U | K, M | K, M | K | K? | K | K |
| `pt-pt` | K, W, U | K, M | K, M | K | K? | K | K |
| `ru` | K, P | K, P | K, P | K? | K | K? | K |
| `tr` | K, Z | K, Z | K? | K? | K, Z | K? | — |
| `vi` | — | — | an. | an. | K? | — | ? |
| `zh` | — | — | an. | an. | ? | — | ? |

Oznaczenia `—` i `an.` nie są decyzją o `not_applicable` dla całej części mowy: konkretny wyraz może wymagać wariantów leksykalnych, konstrukcji lub przykładów; niektóre liczebniki mają rodzaj lub przypadek, choć inne są nieodmienne. `pt-br`/`pt-pt` powtarzają te same próby źródła `pt`, **nie** dowód rozróżnienia regionalnego. Kategoria `det` dla języków bez rodzajnika jest tu skrótem potrzeby użytkowej, a nie twierdzeniem, że język nie ma żadnych określników.

## Ocena kandydatów

| Ocena na potrzeby dalszych prac | Źródła | Uzasadnienie |
|---|---|---|
| Kwalifikują się do dalszych prób z zastrzeżeniem realizacji znanych warunków | Wikidata; German-nouns; UniMorph `eng`, `spa`, `por`, `jpn` | Zbadano przykłady i dostawcy deklarują licencje danych. To nie zatwierdza jeszcze wydania ani sposobu spełnienia atrybucji/share-alike. |
| Wymagają wyjaśnienia | pymorphy3 ze słownikiem RU; Kaikki; UniMorph `pol`, `kor`; Qutrub; Zemberek; MorphoBr; kandydaci zablokowani w tabeli powyżej | Niezależnie od trafień pozostają wskazane problemy z proweniencją, licencją, dodatkowymi warunkami, dostępem lub testem. Nie traktować ich jako zatwierdzonych do komercyjnego użycia. |

Wynikiem poszukiwań nie jest automatyczne odrzucenie źródeł: każdy zablokowany kandydat ma wskazany warunek dalszej oceny. Żadne z tych źródeł nie wymagało uzyskania klucza, rejestracji ani karty do **wykonanych** odczytów i prób lokalnych; nie sprawdzano ewentualnych innych usług lub planów płatnych tych dostawców.

### Priorytety dalszych prób według języka

„Podstawowy” oznacza pierwszy kandydat do **dalszej oceny**, nie zatwierdzony dostawca całego języka. Kody i zastrzeżenia są takie jak w macierzy; nie rozciągamy wyniku na niesprawdzone POS. Kaikki oraz UniMorph mogą wymagać najpierw wyjaśnienia praw do konkretnych danych, a rozmiar i koszt indeksów wszystkich źródeł pozostają do pomiaru.

| Kod | Kandydat podstawowy | Kandydaci dodatkowi / jawna luka |
|---|---|---|
| `ar` | K | Q dla czasowników, z zastrzeżeniami GPL i wymaganych cech wejściowych; przysłówki bez potwierdzonego źródła |
| `de` | K | D dla rzeczowników; osobne źródło stopniowania przysłówków niepotwierdzone |
| `en` | K | W i U dla wybranych czasowników/rzeczowników |
| `es` | K | W i U dla wybranych czasowników |
| `fr` | K | brak innego źródła potwierdzonego tymi próbami |
| `hi` | K | brak innego źródła potwierdzonego tymi próbami |
| `it` | K | brak innego źródła potwierdzonego tymi próbami |
| `ja` | K | U i W dla wybranych czasowników; przysłówki i zaimki bez potwierdzonego źródła |
| `ko` | K | U dla wybranych czasowników i przymiotników, po wyjaśnieniu licencji; pozostałe luki w macierzy |
| `pl` | K | W dla rzeczownika, U dla badanych czasownika/rzeczownika/przymiotnika po wyjaśnieniu praw do pliku |
| `pt-br` | K | W i U dla czasownika, M dla rzeczowników/przymiotników po ocenie praw; brak potwierdzonego rozdziału BR/PT |
| `pt-pt` | K | W i U dla czasownika, M dla rzeczowników/przymiotników po ocenie praw; brak potwierdzonego rozdziału BR/PT |
| `ru` | K | P po ocenie warunków słownika; stopniowanie przysłówków wymaga dalszej kontroli |
| `tr` | K lub Z | Z dla badanych czasownika/rzeczownika/zaimka po ocenie danych i integracji; stopniowanie bez potwierdzonego źródła |
| `vi` | brak potwierdzonego źródła badanych form | K jako trop wymagający dalszej oceny wariantów i konstrukcji |
| `zh` | brak potwierdzonego źródła badanych form | K zwracał wpisy znaków, W nie znalazło dokładnego `我`; potrzebne dalsze badanie zaimków i konstrukcji |

W, K, U i D udostępniają zrzuty lub pliki, które technicznie można zindeksować lokalnie; P, Q i Z są narzędziami lokalnymi, a M zbiorem/regułami lokalnymi. To nie przesądza o prawie do skopiowania konkretnych danych, wymaganiach infrastruktury ani aktualności przyszłego zrzutu.

## Wnioski dla kolejnych zadań

1. **F-004:** jako pierwszych kandydatów zbadać wersjonowane Wikidata i Kaikki oraz, dla konkretnych języków, German-nouns, odpowiednie pliki UniMorph, pymorphy3 i Zemberek. Tam, gdzie brak dowodu praw do danych lub są dodatkowe warunki, integracja pozostaje zablokowana do F-008. Dla japońskiego badany UniMorph dotyczy czasowników, nie całej siatki.
2. **F-002/F-004:** dobrać reprezentatywny korpus i mierzyć pokrycie **slotów**, nie liczbę odpowiedzi HTTP ani wygenerowanych form. Dodać przypadki nieregularne, brak, błędny POS, homograf, różne zapisy, dialekt i częściowy wynik. Przy mieszaniu źródeł zachować pochodzenie i nie scalać przypadkowych analiz.
3. **F-005/F-006:** dla luk, form analitycznych i braku rozróżnienia BR/PT potrzebny będzie jawny mechanizm niepewności/fallbacku z walidacją i limitem kosztu. Wynik generatora bez potwierdzonego leksemu nie może udawać trafienia.
4. **F-008:** właściciel/prawnik rozstrzyga akceptację licencji, atrybucji i obowiązków dla konkretnego źródła, pliku, wersji i sposobu użycia. Decyzja o przyjęciu dodatkowych warunków EDRDG/NIH nie została podjęta.

Niniejszy raport wykonuje badanie F-003/T-001. Nie implementuje adapterów, nie importuje słowników do aplikacji i nie zastępuje testów jakości ani decyzji prawnych.

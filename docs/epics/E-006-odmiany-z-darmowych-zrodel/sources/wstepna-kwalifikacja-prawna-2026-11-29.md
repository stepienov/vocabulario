# E-006/F-003/T-004 — wstępna kwalifikacja praw i kosztu, 29 XI 2026

## Decyzja przed implementacją

**Do lokalnej implementacji można wybrać teraz:** UniMorph ES/JA i German-nouns, MorphyNet EN/DE/ES/FR/IT/PT, tekstowy PoliMorf 0.6.7, indeksy `polish-inflection-data 2026.6.28`, GLAWI `work` 2016 oraz Morph-it UD **S121**. J-UniMorph `jpn` S181 jest kwalifikującym się oryginałem tego samego pliku JA, nie dodatkowym niezależnym słownikiem. Wikidata Lexemes ma wystarczającą kwalifikację praw do lokalnego importera; wskazany zrzut trzeba jeszcze pobrać i sprawdzić przed importem.

**UniMorph EN i PT:** mimo jawnej deklaracji BY-SA 3.0 pozostają niewybrane/blokowane do doprecyzowania pochodzenia konkretnego zbioru; odczytane README podaje jedynie „Wikipedia”. Do nowego mapowania użyć odpowiednich, opisanych jako ekstrakcja Wiktionary plików MorphyNet zamiast opierać wybór na niezweryfikowanym dopowiedzeniu upstream. Nie jest to stwierdzenie nielegalności UniMorph.

To kwalifikacja **konkretnych danych i opisanych sposobów użycia**, nie bezwarunkowa zgoda na każde wydanie aplikacji, każdy plik w rodzinie ani każdy generator. Implementacja od początku zachowuje pochodzenie, licencję, wersję, hash i obowiązki wskazane niżej. Nie trzeba obowiązkowej opinii kancelarii dla każdej jawnej otwartej licencji.

**SPECIALIST:** prawa i bezpłatność są wystarczająco opisane, ale nie wybieram go do automatycznego użycia teraz: jego własne warunki stanowią, że użycie oznacza akceptację. W tym badaniu nie zaakceptowano warunków w imieniu właściciela. Konkretnym warunkiem uruchomienia jest decyzja właściciela o użyciu na tych warunkach, nie domniemany zakaz komercyjny ani obowiązkowe zatwierdzenie przez prawnika.

**Poza wyborem:** MorphyNet RU i inne źródła z nierozstrzygniętymi podstawowymi prawami/proweniencją. Nie integrować ich z obietnicą wyjaśnienia dopiero w F-008. Brak pewności nie jest dowodem nielegalności.

## Zakres dowodów

- Wejście: [katalog 236 pozycji](./katalog-zrodel-2026-11-29.md) i [raport prób T-003](./raport-testow-zrodel-2026-11-29.md). Wyniki jakości/pokrycia z tamtego raportu pozostają osobnym dowodem.
- Ponownie odczytano publiczne README na przypiętych commitach, oficjalne strony licencji/wydania i licencje wewnątrz dokładnych wheelów S247. Wheele odczytano jako ZIP w pamięci, bez instalacji lub wykonania kodu.
- SHA-256 pięciu istniejących pełnych plików obliczono ponownie z lokalnych artefaktów. SHA-256 obu wheelów S247 porównano z metadanymi PyPI i pobranymi bajtami. Hash PoliMorf/GLAWI/SPECIALIST pochodzi z wcześniejszej pełnej próby T-003, nie z nowego pełnego pobrania. W PoliMorf dodatkowo odczytano początek oficjalnego gzip.
- Nie zakładano kont, nie klikano akceptacji, nie używano płatnych API ani danych użytkowników; nie obchodzono blokad. Nie pobierano ponownie dużych zbiorów bez potrzeby.
- Jest to ograniczone badanie źródeł publicznych, **nie opinia prawna**, gwarancja tytułu prawnego każdego wpisu ani pomiar faktycznej oszczędności.

## Warunki wspólne i granica danych/kodu

1. **Bez płatnego zamiennika OpenAI:** poniższe dane można pobrać bez opłaty licencyjnej i bez płatnych żądań. Docelowy lookup działa lokalnie. Pozostają koszty dysku, transferu, budowania indeksu i utrzymania. Spadek całkowitego kosztu OpenAI trzeba wykazać liczbą pominiętych wywołań/tokenów, nie liczbą nowych dostawców.
2. **Kod importera jest osobny od danych.** Sam odczyt CC BY-SA przez własny parser nie nakazuje publikacji kodu aplikacji. Nie kopiować niezweryfikowanych skryptów ekstrakcji; kwalifikacja danych nie daje automatycznie praw do generatora ani zależności.
3. **CC BY-SA:** lokalne kopiowanie i przekształcanie jest dozwolone. Konserwatywnie traktować wybrane/znormalizowane tabele form i ich indeksy jako pochodne dane. Przy udostępnianiu danych/pochodnych realizować atrybucję, oznaczenie zmian i ShareAlike; nie nakładać ograniczającego EULA/DRM na licencjonowaną część. Sama wewnętrzna modyfikacja nie tworzy obowiązku publikacji całej aplikacji ani nieużywanego wewnętrznego zbioru. Udostępnienie form w API/UI/eksporcie nie może usuwać ich informacji licencyjnej.
4. **Źródło + AI:** rozdzielić identyfikowalne warstwy, źródła rekordów i oryginalne wyniki AI. Agregacja nie zmienia automatycznie licencji niezależnego kodu/tekstu AI, ale nazwanie scalonego, zmodyfikowanego zbioru „agregacją” nie znosi praw do danych źródłowych. Poprawki AI do tabeli pochodnej nie „oczyszczają” jej z ShareAlike. Wspólna pochodna CC BY-SA 3.0/4.0 może korzystać z BY-SA 4.0 zgodnie z §4(b) wersji 3.0; zachować notices obu oryginałów. Nie zmieniać oznaczenia niezmienionych oryginałów 3.0 na 4.0.
5. **Atrybucja:** dla każdego importu zachować nazwę zbioru, podanych autorów/dostawcę, źródło upstream, przypięty URL/rewizję, licencję i notices oraz opis zmian (filtr POS, mapowanie tagów, normalizacja, indeksowanie). Udostępniając dane, dołączyć właściwe notices/licencje i dostępne dla odbiorcy informacje o źródłach; sam prywatny manifest nie wystarczy.
6. **BSD-2-Clause:** można używać komercyjnie, kopiować, zmieniać i redystrybuować, bez ShareAlike. Zachować copyright, oba warunki i disclaimer w źródłach oraz materiałach towarzyszących dystrybucji binarnej/indeksu. „All rights reserved” przed tekstem zezwolenia BSD nie unieważnia tego zezwolenia.
7. **CC BY 4.0:** bez ShareAlike, z atrybucją, notices, linkiem licencji i oznaczeniem zmian przy udostępnianiu. **CC0:** bez obowiązku atrybucji/ShareAlike wynikającego z CC0; proweniencja nadal potrzebna operacyjnie.

Podstawy: [CC BY-SA 3.0, zwłaszcza §3–4](https://creativecommons.org/licenses/by-sa/3.0/legalcode.en), [CC BY-SA 4.0, §2–4](https://creativecommons.org/licenses/by-sa/4.0/legalcode.en), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode.en), [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/legalcode.en). Licencje nie gwarantują praw do materiału, którego licencjodawca nie był uprawniony udostępnić; ocenę oparto na deklaracji wydawcy, wskazanej proweniencji i braku ustalonego konfliktu dla wybranych artefaktów, nie na założeniu, że każdy pojedynczy wyraz wymaga nowej zgody.

## A. Pięć istniejących źródeł — kwalifikacja konkretnej rewizji

| Źródło | Pierwotny dowód praw i pochodzenie | Wynik, lokalne użycie i obowiązki |
|---|---|---|
| UniMorph `eng`, S020-en | [README `66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b`](https://raw.githubusercontent.com/unimorph/eng/66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b/README.md): źródło dosłownie „Wikipedia”, licencja CC BY-SA **3.0 Unported**. | **Blokada wyboru do nowego mapowania do doprecyzowania proweniencji.** Sama licencja dopuszcza bezpłatne komercyjne kopie/pochodne, ale nie ustalono, jakiego materiału dotyczy ogólne „Wikipedia”; nie zamieniać tego w domyślną deklarację Wiktionary. Potrzebne wyjaśnienie wydawcy/dokumentacja konkretnego zbioru, nie obowiązkowa opinia kancelarii. Nie ustalono roszczenia ani nielegalności. Po odblokowaniu: atrybucja UniMorph/upstream, zmiany i SA. Teraz alternatywą jest MorphyNet EN. |
| UniMorph `spa`, S020-es | [README `b9655efb0e5ce0f99809badaa7f4e93017ab8430`](https://raw.githubusercontent.com/unimorph/spa/b9655efb0e5ce0f99809badaa7f4e93017ab8430/README.md): English Wiktionary, N/ADJ/V, CC BY-SA **3.0 Unported**. | **Wybrać lokalnie**, prawa kopiowania/pochodnych/komercyjnej dystrybucji pod BY-SA 3.0. Zachować UniMorph, English Wiktionary/contributors i notices; nie zgubić `LGSPEC1/2`. Własny parser zamiast automatycznej kwalifikacji cudzych narzędzi. |
| UniMorph `spa.segmentations.part1/part2`, S020-es (uzupełnienie 29 XI 2026) | Ten sam commit i README co wyżej. Sekcja licencji README dotyczy całego repozytorium i nie wyłącza żadnego pliku. Pliki dodano w commicie `6077cdaf` „UniMorph 4.0 update”. Zawierają te same paradygmaty Wiktionary z dodatkową kolumną segmentacji. | **Wybrać lokalnie**, z tymi samymi obowiązkami BY-SA 3.0 i atrybucją co `spa`. Powód: główny plik `spa` nie zawiera m.in. `tener`, `venir`, `poner`, `querer`, `escribir`, `recibir`, `recordar`; segmentacje mają 514 lematów czasowników więcej. Ewentualne potwierdzenie proweniencji u wydawcy UniMorph nie blokuje użycia lokalnego. Kolumnę segmentacji ignorujemy. |
| UniMorph `por`, S020-pt | [README `fc2778e08e2da476d9d2f27f15f218b1cbb25ad5`](https://raw.githubusercontent.com/unimorph/por/fc2778e08e2da476d9d2f27f15f218b1cbb25ad5/README.md): dosłownie „Wikipedia”, CC BY-SA **3.0 Unported**. | **Blokada wyboru do nowego mapowania**, konsekwentnie z EN: potrzebne doprecyzowanie proweniencji, nie dowód nielegalności ani roszczenia. Po wyjaśnieniu obowiązki BY-SA 3.0. Teraz alternatywą jest MorphyNet PT. Nie deklarować rozdziału BR/PT. |
| UniMorph `jpn`, S020-ja | [README `ef6d7bf780d177d4b0802568cff45a76056396e5`](https://raw.githubusercontent.com/unimorph/jpn/ef6d7bf780d177d4b0802568cff45a76056396e5/README.md): czasowniki JLPT N5 i honoryfikaty z Hirabayashi/Hama (1988), formy półmechanicznie wygenerowane przez `kamiya-codec`; CC BY **4.0 International**. | **Wybrać lokalnie**, także komercyjne kopiowanie/pochodne/dystrybucja, bez SA. Atrybucja Kosuke Matsuzaki, Masaya Taniguchi, Kentaro Inui, Keisuke Sakaguchi, UniMorph i wskazana proweniencja; oznaczyć zmiany. To deklarowana baza wygenerowanych form, nie transkrypcja pełnych tabel książki; brak ustalonego konfliktu. Nie kopiować generatora na podstawie licencji danych; zakres V, nie cały język. |
| German-nouns | [README przypiętej rewizji](https://raw.githubusercontent.com/gambolputty/german-nouns/da71a2bc519b952b28c9b0b80971cff6efb508f6/README.md) i [pełny LICENSE](https://raw.githubusercontent.com/gambolputty/german-nouns/da71a2bc519b952b28c9b0b80971cff6efb508f6/LICENSE): CC BY-SA **4.0 International**, kompilacja z German Wiktionary, opis parsera dumpu. | **Wybrać CSV lokalnie**, także komercyjnie, z BY-SA 4.0 dla pochodnych. Atrybucja projektu/wydawcy `gambolputty`, German Wiktionary/contributors, linki i zmiany. Repo ma CC BY-SA 4.0 także jako jedyny ogólny LICENSE; nie zakładać MIT/BSD dla modułu Python. Wybór obejmuje dane, własny parser CSV, nie import tego modułu. |

### Artefakty A — dokładne URL-e i SHA-256 (także dwóch niewybranych)

Format UniMorph: UTF-8 TSV `lemat<TAB>forma<TAB>cechy`; German-nouns: UTF-8 CSV z nagłówkiem, lematem, rodzajem i kolumnami form. Hash jest hashem bajtów pełnego pliku, nie indeksu.

| Artefakt do pobrania | SHA-256 ponownie sprawdzony lokalnie |
|---|---|
| [UniMorph EN](https://raw.githubusercontent.com/unimorph/eng/66e0e9e8e2dcd196da081a25a48e5c1fe3d8b49b/eng) | `20a191cefdc7cad6fa74b00f49d6f658684f17b14541aae372e5a3d5a8c15c67` |
| [UniMorph ES](https://raw.githubusercontent.com/unimorph/spa/b9655efb0e5ce0f99809badaa7f4e93017ab8430/spa) | `7a165d4b44eb078d23964f3eee3813f5140c5df0ffab0143c806c562e67f8771` |
| [UniMorph ES segmentations part1](https://raw.githubusercontent.com/unimorph/spa/b9655efb0e5ce0f99809badaa7f4e93017ab8430/spa.segmentations.part1) | `accad9db6e5f9b8a4691fc3aefc6af06ef30fbfc6a1b8d42950c8a08ce211f6a` |
| [UniMorph ES segmentations part2](https://raw.githubusercontent.com/unimorph/spa/b9655efb0e5ce0f99809badaa7f4e93017ab8430/spa.segmentations.part2) | `135afd6bfad6c1e2774349cde2eba052a35c5d697e89ae92a526521ede83a057` |
| [UniMorph PT](https://raw.githubusercontent.com/unimorph/por/fc2778e08e2da476d9d2f27f15f218b1cbb25ad5/por) | `af71c94afbb857b3875817d8edb8ea4a1211d902326b74de4d86de85ea348944` |
| [UniMorph JA](https://raw.githubusercontent.com/unimorph/jpn/ef6d7bf780d177d4b0802568cff45a76056396e5/jpn) | `6ba4589cd43846c8afab5bdf5f4c498e03e32849f95c3e5c9840be2975d4b888` |
| [German-nouns CSV](https://raw.githubusercontent.com/gambolputty/german-nouns/da71a2bc519b952b28c9b0b80971cff6efb508f6/german_nouns/nouns.csv) | `7b34ca76bb753fa5d3d2b683ecc987824ae874b375ac999a797074fafba2768e` |

## B. MorphyNet EN/DE/ES/FR/IT/PT — dopuszczone dane, nie skrypty

**Wybrać lokalnie teraz** wyłącznie poniższe pliki fleksyjne rewizji `378144f64df58c78db5245af19d16a511ccecf3a`. [README tej rewizji](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/README.md) wskazuje edycje Wiktionary oraz CC BY-SA **3.0 Unported**. [Publikacja autorów](https://aclanthology.org/2021.sigmorphon-1.5/) identyfikuje Batsuren, Bella i Giunchiglia oraz pochodzenie Wiktionary.

Jest to wystarczająca wstępna podstawa do bezpłatnego komercyjnego kopiowania, konwersji i dystrybucji danych zgodnie z BY-SA 3.0. Zachować atrybucję autorów/MorphyNet i Wiktionary/contributors, README/licencję oraz opis zmian. README wymienia edycje globalnie, nie podaje przypiętego dumpu dla każdego wiersza; nie wymyślać takiego przypisania. Nie ustalono konfliktu praw dla tych sześciu artefaktów. **RU nie wchodzi do tej decyzji**; jego wcześniej zapisanej blokady nie rozwiązuje licencja innych języków.

Kod ekstrakcji/narzędzia: brak odrębnej ustalonej licencji kodu w tej kwalifikacji; nie kopiować ich. Napisać własny czytnik czterokolumnowego UTF-8 TSV: `lemat, forma, cechy, segmentacja`. `|` i `;` są częścią pól cech/segmentacji, nie separatorem kolumn. ES wymaga obu części; PT ma nazwę **`por/pt.inflectional.v1.tsv`**, nie `por/por...`. Nie deklarować regionalności PT.

Ścieżki i identyfikatory blobów zweryfikowano w [drzewie dokładnego commitu GitHub](https://api.github.com/repos/kbatsuren/MorphyNet/git/trees/378144f64df58c78db5245af19d16a511ccecf3a?recursive=1). Poniżej **Git blob SHA-1, nie zwykły SHA-1 pliku ani SHA-256**. Nie wpisywać go do parametru importera `--sha256`; przed importem pobrać pełny plik, sprawdzić blob albo wyliczyć i zapisać SHA-256.

| ID / plik | Dokładny URL | Git blob SHA-1 |
|---|---|---|
| S015-en | [eng/eng.inflectional.v1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/eng/eng.inflectional.v1.tsv) | `e6554a86035c5a68935236e650dabf97c3611054` |
| S015-de | [deu/deu.inflectional.v1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/deu/deu.inflectional.v1.tsv) | `4a2916557fccb087a29dec0b59dc9d4aa15dfe80` |
| S015-es, część 1 | [spa/spa.inflectional.v1.part1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/spa/spa.inflectional.v1.part1.tsv) | `1befbe5bdba18a8aac5c0b8c409ce0bcdc854a18` |
| S015-es, część 2 | [spa/spa.inflectional.v1.part2.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/spa/spa.inflectional.v1.part2.tsv) | `a31dc048a9035fef7e6d8047cc2bfd6d1565b155` |
| S015-fr | [fra/fra.inflectional.v1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/fra/fra.inflectional.v1.tsv) | `35508f0e2b760866190acec7afa860f39e2ee821` |
| S015-it | [ita/ita.inflectional.v1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/ita/ita.inflectional.v1.tsv) | `3d7bbb7f223a098926cc92d026c3b0e50644c853` |
| S015-pt | [por/pt.inflectional.v1.tsv](https://raw.githubusercontent.com/kbatsuren/MorphyNet/378144f64df58c78db5245af19d16a511ccecf3a/por/pt.inflectional.v1.tsv) | `e190a14cd15fdc1e229fd9e308ff1f1d50190c45` |

## C. Polski — dwie kwalifikujące się opcje

### S091 — PoliMorf 0.6.7: pierwszy wybór tekstowego importera

**Wybrać lokalnie teraz.** [Oficjalna strona IPI PAN](https://zil.ipipan.waw.pl/PoliMorf) jednoznacznie deklaruje **2-clause BSD zarówno dla danych źródłowych, jak i wynikowego zasobu**. To ważniejsze niż przeniesienie licencji przypadkowej biblioteki. Pochodzenie: standaryzacja i scalenie Morfeusz SGJP oraz Morfologik w projekcie CESAR. Strona opisuje SGJP i wcześniejszy słownik ispell/hunspell, nie ukrywa ich za nazwą nowego pakietu.

- Dokładny [PoliMorf-0.6.7.tab.gz](https://zil.ipipan.waw.pl/PoliMorf?action=AttachFile&do=get&target=PoliMorf-0.6.7.tab.gz).
- SHA-256 pełnego gzip z T-003: `e9b2633bf384b7a778bdb4d17dd4c8055b1d040da9f5113dae513718854216b2`, 37 391 897 B.
- Format: gzip → UTF-8 TSV `forma, lemat, tag, kwalifikator`, 6 578 142 rekordy w poprzedniej pełnej próbie. Początek bieżącego pliku potwierdza cztery kolumny, nie zawiera nagłówka copyright; nie twierdzić, że taki nagłówek odczytano.
- Warunki: BSD-2 copyright/notices/disclaimer przy dystrybucji, bez SA i bez opłaty komercyjnej. Zachować oficjalną deklarację praw, atrybucję PoliMorf/SGJP/Morfologik/CESAR i podanych autorów. Strona prosi o cytowanie: Marcin Woliński, Marcin Miłkowski, Maciej Ogrodniczuk, Adam Przepiórkowski, Łukasz Szałkiewicz, [LREC 2012](https://aclanthology.org/L12-1107/). Przed redystrybucją dołączyć właściwe notices źródeł; nie dopisywać zmyślonych lat copyright. Brak nagłówka w pierwszych bajtach nie jest brakiem zezwolenia z oficjalnej strony.
- Własny tekstowy parser nie wymaga uruchamiania natywnego Morfeusza. Zachować POS, synkretyzm i warianty; nie utożsamiać tej kwalifikacji z każdym współczesnym wydaniem SGJP.

### S247 — `polish-inflection-data 2026.6.28`: opcja dla indeksu rzeczowników

**Wybrać lokalnie teraz dla przypiętych danych.** W dokładnym wheelu odczytano `polish_inflection_data/data/LICENSE.sgjp`, `NOTICE.md`, `BUILD_INFO.json`. Licencja danych to **BSD-2-Clause**, z osobnym copyright SGJP © 2007–2026: Marcin Woliński, Zbigniew Bronk, Włodzimierz Gruszczyński, Witold Kieraś, Zygmunt Saloni, Danuta Skowrońska, Robert Wołosz.

NOTICE rozdziela kod Michała Pasternaka (BSD-2-Clause) od danych/pochodnych indeksów SGJP (BSD-2-Clause z innymi właścicielami), a `LICENSE.sgjp` deklaruje verbatim notice z nagłówka upstream. Oficjalna strona SGJP `https://morfeusz.sgjp.pl/doc/license/en` jest podana w paczce; próba odczytu serwisu w tym przebiegu nie powiodła się transportowo. To ograniczenie niezależnej kontroli strony, **nie nierozstrzygnięta licencja wheelu**, który zawiera dokładny tekst zezwolenia i konkretną proweniencję.

- [Metadane PyPI tej wersji](https://pypi.org/pypi/polish-inflection-data/2026.6.28/json).
- [Dokładny wheel danych](https://files.pythonhosted.org/packages/0b/bd/7706df9cc9ab02769e3c51f4a92f663c7bbba34d0a9740750004b4edff63/polish_inflection_data-2026.6.28-py3-none-any.whl), SHA-256 **ponownie zweryfikowany**: `78401189bd4bcbb5cfe61c801bedf76f697fe60ec6c2f0ce584f2bafe8153700`.
- `BUILD_INFO.json`: upstream **`pl.sgjp.sgjp-2026.06.29`**, 223 748 lematów, 3 666 104 form. Numer paczki `2026.6.28` nie jest datą upstream; nie ujednolicać ich sztucznie.
- Format: wheel/ZIP, binarne indeksy `.marisa` (`odmien`, `podaj`, bazy przymiotników), nie surowy TSV. Własny tekstowy importer łatwiej oprzeć na S091. Użycie tych indeksów potrzebuje osobnej warstwy odczytu; nie udawać obsługi V.
- Opcjonalny [wheel kodu `polish-inflection 0.7.3`](https://files.pythonhosted.org/packages/82/84/cb9c75c14f2a5de0a6168559aaacc78a1e7647221d8065ff6e7d44f9723a/polish_inflection-0.7.3-py3-none-any.whl): osobno zweryfikowane BSD-2-Clause Michała Pasternaka i SHA-256 `6531289e502b5bb5f5cdbf5f9664a569a300ff52b7484788c2c0fe1a3324d865`. [Metadane wersji](https://pypi.org/pypi/polish-inflection/0.7.3/json).
- Zachować **obie** warstwy notices, jeśli używany jest też kod. Licencje zależności, np. `marisa-trie`, nie wynikają z licencji danych; ta kwalifikacja nie jest automatycznym wyborem nowej zależności runtime.

## D. S220 — GLAWI `work`: francuski XML

**Wybrać lokalnie teraz.** [Oficjalna strona CLLE/REDAC](https://redac.univ-tlse2.fr/lexicons/glawi_en.html) jawnie licencjonuje GLAWI pod **CC BY-SA 3.0 Unported**, „the same license as Wiktionary, from which it has been extracted”. Pochodzenie: Wiktionnaire/frwiktionary, dump **26 XII 2015**, wydanie **18 V 2016**; autorzy Franck Sajous, Nabil Hathout, Basilio Calderone.

- [Dokładny nieparsowany `work` XML.bz2](https://redac.univ-tlse2.fr/lexicons/glawi/2016-05-18/GLAWI_FR_work_D2015-12-26_R2016-05-18.xml.bz2).
- SHA-256 pełnego bzip2 z T-003: `86da24581b2244ad0c7e141e255af19ced4d08d0c58e93a536448aa854423cf0`, 84 150 584 B.
- Format: bzip2 → XML; strumieniowo czytać artykuły i relacje fleksyjne/POS, nie całą definicję jako formę. [Dokumentacja](https://redac.univ-tlse2.fr/lexicons/glawi/doc/index.html) i [DTD work](https://redac.univ-tlse2.fr/lexicons/glawi/DTD_GLAWI_work.dtd).
- Bezpłatne użycie komercyjne, lokalne kopie i pochodne dozwolone; atrybucja GLAWI/autorów i Wiktionnaire/contributors, notices, opis wyekstrahowania/mapowania i SA dla udostępnionych pochodnych. Nie przypisywać tej kwalifikacji nowszemu dumpowi ani wersji parsed.
- **G-PeTo/skrypty osobno:** w tym badaniu nie ustalono ich odrębnej licencji; nie kopiować. Własny parser XML wystarczy.

## E. S002 — Wikidata Lexemes: prawa ustalone, pełny import jeszcze niesprawdzony

**Można implementować lokalny czytnik wskazanego zrzutu.** [Oficjalna polityka licencji](https://www.wikidata.org/wiki/Wikidata:Licensing) wyraźnie obejmuje namespace **Lexeme** licencją **CC0 1.0 Universal**. Nie obejmuje nią automatycznie opisowych stron wiki w innych namespace, ilustracji ani zawartości zewnętrznych stron linkowanych jako referencje. Pochodzenie: ustrukturyzowane wkłady społeczności Wikidata; zachować L-ID, form-ID, język, kategorię leksykalną i identyfikatory cech.

- [Oficjalny katalog wydania 20261125](https://dumps.wikimedia.org/wikidatawiki/entities/20261125/).
- [Dokładny JSON.bz2](https://dumps.wikimedia.org/wikidatawiki/entities/20261125/wikidata-20261125-lexemes.json.bz2), 496 618 794 B.
- [Oficjalne SHA-1](https://dumps.wikimedia.org/wikidatawiki/entities/20261125/wikidata-20261125-sha1sums.txt): `e0c5cbf9c5c9f64dc23b22301a30748ae1023851` dla bzip2. Odczytano checksum wydawcy; pełnego zrzutu **nie pobrano**, nie wyliczono SHA-256 ani nie potwierdzono pełnego pokrycia.
- Format: bzip2 → JSON zawierający tablicę encji (nagłówkowe/końcowe nawiasy i przecinki między encjami); nie przyjmować bez sprawdzenia, że każda linia to samodzielny JSONL. Mapować `forms[].representations` i `grammaticalFeatures`, nie same lemmas/senses.
- CC0 umożliwia bezpłatne komercyjne kopiowanie, modyfikacje i dystrybucję, bez SA oraz bez obowiązkowej atrybucji CC0. Wskazanie Wikidata/revizji jest zalecane i wymagane w naszym manifestowaniu pochodzenia.
- [Zasady dostępu](https://www.wikidata.org/wiki/Wikidata:Data_access) są osobne od praw do danych. Lokalny dump unika zależności od SPARQL/API i limitów usługi; nie zmieniać tej decyzji w polling online.
- Blokada przed **importem danych**, nie prawna: pobrać pełny artefakt, zweryfikować oficjalny checksum i zapisać SHA-256. Implementacja parsera może ruszyć przed tym pobraniem.

## F. S072 — SPECIALIST Lexicon 2026: warunki rozpoznane, nie włączone automatycznie

[Oficjalny release 2026](https://lhncbc.nlm.nih.gov/LSG/Projects/lexicon/current/web/release/2026.html) odsyła do [Terms and Conditions](https://lhncbc.nlm.nih.gov/LSG/Projects/lexicon/current/web/termsAndConditions.html), nie do MIT, CC0 ani ogólnego „public domain”. NLM/NIH/Lister Hill jest wydawcą własnego SPECIALIST NLP Tools/Lexicon. Warunki wskazują brak opłat dla wszystkich requesters, również poza USA; zezwalają na redystrybucję i wyraźnie przewidują produkty pochodne, bez ograniczenia NC.

- [Dokładny tekstowy LEXICON 2026](https://data.lhncbc.nlm.nih.gov/public/lsg/lexicon/2026/release/LEX_DOC/LEXICON), SHA-256 z pełnego testu T-003 `259d0283ebe7b027be730538d2c77c10f13f09bb824106306fbf5838d0a629f5`, 56 012 657 B.
- Format Lexicon Unit: tekstowe rekordy w blokach z `base`, `entry`, kategorią i wariantami/regułami; nie UniMorph TSV. Nie zakładać, że każda reguła już jest pełnym wyliczeniem form. Wersja 2027 widoczna na stronie nie zastępuje przetestowanej 2026.
- Przy publikacji/dystrybucji dowolnej części: pełna lista warunków, atrybucja SPECIALIST NLP Tools z **release number i datą**, pełny opis modyfikacji (np. filtracja i mapowanie; może być patch).
- Nie zgłaszać praw własności do części narzędzi/danych, nie przedstawiać ich jako własnego produktu zamiast produktu rządu USA; nie używać nazw instytucji do promowania/endorsement bez pisemnej zgody. Zachować disclaimers. Warunki trwają, dopóki użytkownik zachowuje jakąkolwiek część.
- **Decyzja teraz:** kandydat prawnie/kosztowo kwalifikujący się przy wykonaniu tych warunków, ale nie wybrany do użycia przez tego wykonawcę. „Using ... indicates your acceptance” jest realnym warunkiem operacyjnym przy obecnym zakazie akceptacji w imieniu właściciela. Nie wykonywano nowych prób danych, nie akceptowano regulaminu. Po decyzji właściciela nie potrzeba dodatkowego płatnego API; wcześniej ustalić także wymaganą datę release/notice, której sama nazwa „2026” nie podaje.
- Kod narzędzi NLM, LemmInflect i modele/zależności nie są objęte automatycznym wyborem tego pliku. Nie kwalifikować ich przez skrót „rząd USA = public domain”.

## G. Morph-it UD — włoski tekstowy zamiennik, S121 (nie S124)

**Wybrać lokalnie teraz tylko `data/it_morphit_ud.tsv`** z rewizji `82b0571d68d3ee2d9cc1845045efcb250064f7a1`. [README dokładnej wersji](https://raw.githubusercontent.com/ellepannitto/morph-it-ud/82b0571d68d3ee2d9cc1845045efcb250064f7a1/README.md) przypisuje temu plikowi **CC BY-SA 2.0 Generic** i wyraźnie rozdziela dane pochodzące z Morph-it! od danych ISDT.

**Korekta identyfikatora:** w istniejącym katalogu Morph-it UD ma ID **S121**. **S124 to SimpleLEX-IT, CC BY-NC-SA 3.0**, niewybrany do komercyjnego użycia bez odrębnej zgody. Nie przepisywać praw S121 na S124.

- [Dokładny TSV](https://raw.githubusercontent.com/ellepannitto/morph-it-ud/82b0571d68d3ee2d9cc1845045efcb250064f7a1/data/it_morphit_ud.tsv).
- SHA-256 z wcześniejszej pełnej próby: `38729f34bcf2897bd91cfa4ed59a46294fd55819a8aa057b594ca7800b958bf7`, 34 542 069 B, 482 325 wierszy.
- Format UTF-8 TSV **`FORM, LEMMA, UPOS, FEATS`**, cechy UD `Feature=Value` rozdzielane `|`, `_` oznacza brak cech. Nie zamieniać kolejności pierwszych dwóch kolumn na UniMorph. README opisuje utratę tagów klityk i scalanie nieoznaczonych rozróżnień rodzaju/liczby: brak pola nie oznacza automatycznie wybranego rodzaju/liczby.
- Upstream: **Morph-it! 0.4.8**, Marco Baroni i Eros Zanchetta, © 2004–2007; dual-license BY-SA 2.0/LGPL dla oryginału. Wybrany przekonwertowany plik ma osobną deklarację **BY-SA 2.0**, nie przenosić do niego automatycznie alternatywnej licencji LGPL upstream. [Upstream readme w tej samej rewizji](https://raw.githubusercontent.com/ellepannitto/morph-it-ud/82b0571d68d3ee2d9cc1845045efcb250064f7a1/data/morph-it/readme-morph-it.txt).
- Odczytano również ten upstream readme: nagłówek wydania 0.4.8 z 23 II 2009 ma © 2004–2009, a sekcja licencji © 2004–2007; zachować obie istniejące noty, nie zastępować ich jedną. Sekcja BY-SA 2.0 wprost pozwala na użycie komercyjne. Część nazwana LGPL zawiera tekst GPL, więc nie wybieramy tej alternatywy. Pochodzenie językowe obejmuje korpus „la Repubblica”, reguły i ręczną kontrolę; licencja słownika nie daje prawa do redystrybucji artykułów tego korpusu.
- Bezpłatne komercyjne kopiowanie, konwersja i redystrybucja dozwolone pod [CC BY-SA 2.0, §3–4](https://creativecommons.org/licenses/by-sa/2.0/legalcode.en). Zachować autorów upstream, attribution projektu konwersji `ellepannitto/morph-it-ud`, notices, link licencji, opis mapowania i SA dla pochodnych. Reguły kolekcja/pochodna oraz oddzielenie kodu aplikacji obowiązują tak samo jak wyżej; §4(b) 2.0 pozwala na późniejszą wersję z tymi samymi elementami licencji dla pochodnych.
- **Wykluczyć** `data/it_isdt_ud.tsv`, `data/it_isdt_ud.counts.tsv`, `data/isdt_not_in_morphit.tsv` i dane z UD_Italian-ISDT: README przypisuje im CC BY-NC-SA 3.0 i research-only. Wspólny format/UPOS oraz konwencje tagowania ISDT nie dowodzą, że wybrany plik Morph-it zawiera dane korpusu ISDT; README wyraźnie opisuje oddzielne wejścia, konwersję i brak scalenia.
- README osobno deklaruje BY-SA 2.0 dla `code/*.py`; nie jest to BSD/MIT. Wybór dotyczy gotowej tabeli i własnego parsera, bez potrzeby kopiowania tych skryptów.

## H. J-UniMorph — pochodzenie reguł Kamiya nie jest samo w sobie blokadą danych

**Wystarczająca wstępna podstawa do lokalnego użycia danych `jpn`.** [README własnego repozytorium J-UniMorph na `e349905eb318471a3ddafd3faf9b3f96c227d425`](https://raw.githubusercontent.com/cl-tohoku/J-UniMorph/e349905eb318471a3ddafd3faf9b3f96c227d425/README.md) stwierdza „the data we created” oraz **CC BY 4.0** dla datasetu, z © 2024 Kosuke Matsuzaki. [Publikacja autorów, wersja v1](https://arxiv.org/html/2402.14411v1) opisuje własny proces: wybór seed verbs, generacja kamiya-codec, ręczne poprawki/dodawanie form, anotacja przez native speakers i filtr częstotliwości. Nie jest to jedynie cudzy dump z nadaną bez wyjaśnienia nową licencją.

- [Dokładny oryginalny plik `jpn`](https://raw.githubusercontent.com/cl-tohoku/J-UniMorph/e349905eb318471a3ddafd3faf9b3f96c227d425/jpn), SHA-256 z pełnej próby S181: `6ba4589cd43846c8afab5bdf5f4c498e03e32849f95c3e5c9840be2975d4b888`, 645 197 B, 12 687 wierszy TSV `lemma, form, tag`, wyłącznie V. Hash jest identyczny z wybranym UniMorph JA w sekcji A.
- Atrybucja czterech autorów wskazanych w A, copyright, J-UniMorph, link CC BY 4.0, cytowanie artykułu i opis zmian. Bez ShareAlike, dopuszczone bezpłatne użycie komercyjne i dystrybucja.
- [README kamiya-codec](https://github.com/fasiha/kamiya-codec#readme) deklaruje implementację odmiany opartą na podręcznikach Taeko Kamiya. Jest to dodatkowy, nieprzypięty do historycznej generacji dowód proweniencji narzędzia, nie dowód licencji konkretnego generatora użytego przez autorów w 2024 r.
- Odwołanie do podręcznika jako opisu **reguł języka** nie dowodzi skopiowania chronionych objaśnień, ilustracji ani układu tabel. Nie uznano, że pochodzenie reguł z książki automatycznie czyni wygenerowane formy nielegalnymi. Nie ustalono konkretnego konfliktu praw do tej tabeli; deklaracja własnych danych autorów, otwarta licencja i opis procesu wystarczają do tej ograniczonej kwalifikacji.
- **Nie wybrano** kopiowania książek, tekstu ich objaśnień, kodu generatora ani Visualizera. Ich praw nie rozstrzyga CC BY datasetu. Nie trzeba odkładać lokalnego importu tej istniejącej tabeli do F-008 tylko dlatego, że generator ma opisaną literaturę źródłową. Jeżeli później ujawni się konkretny konflikt dotyczący danych, wstrzymać dany artefakt i wyjaśnić go, zamiast domniemywać zgodę.

## Katalog jako całość i następny krok

Katalog T-002/T-003 zawiera **236 rozliczonych pozycji**, w tym rodziny i osobne warianty. Nie jest listą 236 niezależnych licencjonowanych/zaaprobowanych baz. **Pozostałe wpisy, których konkretnego artefaktu nie wybrano w tym raporcie, zostają materiałem badawczym / niewybranymi kandydatami**, z dotychczasowym wynikiem próby, wykluczeniem albo blokadą. Nie ma zgody zbiorczej dla „pozostałych 236”, ani nowego rozszerzenia zgody na każdy wpis P.

Przed implementacją kolejnego źródła trzeba wykonać taką samą ograniczoną kwalifikację konkretnej wersji: dane/kod osobno, podstawowe prawa/proweniencja, bezpłatne użycie komercyjne i obowiązki. Źródła NC, płatne zamienniki oraz niewyjaśnione podstawowe prawa nie trafiają do runtime. F-008 może sprawdzić realizację notices, sposób udostępniania i publikację **już zakwalifikowanych** danych, ale nie odraczać odpowiedzi, czy wolno w ogóle użyć nowego źródła.

**Konkretna kolejność bez dodatkowego polowania na źródła:** do bieżącego mapowania wybrać tekstowe **PoliMorf PL, MorphyNet EN/DE/FR i opcjonalnie Morph-it UD IT (S121)**. UniMorph ES/JA i German-nouns pozostają zakwalifikowane; EN/PT UniMorph nie wybierać do nowego mapowania do wyjaśnienia wskazanej proweniencji. Pozostałe MorphyNet, GLAWI i oryginał J-UniMorph są dopuszczonymi opcjami tekstowymi; S247 pozostaje alternatywą binarną PL. Wikidata E wdrażać lokalnie po weryfikacji pełnego pobrania. SPECIALIST F pozostaje poza automatycznym wyborem do decyzji właściciela. Każdy importer ma zachować metadane/notices od pierwszego importu, zamiast rekonstruować je dopiero przed wydaniem.

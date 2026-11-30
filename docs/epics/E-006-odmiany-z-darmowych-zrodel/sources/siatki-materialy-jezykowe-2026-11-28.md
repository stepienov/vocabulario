# E-006/F-002/T-002 · Materiały do siatek — 28 XI 2026

To **przygotowanie językowe**, nie manifesty ani dowód ukończenia T-002. Zawiera proponowane pola, warunki i przykłady dla wszystkich 16 kodów oraz siedmiu kategorii. Konkretny format i identyfikatory powstaną w [T-001](../features/F-002-siatki-odmian/tasks/T-001-model-siatek.md); po jego uzgodnieniu T-002 musi przenieść dane do manifestów, sprawdzić pełne listy oraz uruchomić testy. Nie włączono nowych wymogów gotowości.

Podstawą są opisy języków Universal Dependencies, dodatkowe gramatyki wskazane przy językach oraz [zakres epiku](../README.md#jakie-odmiany-są-istotne-na-karcie). UD opisuje przede wszystkim anotację korpusów, a nie gotową siatkę dydaktyczną; w szczególności japoński opis UD nie podaje cech odmiany, a koreańskie korpusy nie dają jednolitej lematyzacji. Zapis poniżej wymaga dalszej weryfikacji językowej i nie jest pozwoleniem na kopiowanie danych z wymienionych stron.

## Jak używać tych materiałów

- Kategorie: **V** czasownik, **N** rzeczownik, **Adj** przymiotnik, **Adv** przysłówek, **Pron** zaimek, **Det** określnik/rodzajnik, **Num** liczebnik. Każdy punkt podaje nazwy pól lub osi i warunek zastosowania; nie są to jeszcze klucze techniczne.
- Przy każdej formie docelowy model powinien pozwolić zapisać etykietę, wartości osi, warunek klasy słowa, warianty i źródło. Rodzaj rzeczownika bywa **cechą leksemu**, a nie osią, przez którą trzeba odmienić każdy rzeczownik.
- **Nie tworzyć iloczynu wszystkich osi.** Liczba, rodzaj, przypadek, osoba, tryb, aspekt, strona, rejestr i klasa mają różne zastosowanie. Brakująca informacja o klasie nie oznacza ani „forma nie istnieje”, ani „wszystkie formy są wymagane”.
- Formę syntetyczną i konstrukcję wielowyrazową trzeba odróżnić. Jeśli zakres obejmuje konstrukcję, zapisujemy ją jako taką, nie jako końcówkę. Stopniowanie opisowe uwzględniamy tylko dla słów, które się stopniują; np. `more quickly` nie jest końcówką `quickly`.
- Własność typu aspekt, parzystość, rodzaj, przechodniość, klasa odmiany, poziom grzeczności czy dialekt musi pochodzić z wiarygodnej informacji o danym słowie. Nie wywodzić jej automatycznie z samej części mowy. Odmiana nie powinna bez kontroli łączyć homografów lub form o odmiennym znaczeniu.
- Imiesłowy, stopniowanie, formy osobowe i liczby wymagają wyłącznie tych komórek, które istnieją dla konkretnego leksemu. Równobrzmiące formy mogą zajmować kilka komórek. Odmienianie liczebnika nie oznacza tworzenia liczebnika porządkowego z każdego głównego.
- Poniższe przykłady są kontrolnymi punktami odniesienia, nie pełnymi paradygmatami ani gwarancją danych źródłowych. Przy sporze o formę, zakres lub rejestr zapisać wariant i źródło zamiast uznawać brak danych za nieistnienie.

## Polski — `pl`

Źródło: [UD Polish](https://universaldependencies.org/pl/index.html).

- **V:** bezokolicznik i aspekt; tryb oznajmujący: teraźniejszy/niedokonany albo prosty przyszły/dokonany, przeszły i złożony przyszły tam, gdzie właściwy; osoby 1/2/3 i liczby, w przeszłym także rodzaj. Rozkazujący: m.in. 2. os. lp., 1. i 2. os. lm.; warunkowy: osoba/liczba/rodzaj. `czytać → czytam, czytałem, będę czytać, czytałbym`; nie wymagać teraźniejszości od każdego czasownika dokonanego ani automatycznie wymyślać pary aspektowej.
- **N:** mianownik, dopełniacz, celownik, biernik, narzędnik, miejscownik, wołacz × lp./lm.; rodzaj i żywotność jako właściwości słowa. `kot → kota, kotu, koty`. Singularia/pluralia tantum nie dostają drugiej liczby; biernik może zależeć od żywotności.
- **Adj:** te same siedem przypadków i liczby, rodzaje lp. oraz rozróżnienie męskoosobowe/niemęskoosobowe w lm.; stopień równy/wyższy/najwyższy, jeśli możliwy. `dobry → dobra, dobrych, lepszy, najlepszy`; nie każda kombinacja osi daje inną albo istniejącą formę.
- **Adv:** stopnie `szybko → szybciej → najszybciej`, tylko dla stopniowalnych; `zawsze` nie dostaje wymyślonych stopni.
- **Pron:** własne przypadki, liczba, osoba i rodzaj odpowiednio do klasy; rozróżniać formy akcentowane, krótkie i przyimkowe, np. `on → jego, mu, nim`. Nie stosować do każdego zaimka jednego zestawu przypadków.
- **Det:** wskazujące/dzierżawcze mają właściwe przypadki, liczby i rodzaje, np. `ten → tego, tej, tym`; brak rodzajnika nie oznacza braku odmiennych określników.
- **Num:** przypadek oraz rodzaj/klasa liczebnika, gdy dotyczy, np. `dwa → dwóch, dwoma`; zbiorowe i porządkowe mają inne reguły. Nie każdy liczebnik ma pełną tabelę identyczną z `dwa`.

## Rosyjski — `ru`

Źródło: [UD Russian](https://universaldependencies.org/ru/index.html).

- **V:** bezokolicznik, aspekt; osoba/liczba w teraźniejszym lub prostym przyszłym, przeszły z rodzajem w lp., rozkazujący, warunkowy z `бы`, przyszły złożony dla odpowiedniej klasy; imiesłowy i formy przysłówkowe tam, gdzie istnieją. `читать → читаю, читал, буду читать`; parę aspektową trzeba ustalić osobno.
- **N:** mianownik, dopełniacz, celownik, biernik, narzędnik, miejscownik/przyimkowy × lp./lm.; rodzaj i żywotność. `дом → дома, дому, домами`; szczególne formy miejscowe i liczba ograniczona do słów, dla których występują.
- **Adj:** pełne formy według przypadku, liczby i rodzaju; krótkie formy tylko u słów, które je mają; stopniowanie syntetyczne lub opisowe. `хороший → хорошая, хорошие, лучше`; nie wymuszać pełnej deklinacji krótkiej formy.
- **Adv:** stopniowanie odpowiednich przysłówków, np. `быстро → быстрее → быстрее всего`; nie utożsamiać każdej formy porównawczej z innym POS.
- **Pron:** formy przypadków oraz osoba/liczba/rodzaj zależnie od klasy, np. `он → его, ему, ним`; wariant po przyimku nie jest uniwersalny.
- **Det:** wskazujące i dzierżawcze według przypadku, liczby i rodzaju, np. `этот → этого, этой`; język nie ma rodzajnika jak niemiecki.
- **Num:** przypadki, a rodzaj/liczba tam, gdzie właściwe, np. `два → двух, двумя`; reguły `один`, `два` i większych liczebników nie są tożsame.

## Niemiecki — `de`

Źródło: [UD German](https://universaldependencies.org/de/index.html).

- **V:** bezokolicznik, imiesłowy I/II, czasownik posiłkowy i informacja o rozdzielnym przedrostku; osoba/liczba dla Präsens, Präteritum, Perfekt, Plusquamperfekt, Futur I/II oraz Konjunktiv I/II; osobno istniejące rozkazy. `gehen → geht, ging, ist gegangen`; złożona forma zależy od posiłkowego i kontekstu.
- **N:** mianownik, dopełniacz, celownik, biernik × lp./lm.; rodzaj przypisany leksemowi. `Haus → Häuser, Häusern`; odmiana słaba i rzeczowniki bez jednej liczby są wyjątkami.
- **Adj:** przypadek × liczba × rodzaj, mocna/słaba/mieszana pozycja przy rzeczowniku oraz porównanie/stopień najwyższy, jeśli właściwe. `schön → schöner, schöne`; końcówka zależy od kontekstu określnika, nie wystarczy sama forma podstawowa.
- **Adv:** stopniowanie tylko właściwych słów, np. `schnell → schneller → am schnellsten`; wpis przysłówka nie musi zawierać tej samej tabeli co przymiotnik.
- **Pron:** przypadek, liczba, osoba i rodzaj tam, gdzie właściwe, np. `er → ihn, ihm`; nie stosować rodzaju do każdej osoby.
- **Det:** rodzajnik określony/nieokreślony i inne określniki według przypadku, liczby i rodzaju, np. `der → dem, den`; `ein` nie ma zwykłego odpowiednika nieokreślonej lm.
- **Num:** większość głównych jest nieodmienna, niektóre formy zależą od funkcji i klasy, np. `ein → eine/einen` jako użycie odmienne; nie wpisywać pełnej siatki dla `zwei` bez podstaw.

## Angielski — `en`

Źródło: [UD English](https://universaldependencies.org/en/index.html).

- **V:** forma podstawowa, 3. os. lp. teraźniejsza, przeszła, imiesłów bierny/przeszły i `-ing`; tryb rozkazujący oraz czasy simple/continuous/perfect/perfect continuous w odniesieniu do teraźniejszości, przeszłości i przyszłości jako odpowiednie konstrukcje. `go → goes, went, gone, going`; `be` jest nieregularne, a nie wszystkie czasowniki naturalnie występują w każdym aspekcie.
- **N:** lp./lm. i liczba dostępna dla danego słowa; `mouse → mice`, warianty uzależnione od znaczenia. Posiadawcze `'s` jest osobnym klitykiem, nie siedmioma przypadkami; nie tworzyć lm. dla każdego niepoliczalnego.
- **Adj:** stopień równy/wyższy/najwyższy, syntetyczny lub opisowy, np. `good → better → best`, `useful → more useful → most useful`; brak obowiązkowego stopniowania słów niestopniowalnych.
- **Adv:** analogicznie, np. `fast → faster → fastest` lub `quickly → more quickly → most quickly`; zachować warianty i nie stopniować automatycznie `never`.
- **Pron:** osoba/liczba oraz formy podmiotu, dopełnienia, dzierżawcza i samodzielna dzierżawcza tam, gdzie istnieją, np. `I → me, my, mine`; `my` i `mine` pełnią różne funkcje.
- **Det:** `a/an` zależy od początkowej wymowy następnego słowa; `the` nie odmienia się przez przypadek/rodzaj; inne określniki mogą rozróżniać liczbę, np. `this/these`.
- **Num:** `two` jest nieodmienne; porządkowe `second` jest odrębną kategorią leksykalną, nie automatyczną formą przypadka `two`.

## Hiszpański — `es`

Źródła: [UD Spanish](https://universaldependencies.org/es/index.html), [RAE: czasy i tryby](https://www.rae.es/buen-uso-espa%C3%B1ol/la-conjugaci%C3%B3n-verbal).

- **V:** osoby/liczby; indicativo: presente, imperfecto, pretérito perfecto simple, futuro i condicional oraz odpowiadające formy złożone; subjuntivo: presente, imperfecto i odpowiednie formy złożone, z oznaczeniem rzadkiego futuro; imperativo dla właściwych osób; infinitivo, gerundio, participio. `comer → como, comí, he comido`; `tú/vos/vosotros/ustedes` nie są jednym uniwersalnym wyborem regionalnym.
- **N:** lp./lm. i rodzaj leksemu, np. `casa → casas`; rodzaj gramatyczny nie oznacza, że każdy rzeczownik ma osobną formę żeńską i męską.
- **Adj:** rodzaj/liczba, stopniowanie syntetyczne lub opisowe zależnie od słowa, np. `bueno → buena, buenos, mejor`; apokopa zależy od pozycji i kontekstu.
- **Adv:** stopniowanie właściwych, np. `bien → mejor`; inne używają `más/menos` i nie wszystkie się stopniują.
- **Pron:** formy podmiotu, akcentowane i nieakcentowane według funkcji, osoby, liczby i niekiedy rodzaju, np. `él`, `lo`, `le`, `se`; nie są zawsze zamienne.
- **Det:** rodzaj/liczba rodzajników i określników, np. `el/la/los/las`; `el agua` pokazuje, że forma rodzajnika nie zawsze wyznacza rodzaj rzeczownika.
- **Num:** `dos` pozostaje niezmienne; wybrane liczebniki, np. `uno/una`, mają formy rodzaju lub kontekstowe skrócenie. Porządkowe nie są obowiązkową formą każdego głównego.

## Francuski — `fr`

Źródło: [UD French](https://universaldependencies.org/fr/index.html).

- **V:** indicatif: présent, imparfait, passé simple, futur simple oraz odpowiednie czasy złożone; conditionnel, subjonctif i imperatyw w właściwych osobach; bezokolicznik i imiesłowy, także warianty złożone. `manger → mange, mangé, j’ai mangé`; `avoir/être`, zgodę imiesłowu i formy literackie trzeba rozróżnić.
- **N:** lp./lm. i rodzaj leksemu, np. `cheval → chevaux`; zachować formy nieodmienne i nieregularne.
- **Adj:** rodzaj/liczba, kontekstowy wariant przed samogłoską oraz stopniowanie odpowiednich słów, np. `beau, bel, belle, beaux`, `plus beau`; `bel` nie jest osobnym rodzajem.
- **Adv:** stopniowanie, gdy właściwe, np. `bien → mieux`, a dla innych `plus/moins`; bez wymyślania stopni dla każdego przysłówka.
- **Pron:** formy podmiotu, dopełnienia bliższego/dalszego i akcentowane według funkcji, osoby/liczby/rodzaju, np. `il, le, lui, leur`; nie zastępować jednej funkcji drugą.
- **Det:** rodzaj/liczba i elizja `le/la/les/l’`, `un/une/des`; `du/des` bywają ściągnięciem albo rodzajnikiem cząstkowym, więc wymagają rozróżnienia użyć.
- **Num:** większość głównych nie odmienia się; wybrane mają warunkowe warianty, np. `un/une`. Nie mnożyć form tylko na podstawie kategorii Num.

## Włoski — `it`

Źródło: [UD Italian](https://universaldependencies.org/it/index.html).

- **V:** indicativo: presente, imperfetto, passato remoto, futuro i czasy złożone; congiuntivo, condizionale i imperativo właściwych osób; infinitivo, participio, gerundio i ich istniejące konstrukcje. `mangiare → mangio, mangiato, ho mangiato`; posiłkowy `avere/essere` zależy od leksemu i użycia.
- **N:** lp./lm. i rodzaj, np. `uomo → uomini`; nie wymyślać odmiany niezmiennych rzeczowników.
- **Adj:** rodzaj/liczba, wariant zależny od pozycji i następnego wyrazu oraz stopniowanie, np. `bello, bella, bei, begli`, `più bello`; `bei/begli` nie są wymienne w każdym kontekście.
- **Adv:** stopniowanie odpowiednich słów, np. `bene → meglio`, także konstrukcje z `più`; brak obowiązkowych stopni dla niestopniowalnych.
- **Pron:** akcentowane i klityczne formy osoby/liczby/rodzaju oraz funkcji, np. `lo, gli, le`; połączenia i pozycja przy czasowniku zależą od kontekstu.
- **Det:** `il/lo/la/i/gli/le` i nieokreślone warianty według rodzaju, liczby i otoczenia fonetycznego; formy ściągnięte z przyimkiem nie są samodzielnymi przypadkami.
- **Num:** główne zwykle nieodmienne; `uno/una` i niektóre większe liczebniki mają własne warunki. Porządkowe jako odrębna klasa, nie reguła wszystkich głównych.

## Portugalski brazylijski — `pt-br`

Źródła: [UD Portuguese](https://universaldependencies.org/pt/index.html), opis dwóch wariantów i przykładów w [MorphoBr](https://github.com/LR-POR/MorphoBr#conventions).

- **V:** osoby/liczby; indicativo: presente, pretérito perfeito, imperfeito, mais-que-perfeito, futuro i condicional oraz odpowiednie złożone; conjuntivo/subjuntivo: presente, imperfeito i futuro oraz złożone; imperativo, infinitivo nieosobowy i osobowy, gerundio i imiesłów. `falar → falo, falamos, para falarmos`; `você` zwykle łączy się z 3. osobą, ale `tu` ma regionalne użycia.
- **N:** lp./lm., rodzaj leksemu; `casa → casas`. Warianty leksykalne BR/PT, np. `ônibus`, nie stanowią automatycznej odmiany tego samego hasła.
- **Adj:** rodzaj/liczba i stopniowanie właściwych słów, np. `bom → boa, bons, melhor`; nie każdy ma obie formy rodzaju.
- **Adv:** stopnie, gdy właściwe, np. `bem → melhor`, `rapidamente → mais rapidamente`; bez uogólniania na niestopniowalne.
- **Pron:** osobowe, dopełnieniowe i dzierżawcze według funkcji, osoby, liczby i rodzaju tam, gdzie właściwe. Pozycję klityk i rejestr oznaczyć jako użycie, nie odrzucać wariantu wyłącznie według regionu.
- **Det:** rodzaj/liczba `o/a/os/as`, nieokreślone i wskazujące; `do/na` to połączenia z przyimkiem, nie dodatkowe przypadki.
- **Num:** `dois/duas` według rodzaju, `um/uma` według rodzaju i funkcji; inne liczebniki mogą być nieodmienne. Porządkowe mają własny opis.

## Portugalski europejski — `pt-pt`

Źródła: [UD Portuguese](https://universaldependencies.org/pt/index.html), [MorphoBr: warianty](https://github.com/LR-POR/MorphoBr#conventions).

- **V:** te same grupy czasów/trybów i form nieosobowych jak dla `pt-br`, w tym **infinitivo pessoal**; osobna wartość wariantu i formy właściwe dla PT. `falar → falo, falámos, para falarmos`; `estou a falar` jest konstrukcją, nie końcówką. `tu/você/vós` mają różne użycie i rejestr.
- **N:** lp./lm. oraz rodzaj leksemu, np. `autocarro → autocarros`; nie podmieniać automatycznie na brazylijski odpowiednik leksykalny.
- **Adj:** rodzaj/liczba i stopniowanie, np. `bom → boa, bons, melhor`; oddzielny manifest nie znaczy, że każdy wariant musi różnić się od BR.
- **Adv:** stopniowanie odpowiednich słów, np. `bem → melhor`, lub opisowe `mais`; zastosowanie zależy od słowa.
- **Pron:** forma i funkcja zaimka, osoba/liczba/rodzaj oraz pozycja klityki zgodnie z kontekstem; np. `disse-me` nie jest zwykłą zmianą końcówki pojedynczego zaimka.
- **Det:** rodzaj/liczba `o/a/os/as`, ściągnięcia z przyimkami jako osobne konstrukcje, nie przypadki.
- **Num:** jak dla odpowiedniej klasy PT, np. `dois/duas`; nie przejmować automatycznie nieoznaczonego wariantu BR.

## Arabski standardowy — `ar`

Źródło: [UD Arabic](https://universaldependencies.org/ar/index.html). Zakres dotyczy arabskiego standardowego, nie automatycznie dialektów.

- **V:** dokonany i niedokonany; osoba, rodzaj i liczba pojedyncza/podwójna/mnoga tylko w istniejących połączeniach; niedokonany oznajmujący/łączący/jussive, rozkazujący, strona czynna/bierna tam, gdzie właściwa, oraz masdar. `كَتَبَ → يَكْتُبُ, كَتَبْتُ`; wokalizacja, klasa i przechodniość są ważne, a masdar może wymagać odrębnego źródła.
- **N:** mianownik/dopełniacz/biernik, liczba pojedyncza/podwójna/mnoga, rodzaj oraz stan określony/nieokreślony/konstrukcyjny, gdy dotyczy. `كِتَاب → كُتُب` pokazuje mnogą łamaną; przypadki i zakończenia nie są jednakowe we wszystkich klasach.
- **Adj:** liczba/rodzaj/przypadek i określoność zgodnie z właściwą zgodą; stopniowanie właściwych leksemów, np. `كَبِير → أَكْبَر`. Mnoga nieosobowa może wymagać zgody żeńskiej lp.; nie tworzyć ślepego iloczynu.
- **Adv:** dla porównywalnych wyrażeń możliwe stopniowanie opisowe; wiele form przysłówkowych jest nieodmiennych lub pochodzi z innej klasy. Nie wywodzić tabeli z jednego przykładu.
- **Pron:** samodzielne i dołączane; osoba, rodzaj, liczba oraz funkcja zaimka, np. `هو` i odpowiednie sufiksy. Nie każda osoba ma odrębną liczbę podwójną.
- **Det:** rodzajnik określony `ال` jako związany element oraz odmienne wskazujące/określniki zgodnie z ich klasą; rodzajnik nie dostaje polskich przypadków.
- **Num:** formy rodzaju/liczby/przypadka i reguły zgodności tylko dla właściwych liczebników, np. formy `اثنان`; nie wymuszać jednego paradygmatu dla wszystkich liczb.

## Hindi — `hi`

Źródła: [UD Hindi](https://universaldependencies.org/hi/index.html), [przykład odmiany rzeczownika](https://elon.io/grammar/hindi/nouns-case/masculine-class-i-nouns-in-a).

- **V:** bezokolicznik; aspekty zwyczajowy, dokonany i ciągły oraz właściwe konstrukcje czasowe z posiłkowym; zgodność rodzaju/liczby tam, gdzie występuje, i stopnie grzeczności rozkazu. `जाना → जाता, गई, जा रहा है`; ergatywność i przechodniość wpływają na zgodę, więc nie wymagać każdej kombinacji.
- **N:** forma prosta, zależna i wołacz × lp./lm., rodzaj leksemu. `लड़का → लड़के, लड़कों`; część słów ma zbieżne lub niezmienne formy.
- **Adj:** dla odmiennej klasy zgodność rodzaju/liczby i formy prostej/zależnej, np. `अच्छा, अच्छे, अच्छी`; są też przymiotniki nieodmienne. Stopniowanie odpowiednich słów może być opisowe, np. `अच्छा → ज़्यादा अच्छा`; `बेहतर` jest odrębnym przykładem stopnia wyższego.
- **Adv:** porównanie opisowe tylko odpowiednich słów, np. `जल्दी → ज़्यादा जल्दी → सबसे जल्दी` zależnie od znaczenia; nie traktować dodatkowego wyrazu jako końcówki odmiany.
- **Pron:** forma prosta, zależna/dopełnieniowa, dzierżawcza oraz osoba/liczba/grzeczność, gdy właściwe, np. `मैं → मुझे, मेरा`; forma dzierżawcza uzgadnia się z posiadanym rzeczownikiem.
- **Det:** klasy wskazujące i dzierżawcze mają własne formy oraz zgodę, np. `यह/इस`; wiele określników jest nieodmiennych.
- **Num:** `दो` nie dostaje tabeli przypadków rzeczownika; dla innych klas zapisać tylko poświadczone warianty i funkcje, nie tworzyć automatycznie porządkowych.

## Turecki — `tr`

Źródła: [UD Turkish](https://universaldependencies.org/tr/index.html), [opis przypadków](https://universaldependencies.org/tr/feat/Case.html).

- **V:** osoba/liczba; czas i tryb, m.in. teraźniejszy, przeszły, przyszły, aoryst, `-miş`, rozkaz/warunek; przeczenie i strona tylko w poprawnych połączeniach; bezokolicznik. `gelmek → geliyorum, geldi, gelmiş`; strona i możliwość mogą zależeć od klasy i znaczenia.
- **N:** lp./lm.; mianownik, biernik, celownik, miejscownik, ablativus i dopełniacz; posiadacz 1/2/3 × lp./lm. oraz forma bez posiadacza. `ev → evler, eve, evim, evlerimde`. Instrumentalne `-le` UD opisuje osobno; sposób jego prezentacji nie może udawać polskiej tabeli.
- **Adj:** brak polskiej zgody rodzaju/przypadka przy rzeczowniku; porównanie opisowe dla odpowiednich słów, np. `güzel → daha güzel → en güzel`. Użycie rzeczownikowe ma inne warunki niż zwykłe Adj.
- **Adv:** odpowiednie stopniowanie opisowe, np. `hızlı → daha hızlı → en hızlı`; nie wymagać go dla każdego przysłówka.
- **Pron:** osoba/liczba i przypadek właściwe dla zaimka, np. `ben → beni, bana`; nieregularne `ben → bana` nie wynika z prostej końcówki.
- **Det:** formy zależne od klasy i użycia, np. `bu`; przypadki rzeczownikowego użycia nie powinny być bezwarunkowo przypisywane każdemu użyciu określnikowemu.
- **Num:** `iki` jako liczebnik główny jest nieodmienne; przy użyciu rzeczownikowym niektóre liczebniki przyjmują przypadki. Porządkowy `ikinci` nie jest komórką przypadka `iki`.

## Japoński — `ja`

Źródła: [UD Japanese ADJ](https://universaldependencies.org/ja/pos/ADJ.html), [opis klas przymiotników](https://guidetojapanese.org/learn/grammar/adjectives), [klasy czasowników](https://en.wiktionary.org/wiki/Appendix:Japanese_verbs).

- **V:** forma słownikowa, grzeczna, przeszła, przecząca, `て`, możności i rozkazująca według klasy `godan/ichidan/nieregularna` i zastosowania. `食べる → 食べます, 食べた, 食べて`; nie dodawać osi 1./2./3. osoby. Nie każda konstrukcja możności jest prostą końcówką.
- **N:** brak ogólnej odmiany przez przypadek/liczbę; partykuły są osobnymi elementami. Nie tworzyć tabeli polskich przypadków dla `猫`.
- **Adj:** klasa `-i`: nieprzeszły, przeszły, przeczący, przeczący przeszły, np. `高い, 高かった, 高くない, 高くなかった`; klasa `-na`: użycie przed rzeczownikiem i formy z łącznikiem, np. `静かな, 静かだ, 静かだった`. `いい → よかった` jest nieregularne; część adnominalnych jest nieodmienna.
- **Adv:** porównanie opisowe tam, gdzie sensowne, np. `早く → もっと早く`; nie jest to odmiana `-i` tego samego POS.
- **Pron:** brak ogólnej deklinacji jak w polskim; formy zależą od klasy, rejestru i kontekstu. Partykuł nie zapisywać jako uniwersalnych końcówek zaimka.
- **Det:** adnominalne `この/その` nie dostają odmiany przez przypadki/rodzaje; etykieta źródła może być `adnominal`, nie `det`.
- **Num:** liczebniki i liczniki zależą od klasy i wymowy, lecz licznik nie jest automatycznie odmianą samego liczebnika. `二` nie dostaje polskiej tabeli.

## Koreański — `ko`

Źródła: [UD Korean](https://universaldependencies.org/ko/index.html), [przykłady końcówek przymiotnika](https://practice-korean.com/grammar/adjective-endings-chart/).

- **V:** forma słownikowa, nieprzeszła/przeszła, przeczenie, wybrane zakończenia formalne i grzeczne oraz honoryfikatywne tam, gdzie pasują. `먹다 → 먹어요, 먹습니다, 먹었어요`; nie odmieniać przez osoby jak w polskim.
- **N:** brak ogólnej polskiej odmiany przypadkowej; partykuły funkcji i opcjonalne oznaczenia liczby nie tworzą obowiązkowego paradygmatu każdego rzeczownika.
- **Adj:** czas i poziom mowy dla przymiotników orzecznikowych oraz odpowiednia forma przydawkowa, np. `예쁘다 → 예뻐요, 예뻤어요, 예쁜`. Nie wymuszać czasownikowych rozkazów na przymiotnikach; są nieregularne klasy.
- **Adv:** porównanie opisowe, gdy właściwe, np. `빨리 → 더 빨리 → 가장 빨리`; nie zakładać syntetycznych końcówek.
- **Pron:** warianty osoby, funkcji i grzeczności, np. `나/저`, `나 → 내` zależnie od funkcji; nie zakładać identycznych relacji znaczeniowych dla wszystkich wariantów.
- **Det:** wybrane formy wskazujące, np. `이`, bez polskiej siatki rodzajów/przypadków; partykuła po rzeczowniku nie jest odmianą określnika.
- **Num:** systemy rodzime i sino-koreańskie oraz formy przed licznikami, np. `하나/한`; licznik i kontekst są warunkiem, nie obowiązkowym produktem każdego liczebnika.

## Chiński — `zh`

Źródło: [UD Chinese](https://universaldependencies.org/zh/index.html). Nie zakładać, że wszystkie warianty pisma są wymienne.

- **V:** brak odmiany przez osoby/czasy; `了/着/过` są znacznikami aspektu, nie tabelą końcówek. `吃` nie wymaga form `I eat/he eats`.
- **N:** brak ogólnej deklinacji; klasyfikatory są odrębną informacją, nie przypadkiem czy obowiązkową liczbą mnogą każdego słowa.
- **Adj:** brak zgody rodzaju/przypadka; porównanie odpowiednich słów jest konstrukcją, np. `好 → 更好 → 最好`, nie syntetyczną odmianą przez rodzaje.
- **Adv:** odpowiednie porównania z `更/最`, np. `快 → 更快`; zapisać jako konstrukcję, bez generowania jej dla niestopniowalnego słowa.
- **Pron:** wybrane osobowe mają formę mnogą `我/我们`; nie wymagać `们` od każdego zaimka ani rzeczownika.
- **Det:** `这/那` mają funkcje wskazujące; klasyfikator i dalszy kontekst nie są uniwersalną odmianą określnika.
- **Num:** `二` jest liczebnikiem bez polskiej deklinacji; wariant `两` zależy od użycia, a nie stanowi mechanicznie przypadka każdego wystąpienia `二`.

## Wietnamski — `vi`

Źródło: [UD Vietnamese](https://universaldependencies.org/vi/index.html).

- **V:** brak odmiany przez czas i osoby; `đã/đang/sẽ` są odrębnymi znacznikami. `ăn` nie dostaje tabeli osób.
- **N:** brak ogólnych przypadków i obowiązkowej morfologicznej lm.; klasyfikatory i wyrazy ilościowe są osobnymi elementami.
- **Adj:** brak zgody rodzaju/przypadka; porównanie odpowiednich słów konstrukcją, np. `tốt → tốt hơn → tốt nhất`.
- **Adv:** porównanie odpowiednich słów, np. `nhanh → nhanh hơn → nhanh nhất`, jako konstrukcja; nie każda forma przysłówkowa jest stopniowalna.
- **Pron:** formy adresatywne zależą od relacji, osoby i sytuacji; np. `tôi`, `chúng tôi` i `chúng ta` nie są mechaniczną wymianą lp./lm., bo różnią się znaczeniem i zakresem.
- **Det:** np. `này`, `những` mają własne funkcje; nie tworzyć polskiej tabeli przypadków, a znacznika liczby nie dołączać do każdego rzeczownika.
- **Num:** `hai` nie ma ogólnej deklinacji; zmiany formy w wyrażeniach liczbowych i klasyfikatorach trzeba wiązać z konkretnym kontekstem.

## Pozostałe prace odbiorowe T-002

1. Po T-001 przełożyć pola na stabilne identyfikatory i warunki maszynowe; zamknąć listę czasów, rejestrów i konstrukcji pokazywanych na karcie w granicach epiku. Jeżeli proponowany zakres wykracza poza epik, uzgodnić to przed implementacją.
2. Dla każdej klasy uzupełnić pełne komórki i wyjątki, w tym nieregularne, nieistniejące i nieznane formy; zweryfikować przykłady i warianty z odpowiednią gramatyką. Sam fakt obecności punktu powyżej nie jest dowodem językowej kompletności.
3. Zautomatyzować przypadki kontrolne z [T-002](../features/F-002-siatki-odmian/tasks/T-002-siatki-wszystkich-jezykow.md), osobno BR/PT, oraz testy danych i istniejących konsumentów. Dopiero wtedy można zamknąć task.

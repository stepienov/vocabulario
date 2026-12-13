# E-006 · Odmiany z darmowych źródeł

**Status:** `in_progress` · **Priorytet:** do decyzji · **Odbiorca:** każdy użytkownik uczący się słów; właściciel produktu (koszt AI).

## Problem i rezultat

Odmiana słowa była największą pojedynczą pozycją kosztu AI przy tworzeniu karty. Przed F-001 każda próba odmiany pochodziła z płatnego zapytania `inflection`, chociaż dla popularnych słów te same formy mogą być dostępne w otwartych słownikach.

F-001 lokalnie usuwa część zapytań, które nie dawały wyniku: dla **rzeczowników i przymiotników** oraz czasowników **chińskich i wietnamskich**. To tymczasowy zakres obsługi, nie wdrożenie nowych odmian; koszt zrealizowanego wcześniej spekulacyjnego wywołania może pozostać.

Aplikacja odmienia **wyłącznie czasowniki**. W 14 z 16 języków nauki (wszystkich poza chińskim i wietnamskim) odmieniają się też rzeczowniki, przymiotniki, zaimki lub rodzajniki. Manifesty LSP deklarują ich przypadki, liczby i rodzaje, ale nic tych danych nie generuje, nie sprawdza ani nie wyświetla.

**Rezultat:**
1. Odmiana pochodzi najpierw z darmowego źródła. OpenAI uzupełnia tylko te formy, których źródło nie dało, oraz słowa, których źródło nie zna.
2. Karta pokazuje odmianę wszystkich części mowy, które w danym języku się odmieniają.
3. Aplikacja nie płaci za zapytania, które z góry nie mogą dać wyniku.

Stan wyjściowy i braki dla języków: [zestawienie z 27 XI 2026](./sources/odmiany-i-zrodla-2026-11-27.md). Rozpoznanie źródeł: [badanie z 28 XI 2026](./sources/badanie-zrodel-2026-11-28.md), [wcześniejsze częściowe próby z 29 XI](./sources/szersze-badanie-zrodel-2026-11-29.md) i ukończone szerokie wyszukanie: [katalog z macierzą](./sources/katalog-zrodel-2026-11-29.md), [protokół z ograniczeniami](./sources/protokol-poszukiwan-2026-11-29.md), [kolejka T-003](./sources/kolejka-zrodel-2026-11-29.md). Przygotowanie językowe przed wykonaniem manifestów: [materiały do siatek](./sources/siatki-materialy-jezykowe-2026-11-28.md).

Audyt implementacji i znanych braków z 6 XII 2026: [raport HTML](./sources/audyt-stanu-2026-12-06.html).

## Jakie odmiany są istotne na karcie

Poniższa tabela opisuje **docelowy kierunek epiku**, a nie to, co aplikacja już dziś pokazuje. Wymienione w niej odmiany mają być widoczne na dole karty w sekcji **ODMIANA**, tak jak obecna odmiana czasowników. Etykiety zależą od części mowy i języka: dla rzeczownika mogą to być np. przypadki oraz liczba pojedyncza i mnoga. Wyświetlanie należy do [E-006/F-007](./features/F-007-odmiany-w-androidzie/README.md), nie do F-001/T-001.

Formy dotyczą tylko słów, które faktycznie mają daną odmianę. Np. rzeczownik bez liczby mnogiej nie powinien mieć wymyślonej liczby mnogiej. Szczegółową listę wymaganych pól dla każdego słowa przygotuje [E-006/F-002](./features/F-002-siatki-odmian/README.md); tabela nie jest jeszcze gotową specyfikacją wszystkich pól.

**Jak czytać:** „przypadki” to np. *kot, kota, kotu*; „zgoda” to zmiana formy według rodzaju i liczby, np. *bueno, buena*; „stopniowanie” to np. *dobry, lepszy, najlepszy*. Znak „—” oznacza brak takiej ogólnej odmiany, nie brak innych ważnych informacji o użyciu słowa.

| Język | Czasownik | Rzeczownik | Przymiotnik | Zaimek / rodzajnik i określnik |
|---|---|---|---|---|
| **Polski** (`pl`) | Osoby i liczby; czas teraźniejszy, przeszły i przyszły; tryb rozkazujący i warunkowy; rodzaj w odpowiednich formach; aspekt i bezokolicznik | 7 przypadków, liczba pojedyncza i mnoga; rodzaj | Przypadek, liczba i rodzaj; stopniowanie | Zaimki i określniki: przypadek, liczba, rodzaj i osoba tam, gdzie dotyczą |
| **Rosyjski** (`ru`) | Osoby, liczby i czasy; rodzaj w przeszłym; tryb rozkazujący i warunkowy; aspekt i imiesłowy | 6 przypadków, liczba i rodzaj | Przypadek, liczba i rodzaj; formy pełne i krótkie; stopniowanie | Zaimki i określniki: przypadek, liczba, rodzaj i osoba tam, gdzie dotyczą |
| **Niemiecki** (`de`) | Osoby i liczby; czasy, tryb rozkazujący, Konjunktiv I/II; bezokolicznik i imiesłowy; czasownik posiłkowy i rozdzielny przedrostek | 4 przypadki, liczba i rodzaj; nieregularna liczba mnoga | Przypadek, liczba i rodzaj; odmiana mocna, słaba i mieszana; stopniowanie | Zaimki i rodzajniki/określniki: przypadek, liczba i rodzaj |
| **Angielski** (`en`) | Formy osobowe i podstawowe, np. *go, goes, went, gone, going*; czasy proste i złożone; tryb rozkazujący | Liczba pojedyncza i mnoga, także nieregularna, np. *mouse, mice* | Stopniowanie, np. *good, better, best*, również z *more/most* | Zaimki: np. *I, me, my, mine*; rodzajniki *a/an, the* bez odmiany przez przypadki |
| **Hiszpański** (`es`) | Osoby i liczby; czasy proste i złożone; tryb oznajmujący, łączący i rozkazujący; bezokolicznik, gerundio i participio | Liczba i rodzaj | Rodzaj i liczba; stopniowanie | Formy zaimków, w tym *lo, le, se*; rodzajniki i określniki według rodzaju i liczby |
| **Francuski** (`fr`) | Osoby i liczby; czasy proste i złożone; tryb oznajmujący, łączący i rozkazujący; imiesłów i odpowiedni czasownik posiłkowy | Liczba i rodzaj, także nieregularna liczba mnoga | Rodzaj i liczba, także warianty np. *beau, bel, belle*; stopniowanie | Formy zaimków, w tym *le, lui, leur*; rodzajniki i określniki według rodzaju i liczby |
| **Włoski** (`it`) | Osoby i liczby; czasy proste i złożone; tryb oznajmujący, congiuntivo, rozkazujący i warunkowy; imiesłów i gerundio | Liczba i rodzaj, także nieregularna liczba mnoga | Rodzaj i liczba, także warianty np. *bello, bella, bei*; stopniowanie | Zaimki nieakcentowane; rodzajniki i określniki według rodzaju i liczby |
| **Portugalski brazylijski** (`pt-br`) | Osoby i liczby; czasy proste i złożone, tryby, gerundio, imiesłów i bezokolicznik osobowy; formy właściwe dla BR | Liczba i rodzaj | Rodzaj i liczba; stopniowanie | Formy zaimków oraz rodzajniki i określniki według rodzaju i liczby; użycie właściwe dla BR |
| **Portugalski europejski** (`pt-pt`) | Osoby i liczby; czasy proste i złożone, tryby, gerundio, imiesłów i bezokolicznik osobowy; formy właściwe dla PT | Liczba i rodzaj | Rodzaj i liczba; stopniowanie | Formy zaimków oraz rodzajniki i określniki według rodzaju i liczby; użycie właściwe dla PT |
| **Arabski** (`ar`) | Osoba, rodzaj i liczba, także podwójna; formy dokonane i niedokonane, tryby, rozkazujący i strona bierna; masdar | Przypadek, rodzaj oraz liczba pojedyncza, podwójna i mnoga, także mnoga łamana | Zgoda w rodzaju, liczbie i przypadku; formy określone/nieokreślone; stopniowanie | Zaimki samodzielne i dołączane; rodzajnik i określniki, w tym *ال* |
| **Hindi** (`hi`) | Czas i aspekt, np. zwyczajowy, dokonany i ciągły; liczba, rodzaj i formy grzecznościowe; rozkazujący i bezokolicznik | Forma prosta, zależna i wołacz; liczba i rodzaj | Zgoda w rodzaju i liczbie, dla odmieniających się także forma prosta i zależna | Formy zaimków i określników według funkcji, liczby i rodzaju, gdy dotyczą |
| **Turecki** (`tr`) | Osoby i liczby; czasy i tryby, przeczenie, strona oraz formy z *-miş*; bezokolicznik | Liczba, przypadki i końcówki przynależności, np. *ev, eve, evim* | Stopniowanie i porównanie; bez odmiany przez przypadek/rodzaj jak w polskim | Zaimki: osoba, liczba i przypadek; określniki według ich rzeczywistych form |
| **Japoński** (`ja`) | Forma słownikowa i grzecznościowa, czas przeszły, przeczenie, forma *te*, możliwość i rozkaz; bez odmiany przez osoby | —; liczba zwykle wynika z kontekstu | Przymiotniki *-i*: m.in. przeszłość i przeczenie; *-na*: odpowiednie formy z łącznikiem, np. *静かだ / 静かだった* | Brak ogólnej odmiany zaimków/określników przez przypadki jak w polskim |
| **Koreański** (`ko`) | Czas, przeczenie oraz poziomy grzeczności i formy honoryfikatywne; bez odmiany przez osoby | —; ważne są osobne partykuły, nie polska tabela przypadków | Przymiotniki orzecznikowe odmieniają się m.in. przez czas i poziom grzeczności | Zaimki mają m.in. warianty grzecznościowe; funkcje wskazują także partykuły |
| **Chiński** (`zh`) | Brak odmiany czasownika przez czas lub osoby; partykuły *了, 着, 过* wyrażają m.in. aspekt, ale nie są końcówkami odmiany | Brak ogólnej odmiany przez przypadki; istotne są m.in. klasyfikatory | Brak odmiany przez rodzaj/przypadek; porównanie wyrażane osobnymi słowami | Brak ogólnej deklinacji jak w polskim; wybrane zaimki mają formę mnogą, np. *我 / 我们* |
| **Wietnamski** (`vi`) | Brak odmiany czasownika przez czas lub osoby; *đã, đang, sẽ* są osobnymi znacznikami, nie końcówkami | Brak ogólnej odmiany przez przypadki; istotne są m.in. klasyfikatory | Brak odmiany przez rodzaj/przypadek; porównanie wyrażane osobnymi słowami | Formy adresatywne i zaimki zależą m.in. od relacji i kontekstu; bez polskiej tabeli przypadków |

### Pozostałe części mowy i wyjątki

- **Przysłówek:** w językach, w których występuje stopniowanie, istotne są jego stopnie, np. *szybko, szybciej* lub *fast, faster*. Nie wszystkie przysłówki się stopniują. Stopniowanie przysłówków jest w zakresie epiku: siatkę opisuje [E-006/F-002](./features/F-002-siatki-odmian/README.md), pobranie i uzupełnianie [E-006/F-005](./features/F-005-kontrola-i-uzupelnianie/README.md) oraz [E-006/F-006](./features/F-006-odmiany-wszystkich-czesci-mowy/README.md), a wyświetlanie [E-006/F-007](./features/F-007-odmiany-w-androidzie/README.md). Przysłówki, które się nie stopniują, nie dostają wymyślonych form.
- **Liczebnik:** np. polskie *dwa, dwóch, dwoma* i rosyjskie formy przypadków wymagają odmiany. Poszczególne liczebniki innych języków mogą mieć formy rodzaju, liczby lub przypadka. Ich rozpoznawanie i odmianę obejmuje [E-006/F-006](./features/F-006-odmiany-wszystkich-czesci-mowy/README.md).
- **Przyimek, spójnik, partykuła, wykrzyknik:** nie zakładamy dla każdego tabeli odmiany. Jeśli dane słowo ma istotne warianty, np. przyimek łączony z zaimkiem, ich zakres wymaga osobnego opisania.
- **Fraza i konstrukcja:** odmieniają się tylko te człony, dla których ma to sens; nie każda fraza jest czasownikiem. `unknown` nie pozwala ustalić odmiany bez rozpoznania części mowy.
- **Chiński i wietnamski:** brak odmiany czasownika nie oznacza, że informacje o partykułach nie są przydatne. Nie traktujemy partykuł jako odmiany; ewentualne osobne informacje o ich użyciu nie są przedmiotem F-001/T-001.

Podstawa językowa: opisy [Universal Dependencies](https://universaldependencies.org/) dla [polskiego](https://universaldependencies.org/pl/index.html), [rosyjskiego](https://universaldependencies.org/ru/index.html), [niemieckiego](https://universaldependencies.org/de/index.html), [angielskiego](https://universaldependencies.org/en/index.html), [hiszpańskiego](https://universaldependencies.org/es/index.html), [francuskiego](https://universaldependencies.org/fr/index.html), [włoskiego](https://universaldependencies.org/it/index.html), [portugalskiego](https://universaldependencies.org/pt/index.html), [arabskiego](https://universaldependencies.org/ar/index.html), [hindi](https://universaldependencies.org/hi/index.html), [tureckiego](https://universaldependencies.org/tr/index.html), [japońskiego](https://universaldependencies.org/ja/pos/ADJ.html), [koreańskiego](https://universaldependencies.org/treebanks/ko_kaist/ko_kaist-pos-ADJ.html), [chińskiego](https://universaldependencies.org/zh/index.html) i [wietnamskiego](https://universaldependencies.org/vi/index.html), sprawdzone 27.11.2026. UD opisuje też anotację korpusów, nie pełny program nauczania; szczegółowe siatki wymagają osobnej weryfikacji.

## Features

| ID | Rezultat | Status |
|---|---|---|
| E-006/F-001 | [Koniec płatnych zapytań o odmianę bez wyniku](./features/F-001-bez-platnych-pustych-odmian/README.md) | `done` — lokalnie, bez deployu |
| E-006/F-002 | [Siatki odmian dla odmiennych części mowy w każdym języku](./features/F-002-siatki-odmian/README.md) | `done` — lokalnie, pełne CI przeszło |
| E-006/F-003 | [Wyszukanie i testy darmowych źródeł odmian](./features/F-003-darmowe-zrodla/README.md) | `done` — T-001–T-004: katalog, 236/236 ocen i kwalifikacja przed implementacją |
| E-006/F-004 | [Podłączenie źródeł i dopasowanie odmian](./features/F-004-mapowanie-form/README.md) | `done` — lokalny odbiór 44/44 wzorców i 112 kombinacji; bez włączenia na produkcji |
| E-006/F-005 | [Wykrywanie i uzupełnianie braków w odmianie](./features/F-005-kontrola-i-uzupelnianie/README.md) | `in_progress` — T-003/T-004 w kodzie; lokalne CI z PostgreSQL przeszło; próbka modelu ze źródłami: `verification_required` |
| E-006/F-006 | [Odmiany wszystkich części mowy z siatek](./features/F-006-odmiany-wszystkich-czesci-mowy/README.md) | `in_progress` — backend ścieżki slotów i `num`; etykiety Androida i ręczna próbka nie są zrobione |
| E-006/F-007 | [Wyświetlanie odmian wszystkich części mowy w Androidzie](./features/F-007-odmiany-w-androidzie/README.md) | `ready` |
| E-006/F-008 | [Atrybucja darmowych źródeł w aplikacji](./features/F-008-atrybucja-zrodel/README.md) | `ready` |

Planowana kolejność i zależności:
- F-001 nie zależy od innych featurów.
- F-002 jest fundamentem danych i nie zależy od pozostałych featurów; jego wyniki zasilają F-004, F-005, F-006 i F-007.
- F-003 bada źródła: po T-001 następują szersze wyszukanie T-002, indywidualne próby T-003 i wstępna kwalifikacja prawna T-004. Dopuszczenie konkretnych źródeł, wymagane zgody i brak opłat rozstrzygamy przed ich integracją, nie dopiero przed wydaniem. F-004/T-001 jest ukończony dla pierwszych pięciu źródeł; F-004/T-002 wykorzystuje wyniki rozszerzonego badania i kwalifikacji, w razie potrzeby podłącza dalsze dopuszczone źródła i dopasowuje formy do siatek F-002.
- F-005 integruje wyniki F-004 ze sprawdzaniem oraz uzupełnianiem braków przez AI. Nowego wymogu pełnej siatki nie włączamy dla danej kategorii, zanim działa dla niej cały ten przebieg; dotychczasowe warunki gotowości pozostają zachowane.
- F-006 wymaga F-002 i F-005.
- F-007 wymaga F-002 na start i F-006 do integracji.
- F-008 realizuje ustalone obowiązki atrybucji i dystrybucji przed pierwszym wydaniem z danymi ze źródeł F-003; nie zastępuje kwalifikacji przed implementacją.

`ready` oznacza przygotowany zakres prac, nie wykonane taski ani zgodę na wydanie. Wybór źródeł zależy od wyników F-003, koszt infrastruktury od akceptacji właściciela, a wydanie danych od spełnienia warunków prawnych F-008.

## Miary sukcesu

- **Brak zapytań bez wyniku:** dla znanych rzeczowników i przymiotników oraz czasowników zh/vi zero wywołań `inflection`, także przy ponowieniu (F-001). Wysłane wcześniej spekulacyjne zapytanie przed zmianą POS może być rozliczone; szczegóły w tasku.
- **Odmiana bez AI:** odsetek odmian zapisanych bez wywołania AI, liczony dla każdej pary język × część mowy. Pomiar nie warunkuje użycia darmowego źródła.
- **Koszt odmiany na kartę:** pomiar przed zmianą i po niej w porównywalnym środowisku. Ta miara nie ma progu, bo darmowe źródło używamy niezależnie od skali oszczędności (decyzja z 27 XI 2026).
- **Bez regresji jakości:** odmiany czasowników z darmowego źródła nie mogą być gorsze niż obecne z AI. Przed włączeniem każdego języka ręcznie sprawdzamy próbkę słów.

## Zakres i poza zakresem

**W zakresie:**
- odmiana wszystkich odmiennych części mowy w 16 kodach L2;
- darmowe źródła przechowywane po stronie backendu;
- sprawdzanie kompletności i uzupełnianie braków przez AI;
- zapis odmiany we wspólnej treści karty;
- wyświetlanie w Androidzie;
- atrybucja i licencje.

**Poza zakresem:**
- znaczenia, przykłady, słowa powiązane i dystraktory — nadal z AI;
- płatne słowniki i płatne API;
- przywracanie wyszukiwania głosowego;
- zmiana zasad nauki;
- migracja, jednorazowe domykanie lub uzupełnianie obecnych kart testowych.

## Decyzje

- **6 XII 2026:** gdy darmowe źródła nie ustalą poprawnej formy (brak, konflikt, forma odrzucona, forma innego znaczenia niż znaczenie karty), ostatecznie decyduje AI; bez list wyjątków dla konkretnych słów, także wymuszających formy, i bez pól ukrytych na stałe. Opinia poradni nie jest powodem ukrycia formy. Źródła opisują lemat, nie znaczenie. Poza formą ustaloną dla danego znaczenia AI nie generuje od nowa ani nie poprawia form źródła. Zastępuje zasadę z F-005/T-002, że konflikt pozostaje nierozstrzygnięty. Realizacja: [E-006/F-005/T-003](./features/F-005-kontrola-i-uzupelnianie/tasks/T-003-ai-rozstrzyga-spory.md).
- **6 XII 2026 (kod, nie zamknięcie):** T-003 i T-004 są w kodzie, a testy z fałszywym LLM i test PostgreSQL odmiany przeszły lokalnie. F-006 ma ścieżkę slotów i rozpoznanie `num` w backendzie. Na tym etapie pełne CI i etykiety POS w Androidzie nie były zakończone, a źródła produkcji pozostawały wyłączone. Późniejsze wyniki i ograniczenia opisuje [audyt](./sources/audyt-stanu-2026-12-06.html).
- **6 XII 2026 (etap 0, doprecyzowanie przed implementacją):** kilka form podstawowych nie dowodzi, że cała tabela źródła należy do znaczenia. Ustalona dla znaczenia jest forma, którą AI do niego przypisało, forma złożona regułą wyłącznie z takich wejść albo forma wygenerowana przez AI dla tego znaczenia. Formy podstawowe są tylko wczesnym filtrem. „Jedno wywołanie” i „raz na słowo” są celem pomiaru, nie gwarancją. Ponowne użycie decyzji wymaga zgodności lematu, części mowy, języka, listy glos, skrótu niezależnych form, rewizji źródeł, wersji siatki, reguł i promptu. Zapisana pełna wspólna treść nie jest po cichu nadpisywana zmianą źródła. Schemat karty zostaje `vocabulario.card.v1`. Kontrakt: [E-006/F-005/T-004](./features/F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md).
- **6 XII 2026 (zmienia wcześniejszą decyzję z tego dnia o jednej tabeli według pierwszego znaczenia):** każde znaczenie karty ma pełną odmianę. Gdy znaczenia odmieniają się tak samo, jest jedna tabela; gdy inaczej (np. `lie` leżeć/kłamać, `колено`, `Band`), każda grupa znaczeń ma własną, pełną tabelę. Liczba wariantów nie jest ograniczona do dwóch; na karcie jest ich najwyżej tyle, ile znaczeń (dziś 3). Backend: [E-006/F-005/T-004](./features/F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md), Android: [E-006/F-007/T-002](./features/F-007-odmiany-w-androidzie/tasks/T-002-odmiana-wedlug-znaczen.md).
- **4 XII 2026:** w japońskich formach ze źródła zachowujemy zapis słownikowy; brakujące odczyty kana uzupełnia AI bez ponownego generowania form. Bez odczytu pole pozostaje niekompletne. Po porównaniu wprowadzono również lokalne zabezpieczenia mapowania DE/ES; szczegóły i ograniczenia są w [E-006/F-005/T-001](./features/F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md#porównanie-stagingowe-i-wykryte-problemy-4-xii-2026).
- **30 XI 2026:** [analiza T-004](./sources/formy-skladane-2026-11-30.md) zaproponowała zakres T-005: naprawy mappera (klasa D) i reguły A/B dla es/pl/en/de/fr/ja oraz regułę *être* dla FR. Czasy złożone DE/IT zostają przy AI, bez osobnego pytania o posiłkowy. Luki źródeł JA/EN/DE wymagają osobnych tasków. Właściciel zatwierdził zakres i decyzje: es *-ra*, en *would* + base, pl *będę* + bezokolicznik, de imperativ du w formie długiej, fr jawna lista *être* do przeglądu.
- **30 XI 2026:** smoke test T-003/B7 pokazał, że AI nadal generuje 27–80% pól czasownika, głównie formy złożone. Właściciel zlecił [F-004/T-004](./features/F-004-mapowanie-form/tasks/T-004-analiza-form-skladanych.md), czyli ustalenie, które języki i formy backend złoży sam ze źródła i reguł. Następnie [F-004/T-005](./features/F-004-mapowanie-form/tasks/T-005-formy-skladane-z-walidacja.md) wdroży te reguły z walidacją. Gdy reguła nie daje pewnego wyniku, nadal używamy AI. Porównanie kosztów w F-005 robimy po T-005.
- **29 XI 2026:** właściciel zlecił [F-003/T-004](./features/F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md): wstępną analizę możliwości bezpłatnego, legalnego użycia konkretnych źródeł przed F-004/T-002. Nie wymaga stuprocentowej pewności ani automatycznej konsultacji każdej otwartej licencji. Istotne nierozstrzygnięte prawa i opłaty blokują integrację źródła; F-008 realizuje ustalone obowiązki. Całkowity koszt rozwiązania nie może zastępować OpenAI droższą alternatywą.
- **29 XI 2026:** właściciel zlecił szersze poszukiwanie możliwie wszystkich darmowych, legalnych źródeł i osobne próby każdego znalezionego kandydata: [F-003/T-002](./features/F-003-darmowe-zrodla/tasks/T-002-szerokie-wyszukanie-zrodel.md) → [F-003/T-003](./features/F-003-darmowe-zrodla/tasks/T-003-testy-znalezionych-zrodel.md). Jest gotów spełnić warunki, w tym atrybucję; kwalifikacja T-004 poprzedza integrację, a F-008 realizuje ustalone obowiązki, bez automatycznej konsultacji każdej otwartej licencji.
- **28 XI 2026:** stopniowanie przysłówków wchodzi w zakres epiku jako istotna dla użytkownika odmiana części mowy (cel 2). Siatkę obejmuje F-002, pozyskanie i uzupełnianie F-005, obsługę na karcie F-006, a wyświetlanie F-007. Przysłówki niestopniujące się nie dostają wymyślonych form; pozostałe nieodmienne części mowy pozostają poza zakresem.
- **28 XI 2026:** przed implementacją poprawiono plan: połączono sprawdzanie braków z ich uzupełnianiem oraz odmiany wszystkich części mowy z siatek w jeden feature; pozostałe features przenumerowano zgodnie z kolejnością prac.
- **27 XI 2026:** darmowe źródło jest pierwszym krokiem nawet wtedy, gdy obejmuje tylko część słownictwa. Nie liczymy opłacalności przed rozpoczęciem prac.
- **27 XI 2026:** OpenAI dostaje listę brakujących form, a nie prośbę o cały paradygmat od nowa.
- **27 XI 2026:** odmiany wymienione w tabeli mają docelowo być pokazywane na dole karty w sekcji ODMIANA, z nazwami dopasowanymi do języka i części mowy. To nie jest zakres F-001/T-001.
- **27 XI 2026:** po wejściu bety do Google Play obecna baza zostanie jednorazowo wyczyszczona. Dwaj obecni testerzy godzą się na utratę swoich kart i postępu. Nie przygotowujemy migracji ani naprawy tych kart; po resecie powstaną nowe. To nie jest polecenie wykonania resetu teraz. Dane nowych użytkowników nadal należy chronić ([E-001](../E-001-google-play-beta/README.md)).

## Zależności, inwarianty i ryzyka

**Obowiązujące kontrakty:**
- **`learnable` ≠ `ready`** ([E-002/F-004](../E-002-szybka-nauka/features/F-004-karty/README.md)). Odmiana należy do pełnej treści karty. Darmowe źródło nie może przyspieszyć `ready`, `content_is_complete` ani zapisu do `lexical_entries` przed pełnym wzbogaceniem karty.
- **Jedna wspólna treść dla tej samej pary języków** ([E-005/F-001](../E-005-wspolna-tresc-kart/features/F-001-wspolna-tresc/README.md)). Odmiana ze źródła trafia do wspólnego wpisu i jest identyczna dla wszystkich użytkowników.
- **Tłumaczenia interfejsu:** każdy nowy tekst w UI musi mieć wersje we wszystkich 17 lokalizacjach.

**Ryzyka:**
- obowiązki CC BY-SA i ewentualne dodatkowe warunki danych wymagają wstępnej analizy konkretnego użycia przed implementacją (F-003/T-004); istotne niejasności wyjaśniamy lub pomijamy źródło, a F-008 realizuje ustalone obowiązki;
- portugalski BR i PT mają w większości źródeł wspólne dane;
- homografy różnych części mowy, np. arabskie كتب („pisał” i „książki”);
- jakość danych społecznościowych.

## Kryterium zamknięcia

Wszystkie features są `done`, a dowody obejmują:
- testy backendu dla każdego języka;
- pomiar odsetka odmian bez AI;
- porównanie kosztu przed zmianą i po niej;
- zrzuty ekranu odmian w Androidzie;
- zatwierdzoną atrybucję.

Dowody cząstkowe: [F-001/T-001](./features/F-001-bez-platnych-pustych-odmian/tasks/T-001-wylaczenie-zbednych-zapytan.md) — implementacja i testy lokalne; [F-003/T-001](./features/F-003-darmowe-zrodla/tasks/T-001-wyszukanie-i-testy-zrodel.md) — raport badawczy. Pełny odbiór epiku i wdrożenie pozostają przed nami.

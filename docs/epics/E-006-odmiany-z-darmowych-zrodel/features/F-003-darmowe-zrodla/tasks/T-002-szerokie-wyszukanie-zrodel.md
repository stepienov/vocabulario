# E-006/F-003/T-002 · Szerokie wyszukanie źródeł odmiany

**Status:** `done` · **Priorytet:** przed wyborem kolejnych źródeł do F-004 · **Feature:** [E-006/F-003](../README.md).

## Cel

Przeprowadzić możliwie szerokie poszukiwanie w internecie wszystkich potencjalnie przydatnych, darmowych i legalnych źródeł danych o odmianie. Nie ograniczać się do źródeł z [T-001](./T-001-wyszukanie-i-testy-zrodel.md), języków ani części mowy obsługiwanych przez obecny importer. Wynikiem jest katalog kandydatów do osobnego sprawdzenia w [T-003](./T-003-testy-znalezionych-zrodel.md).

Nie da się dowieść przeszukania całego internetu ani znalezienia wszystkich istniejących źródeł. Wykonawca ma aktywnie i systematycznie szukać także poza najpopularniejszymi wynikami, a nie traktować istniejącego raportu czy kilku zapytań jako wystarczającego badania. Nie jest to pomiar procentowego pokrycia.

## Zakres i sposób pracy

1. Uwzględnić wszystkie 16 kodów języków z [F-002](../../F-002-siatki-odmian/README.md), siedem kategorii `verb`, `noun`, `adj`, `adv`, `pron`, `det`, `num` i ich istotne formy. Dla `pt-br` i `pt-pt` szukać również źródeł regionalnych. Brak ogólnej odmiany w danej kategorii nie jest luką w źródłach; dla kategorii warunkowych szukać właściwych form.
2. Przeszukiwać co najmniej: otwarte słowniki i projekty leksykograficzne; zbiory do pobrania i korpusy z danymi fleksyjnymi; publiczne API i usługi słownikowe; biblioteki, analizatory i generatory morfologiczne; repozytoria kodu, rejestry pakietów, publikacje naukowe oraz katalogi danych instytucji i projektów językowych. Uwzględniać źródła uniwersalne i właściwe dla pojedynczego języka lub części mowy.
3. Dla każdego języka prowadzić wyszukiwanie po angielsku oraz w języku badanym, odpowiednim pismem; dla portugalskiego uwzględnić oba warianty. Łączyć nazwy języków i odpowiednich części mowy lub form z pojęciami takimi jak inflection, conjugation, declension, dictionary, dataset, API i morphological generator oraz ich lokalnymi odpowiednikami. Przeszukiwać także właściwe rejestry i odnośniki do pierwotnych danych, a nie wyłącznie wyniki ogólnej wyszukiwarki.
4. W raporcie dla każdego kodu zapisać wyszukiwarki/rejestry, datę, użyte zapytania lub wzorce z konkretnymi podstawieniami, sprawdzone strony wyników i istotne tropy. Przejrzeć co najmniej dwie dostępne strony wyników dla zapytań ogólnych, o ile istnieją; kontynuować nowe tropy, gdy prowadzą do kolejnych odrębnych kandydatów. Odnotować niedostępne wyszukiwanie i zastosowaną alternatywę. Ten protokół jest minimum, nie limitem poszukiwań ani dowodem kompletności internetu.
5. Zebrać także kandydatów z T-001 i ich pierwotne źródła danych, wyeliminować duplikaty, ale zachować różne artefakty, wersje, języki lub licencje jako osobne pozycje, gdy wpływają na możliwość użycia. Dla każdego wpisu zapisać nazwę, dostawcę, link do oryginału, typ, deklarowane języki/POS i dane, sposób dostępu, wstępne warunki bezpłatnego użycia komercyjnego, licencję **danych i narzędzia osobno**, linki i datę sprawdzenia.
6. Wskazać wstępnie: potencjalnie użyteczne; nieodpowiednie dla celu (z powodem); albo wymagające wyjaśnienia. Brak jasnej licencji, źródła danych lub prawa do planowanego użycia nie jest potwierdzeniem legalności. Kandydatów z blokadami zachować w katalogu dla T-003, zamiast po cichu usuwać.
7. W macierzy 16 kodów × 7 kategorii podać kandydatów oraz jawne luki, rozróżniając deklaracje od wyników wcześniejszych prób. Odnotować osobno źródła wymagające API, lokalnej kopii, generatora, konta, klucza lub szczególnych danych wejściowych. Możliwość użycia wyłącznie przez zewnętrzne API nie jest powodem do pominięcia kandydata, ale nie zmienia kontraktu lokalnej kopii F-004.

Właściciel chce korzystać z cudzej pracy uczciwie i **co do zasady akceptuje spełnienie warunków**, takich jak prawidłowe oznaczenie źródła. Nie odrzucać źródła tylko dlatego, że wymaga atrybucji lub share-alike. Trzeba jednak ustalić rzeczywiste obowiązki i ich zastosowanie; ta deklaracja nie zastępuje konsultacji, wykonania obowiązków ani odrębnej decyzji, gdy warunki wymagają np. zobowiązań prawnych, płatności czy zmiany sposobu dystrybucji.

## Granice

- To badanie, bez podłączania danych do aplikacji i bez płatnych zapytań lub danych użytkowników. Nie zakładać kont, nie akceptować zobowiązań w imieniu właściciela ani nie podawać danych płatniczych bez osobnej zgody.
- Nie obchodzić ograniczeń dostępu, licencji ani zabezpieczeń. Nie przekazywać dostawcom sekretów, kodu aplikacji ani danych użytkowników.
- Dokumentować opracowane ustalenia w datowanym dokumencie `sources/`; jednorazowe skrypty i surowe wyniki trzymać w ignorowanym `.local/`, zgodnie z [CONTRIBUTING](../../../../../../CONTRIBUTING.md). Bez sekretów i nieuprawnionej redystrybucji danych.
- Próby techniczne każdego źródła, dobór do integracji, importer, mapowanie i ekran atrybucji są poza zakresem: odpowiednio T-003, F-004 i F-008.

## Kryteria i dowody

1. Raport dokumentuje wykonany protokół wyszukiwania dla każdego z 16 kodów, wszystkie klasy źródeł i konkretne przejrzane tropy, także gdy nic nie znaleziono. Każde ograniczenie dostępu lub wyszukiwania jest jawne.
2. Każdy znaleziony kandydat, w tym z T-001, ma jednoznaczny wpis z pochodzeniem, dostępnymi informacjami prawnymi, zakresem, statusem i powodem; nieznane wartości oznaczono jako nieznane. Różne licencje danych i oprogramowania nie są utożsamiane.
3. Macierz 16 × 7 wskazuje kandydatów i luki; nie przypisuje potwierdzonego pokrycia ani gotowości do wydania na podstawie samego wyniku wyszukiwania.
4. Raport zawiera kolejkę wszystkich kandydatów i link do każdego wpisu dla wykonawcy T-003. Nie stwierdza, że przeszukano cały internet lub że brak wyników dowodzi nieistnienia źródła.

## Zależności i dowody

- **Start:** [F-003/T-001](./T-001-wyszukanie-i-testy-zrodel.md) i [jego raport](../../../sources/badanie-zrodel-2026-11-28.md) jako punkt wyjścia; aktualny zakres językowy i siatki [F-002](../../F-002-siatki-odmian/README.md).
- **Następnie:** [F-003/T-003](./T-003-testy-znalezionych-zrodel.md) sprawdza kolejno kandydatów; wydanie wymaga [F-008/T-001](../../F-008-atrybucja-zrodel/tasks/T-001-licencje-i-zrodla.md).
- **Wykonano 29 XI 2026:** [protokół wyszukiwania i odbiór czterech AC](../../../sources/protokol-poszukiwan-2026-11-29.md), [katalog i macierz 16 × 7](../../../sources/katalog-zrodel-2026-11-29.md) oraz [kolejka każdego ID do T-003](../../../sources/kolejka-zrodel-2026-11-29.md). 236 pozycji (50 P, 164 W, 22 N), nie 236 niezależnych źródeł ani działających API.
- **Granica wyszukania:** nie udało się odczytać dwóch pełnych stron ogólnych dla każdego języka; częściowe strony, 429/CAPTCHA/403, brak czytelnych wyników i zastosowane alternatywy rozlicza protokół. Nie twierdzimy, że przejrzano cały internet ani że dalsze badanie nie może znaleźć nowych źródeł.
- **Starsze dowody:** [szersze badanie z 29 XI](../../../sources/szersze-badanie-zrodel-2026-11-29.md) pozostaje raportem dawnych częściowych prób. W tej iteracji wykonano wyłącznie wyszukanie i odczyty dokumentacji/rejestrów; nowe próby źródeł i ostateczne prawa pozostają w T-003/F-008.

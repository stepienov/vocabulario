# E-006/F-003/T-003 · Sprawdzenie i próby każdego znalezionego źródła

**Status:** `done` · **Priorytet:** po F-003/T-002, przed wyborem kolejnych źródeł do F-004 · **Feature:** [E-006/F-003](../README.md).

## Cel

Przejść po kolei przez **każde źródło z katalogu T-002**, ustalić, jak działa, jak się go używa, czego wymaga i jakie dane rzeczywiście daje. Tam, gdzie jest to bezpieczne, uprawnione i bezpłatne, wykonać odtwarzalną próbę. Każdy kandydat musi otrzymać wynik albo konkretną blokadę — nie pomijać trudnych pozycji.

## Zakres i przebieg dla każdego kandydata

1. Sprawdzić oryginalną dokumentację, dostępne wersje i rzeczywiste pochodzenie danych: języki, części mowy, formy, tagi/cechy, homografy i warianty regionalne. Rozróżnić słownik gotowych form, analizator, generator i API; generator nie dowodzi istnienia słowa.
2. Sprawdzić **osobno** licencje danych i kodu, bezpłatne użycie w płatnej aplikacji, atrybucję, share-alike, kopiowanie i aktualizacje, ewentualną redystrybucję, limity i inne warunki. Zapisać wersję artefaktu, linki do pierwotnych warunków i datę. W razie niejasności oznaczyć konkretną kwestię do kwalifikacji lub wyjaśnienia w [T-004](./T-004-wstepna-kwalifikacja-prawna.md) przed integracją; nie przedstawiać jej jako zgody prawnej.
3. Zapisać sposób użycia: pobranie/endpoint i format, środowisko lub zależności, dane wejściowe, przykład wywołania, aktualizacje, wymagania konta i klucza, bezpłatne limity oraz możliwość utrzymywania i odczytu lokalnej kopii. Oddzielić ustalenia z dokumentacji od sprawdzenia w praktyce; nie publikować kluczy.
4. Wykonać próbę dostępnych funkcji dla deklarowanych języków i właściwych części mowy: reprezentatywne słowa regularne i nieregularne tam, gdzie dotyczą, nieznane słowo oraz homografy i warianty BR/PT tam, gdzie dotyczą. Porównać wynik z ręcznie określonymi oczekiwaniami i siatkami F-002, obejmując rzeczywiste formy i tagi, a nie tylko odpowiedź HTTP 200 lub liczbę rekordów. Zbadać brak wyniku, błędy oraz wymagane dane wejściowe generatora.
5. Przy zbiorach do pobrania podać, czy sprawdzono cały artefakt, czy próbkę, jej rozmiar i sposób wyboru. Przy API sprawdzić dostęp i rzeczywiste przykładowe odpowiedzi w granicach warunków usługi. Przy generatorach sprawdzić, czy generują formy dla fikcyjnego słowa i jak rozpoznać znany wpis. Tam, gdzie źródło jest niedostępne, wymaga niedozwolonego działania albo praw do próby nie da się ustalić, nie wymuszać testu: wskazać przeszkodę i konkretny sposób odblokowania.
6. Zapisać dla każdego kandydata wynik: `przetestowane`, `częściowo przetestowane`, `zablokowane` albo `nieodpowiednie`, wraz z uzasadnieniem. Dla każdej niewykonanej próby podać, czego nie sprawdzono i co umożliwi jej wykonanie. Ująć użyte słowa, oczekiwania, wyniki i błędy, datę, wersję, środowisko i sposób odtworzenia; wyraźnie zaznaczyć, gdy wykorzystywane są wyniki T-001, oraz uzupełnić brakujące testy bez udawania nowych prób.
7. Zaktualizować macierz 16 × 7: kandydaci i formy potwierdzone próbą, wyłącznie deklarowane, braki oraz blokady. Zaproponować źródła główne i dodatkowe dla każdego języka/POS lub jawny brak. Wskazać również zależności od F-004: format/mapowanie, konieczne nowe importery, różnice wariantów, koszty miejsca i ograniczenia dostępu, o ile dało się je ustalić.

Właściciel deklaruje gotowość spełnienia warunków, w tym prawidłowej atrybucji; sam wymóg atrybucji lub share-alike nie wyklucza źródła. Nie oznacza to automatycznej akceptacji nieustalonych zobowiązań ani rozstrzygnięcia prawnego. Wstępną kwalifikację przed integracją realizuje [T-004](./T-004-wstepna-kwalifikacja-prawna.md); [F-008](../../F-008-atrybucja-zrodel/README.md) realizuje ustalone obowiązki przed wydaniem, bez automatycznej konsultacji każdej otwartej licencji.

## Bezpieczeństwo i granice

- Bez produkcyjnej bazy, danych użytkowników, płatnych API ani płatnych wywołań LLM. Nie zakładać kont ani nie akceptować zobowiązań w imieniu właściciela bez osobnej zgody; nie podawać danych płatniczych.
- Nie obchodzić blokad systemowych, autoryzacji lub warunków dostawcy. Jeśli próba wymaga konta, klucza, zgody, niedostępnego środowiska lub płatności, udokumentować blokadę i wymaganą decyzję.
- Testować tylko na uprawnionych danych i syntetycznych słowach; nie ujawniać sekretów, danych dostępowych, kodu aplikacji ani danych użytkowników. Surowe wyniki i tymczasowe skrypty pozostają w ignorowanym `.local/`; publiczny dokument `sources/` zawiera opracowane wyniki i odnośniki, bez nieuprawnionej redystrybucji.
- To badanie: bez zmian aplikacji, wdrożenia, importu produkcyjnego ani mapowania w F-004. Nie traktować małej próbki jako procentowego pokrycia ani dowodu poprawności całego źródła.

## Kryteria i dowody

1. Każdy wpis katalogu T-002 ma wynik indywidualnej oceny i status; liczby pozycji katalogu i sprawdzonych wpisów zgadzają się. Nowo odkryte podczas prób istotne źródła również dopisać do katalogu i ocenić.
2. Każde źródło możliwe do bezpłatnej, uprawnionej próby ma rzeczywisty wynik z wersją, metodą, wejściem, oczekiwaniami i obserwacją; każde pozostałe ma konkretną blokadę i warunek jej usunięcia. Deklaracji ani poprzedniej próby nie przedstawiać jako nowego testu.
3. Raport zawiera instrukcję użycia, wymagania, warunki dostępu i dane/licencje osobno, z linkami i datami; brak informacji jest jawny. Wyniki prawne nie są przedstawiane jako opinia prawnika.
4. Macierz 16 × 7 i rekomendacje odróżniają rzeczywiste próby od deklaracji, braków i blokad. Dla `pt-br`/`pt-pt` wskazano, czy regionalność wynika z danych, czy pozostaje nieznana.
5. Dowody wystarczają wykonawcy F-004 do zaplanowania obsługi konkretnych źródeł i ich mapowania, bez założenia, że wszystkie dane są kompletne lub gotowe do wydania. Nie ma wymogu pomiaru procentowego.

## Zależności i dowody

- **Start:** ukończone wyszukanie [F-003/T-002](./T-002-szerokie-wyszukanie-zrodel.md), [katalog z macierzą](../../../sources/katalog-zrodel-2026-11-29.md) i [kolejka wszystkich 236 ID](../../../sources/kolejka-zrodel-2026-11-29.md); można korzystać z wcześniejszego [raportu F-003/T-001](../../../sources/badanie-zrodel-2026-11-28.md) i danych [F-002](../../F-002-siatki-odmian/README.md). Liczba obejmuje także rodziny, wrappery i odrębne artefakty, nie tylko niezależne bazy.
- **Dalej:** wyniki określają rozszerzenie obsługi źródeł i mapowania w [F-004/T-002](../../F-004-mapowanie-form/tasks/T-002-formy-wszystkich-jezykow.md); warunki wydania i konsultacja należą do [F-008/T-001](../../F-008-atrybucja-zrodel/tasks/T-001-licencje-i-zrodla.md).
- **Dowody częściowe:** [szersze badanie z 29 XI 2026](../../../sources/szersze-badanie-zrodel-2026-11-29.md). Niektóre próby wykonano przed zamknięciem T-002; trzeba sprawdzić wszystkie pozostałe pozycje/podartefakty i macierz. Iteracja domykająca T-002 nie wykonywała nowych prób T-003 ani nie zamyka tego taska.
- **Wynik T-003:** [raport indywidualnej oceny, prób i blokad](../../../sources/raport-testow-zrodel-2026-11-29.md) obejmuje wszystkie 236/236 ID katalogu, a [katalog i macierz 16 × 7](../../../sources/katalog-zrodel-2026-11-29.md) rozróżniają formy przetestowane, deklaracje, luki i blokady. Testy nie stanowią opinii prawnej ani gwarancji kompletności internetu; warunki wdrożenia i konsultacje należą do F-008.

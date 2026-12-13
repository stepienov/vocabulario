# E-006/F-004 · Podłączenie źródeł i dopasowanie odmian

**Status:** `done` — odbiór lokalny, bez włączenia na becie ani produkcji · **Epic:** [E-006](../../README.md).

## Problem

Źródła znalezione w F-003 trzeba podłączyć do aplikacji. Opisują one formy tagami, np. `genitive, singular` albo `formal, past`, a aplikacja używa kluczy z manifestu, np. `dopelniacz/sg` albo `prateritum/ich`. Nie wszystkie formy w źródle są gotowe:
- w hiszpańskim i włoskim brakuje czasów złożonych, np. *he comido*;
- w angielskim jest tylko 5 form podstawowych.

## Rezultat

Backend pobiera formy z wybranych źródeł i dopasowuje je do siatek [F-002](../F-002-siatki-odmian/README.md). Tam, gdzie pozwalają dane i poprawne reguły, tworzy formy złożone bez AI. Wynik służy późniejszej kontroli i uzupełnianiu w [F-005](../F-005-kontrola-i-uzupelnianie/README.md); źródło nie musi dostarczać pełnej siatki.

## Zakres / poza zakresem

**Zakres:**
- klienci lub importery wybranych w F-003 źródeł, ich konfiguracja, przechowywanie, indeksy i aktualizacja;
- wyszukiwanie po języku, słowie i części mowy oraz zapis pochodzenia i wersji danych;
- własna kopia danych po stronie backendu, bez konieczności odpytywania zewnętrznego serwera przy tworzeniu karty;
- mapowanie dostępnych form na siatki F-002 dla wszystkich obsługiwanych języków i części mowy, których dotyczy odmiana;
- reguły form złożonych;
- wybór wariantu, np. vosotros, BR/PT;
- odrzucanie form archaicznych i dialektalnych, jeśli siatka ich nie zawiera.

**Poza zakresem:**
- formy, których nie ma w źródle i których nie da się złożyć regułą — należą do [F-005](../F-005-kontrola-i-uzupelnianie/README.md).

## Taski

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-004/T-001 | [Obsługa wybranych źródeł odmian](./tasks/T-001-obsluga-zrodel.md) | `done` — lokalnie, bez wdrożenia |
| E-006/F-004/T-002 | [Formy ze źródeł dla wszystkich języków](./tasks/T-002-formy-wszystkich-jezykow.md) | `done` — osiem źródeł, mapowania i jawne luki; lokalnie |
| E-006/F-004/T-003 | [Indeks odmian na stagingu Railway](./tasks/T-003-indeks-na-stagingu-railway.md) | `done` — indeks na wolumenie stagingu, pomiary i smoke test B7 |
| E-006/F-004/T-004 | [Analiza form składanych regułą](./tasks/T-004-analiza-form-skladanych.md) | `done` — [raport](../../sources/formy-skladane-2026-11-30.md); zakres T-005 zatwierdzony |
| E-006/F-004/T-005 | [Formy składane regułą z walidacją i awaryjnym AI](./tasks/T-005-formy-skladane-z-walidacja.md) | `done` — próbki i listy FR zaakceptowane, walidacja wsadowa, CI i smoke test stagingu przeszły |

[Wyniki F-003/T-001](../../sources/badanie-zrodel-2026-11-28.md), szersze poszukiwanie [F-003/T-002](../F-003-darmowe-zrodla/tasks/T-002-szerokie-wyszukanie-zrodel.md), próby [F-003/T-003](../F-003-darmowe-zrodla/tasks/T-003-testy-znalezionych-zrodel.md) i [kwalifikacja T-004](../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md) posłużyły wyborowi ośmiu konkretnych źródeł w T-002. UniMorph EN/PT nie są wybierane przez nowy mapper. Pierwszy zakres T-001 pozostaje ukończony; dostępny parser starego źródła nie jest zgodą na jego użycie w nowym przebiegu.

## Kryteria akceptacji

1. Dla listy testowej z [F-003](../F-003-darmowe-zrodla/README.md) testy porównują wynik mapowania z oczekiwanymi formami. Wzorzec oczekiwanych form przygotowuje się ręcznie dla każdego języka i części mowy.
2. Dla każdej wybranej kombinacji źródło × język × część mowy testy sprawdzają pobranie dostępnych form i przypisanie do właściwych pól; brak danych jest jawny, nie wymyślamy form.
3. Każdy nierozpoznany tag źródła jest logowany w zestawieniu do przeglądu i nie trafia do karty. Testy obejmują homografy różnych części mowy i warianty językowe.
4. Aktualizacja danych źródłowych nie zmienia automatycznie zapisanej wspólnej treści kart. Rozmiar danych, czas wyszukiwania i aktualizacji są zmierzone w środowisku zbliżonym do produkcji.
5. Zastosowane źródła mają zweryfikowane warunki komercyjnego użycia; wymagania wydania realizuje F-008.

## Zależności

- Warunek dalszego doboru, podłączenia i odbioru mapowania: wyniki [F-003/T-002](../F-003-darmowe-zrodla/tasks/T-002-szerokie-wyszukanie-zrodel.md) i [F-003/T-003](../F-003-darmowe-zrodla/tasks/T-003-testy-znalezionych-zrodel.md); mapowanie wymaga siatek [F-002](../F-002-siatki-odmian/README.md).
- Przed integracją konkretnego źródła wymagana jest wstępna kwalifikacja [F-003/T-004](../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md). Nie integrujemy źródeł z nierozstrzygniętymi prawami albo opłatami z zamiarem wyjaśnienia ich dopiero po implementacji.
- Integracja kontroli braków i AI następuje w [F-005](../F-005-kontrola-i-uzupelnianie/README.md); F-004 można sprawdzić na oczekiwanych formach bez ukończenia F-005.
- Warunek wydania: [F-008](../F-008-atrybucja-zrodel/README.md).

## Otwarte decyzje

- **Przechowywanie i infrastruktura:** wybrano plik SQLite na wolumenie Railway, uzasadnienie w [T-003](./tasks/T-003-indeks-na-stagingu-railway.md#decyzja-wykonawcza). Koszt zmierzony na stagingu akceptuje właściciel.
- **Dobór źródeł:** na podstawie wyników F-003 w ramach tasków, bez zakładania pełnego pokrycia.

## Dowody ukończenia

T-001 jest ukończony lokalnie: importer i indeks dla pierwszych pięciu źródeł. [T-002](./tasks/T-002-formy-wszystkich-jezykow.md) rozszerza importery i mapuje osiem wybranych źródeł oraz dwa późniejsze segmenty ES: łącznie 10 949 897 rekordów, jawne pokrycie 16 × 7, testy na pełnych danych oraz pochodzenie i konflikty dla każdego pola.

Pomiar AC4 na Railway `staging` (30 XI 2026, [dowody T-003](./tasks/T-003-indeks-na-stagingu-railway.md#dowody)):
- budowa: 114,5 s, indeks 1,82 GiB;
- `verify`: 2,1 s;
- odczyt: pierwszy do 220 ms, kolejne 0,5–9 ms;
- pamięć backendu: bez zmian;
- koszt: wolumen około 0,3 USD miesięcznie, w ramach zaakceptowanego budżetu.

Smoke test T-003/B7 przeszedł (30 XI 2026). Każdy z ośmiu czasowników w siedmiu językach ma formy ze źródła z pochodzeniem; AI uzupełnia tylko braki przez `inflection_gaps`. Następnie T-004 i T-005 dodały reguły form składanych z walidacją. Ponowiony smoke test 20 czasowników przeszedł 1 XII 2026; szczegóły i porównanie kosztów są w [T-005](./tasks/T-005-formy-skladane-z-walidacja.md#smoke-test-stagingu-1-xii-2026). Indeks nie jest włączony na becie ani produkcji.

Późniejsze porównanie [E-006/F-005/T-001](../F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md#porównanie-stagingowe-i-wykryte-problemy-4-xii-2026) ujawniło błędny paradygmat DE `erlöschen`, niejednoznaczność ES `freír` i brak odczytów JA. Lokalna weryfikacja 4 XII potwierdziła odrzucenie błędnego paradygmatu, zachowanie hiszpańskiego konfliktu i formy japońskie.

**Odbiór lokalny 5 XII 2026.** [Weryfikator](../../../../../scripts/verify_inflection_mapping.py) na pełnym indeksie przeszedł **44/44 ręcznych oczekiwań**, w tym oryginalne słowa z listy F-003 dla wszystkich **26** kombinacji język × część mowy, dla których wybrano źródło. Tabela obejmuje wszystkie **112** kombinacji; pozostałe 86 nie ma wybranego źródła i nie oznacza braku odmiany. Sprawdzono oczekiwane formy lub konflikty z pochodzeniem dla 31 z 33 wybranych kombinacji źródło × język × POS; segment `unimorph-spa-seg2` nie zawiera rekordów rzeczowników ani przymiotników, co weryfikator sprawdza osobno. Lokalna próba źródło → kontrola na pełnym indeksie i z fałszywym LLM objęła siedem języków ze źródłem; niekompletne wyniki były oczekiwane przy brakujących danych lub odczytach. Szczegóły są w [T-002](./tasks/T-002-formy-wszystkich-jezykow.md#dowody-testów).

To odbiór podłączenia i mapowania, nie dowód językowej poprawności wszystkich źródeł ani zgoda na wydanie. Ryzyka i zabezpieczenia jakości pozostają w [F-005](../F-005-kontrola-i-uzupelnianie/README.md), a wymagania licencji w F-008.

Po dodatkowej kontroli polskich imiesłowów zawężono regułę `pl.aspect_absent`: aspekt niedokonany sam nie dowodzi braku imiesłowu uprzedniego. [T-005](./tasks/T-005-formy-skladane-z-walidacja.md#kontrakt) opisuje wyjątek i zachowanie źródła; ponowiony weryfikator nadal zwraca **44/44** oczekiwań.

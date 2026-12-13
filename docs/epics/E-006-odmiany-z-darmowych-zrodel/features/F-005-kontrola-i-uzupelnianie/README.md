# E-006/F-005 · Wykrywanie i uzupełnianie braków w odmianie

**Status:** `in_progress` — T-001 i T-002 lokalnie `done`; [T-003](./tasks/T-003-ai-rozstrzyga-spory.md) i [T-004](./tasks/T-004-odmiana-dla-kazdego-znaczenia.md) mają kod i testy z fałszywym LLM, ale nie są `done` (`verification_required`) · **Epic:** [E-006](../../README.md).

## Punkt wyjścia i rezultat

Przed zmianą niepusty blok odmiany mógł zostać uznany za gotowy, choć brakowało w nim form. Kontrola w [`enrichment.py`](../../../../../backend/app/lsp/enrichment.py) ocenia teraz wartości względem siatki i zapisuje pochodzenie; samo [`validate.py`](../../../../../backend/app/lsp/validate.py) nadal nie jest kontrolerem kompletności.

Przy tworzeniu nowej karty dla języka z włączonym źródłem mechanizm porównuje jego formy z siatką [F-002](../F-002-siatki-odmian/README.md) i ustala dokładne braki. Formy, których źródło albo reguła nie ustaliły, uzupełnia AI ([T-003](./tasks/T-003-ai-rozstrzyga-spory.md)). Kompletna tabela źródła nie jest jeszcze odmianą karty: źródło opisuje lemat, nie znaczenie. Każda niezależna forma źródła musi zostać powiązana ze znaczeniami ([T-004](./tasks/T-004-odmiana-dla-kazdego-znaczenia.md)). Ustalona jest dopiero forma, którą AI przypisało do znaczenia, forma złożona wyłącznie z takich wejść albo forma wygenerowana przez AI dla tego znaczenia. Powiązane formy źródła nie są nadpisywane. Gdy źródło nie jest włączone, pełne AI również podlega kontroli i może być ponowione dla brakujących pól. Flaga źródeł jest domyślnie pusta; lokalne ukończenie nie oznacza wdrożenia ani oszczędności na produkcji.

## Przebieg

1. Pobranie i dopasowanie danych ze źródeł podłączonych w [F-004](../F-004-mapowanie-form/README.md) na podstawie wyników badania [F-003](../F-003-darmowe-zrodla/README.md).
2. Sprawdzenie względem siatki z F-002: status `complete`, `partial`, `missing` albo `not_applicable`, lista brakujących pól i nieznanych kluczy.
3. Strukturalne `complete` nie woła AI o brakujące pola, ale nie jest odmianą karty, dopóki [T-004](./tasks/T-004-odmiana-dla-kazdego-znaczenia.md) nie powiąże niezależnych form źródła ze znaczeniami. Dla `partial` i sporów braki oraz powiązanie idą w jednym wywołaniu. Dla `missing` AI generuje wymaganą odmianę ze znaczeniami. Dla `not_applicable` nie ma zapytania. Każde znaczenie dostaje pełną odmianę: wspólną albo własną.
4. Ponowne sprawdzenie wyniku AI, zapis pochodzenia pól i wspólnej treści po spełnieniu warunków pełnej karty.

Forma, która nie istnieje dla danego słowa, musi być odróżniona od brakujących danych; nie tworzymy jej na siłę. Nowy wymóg pełnej siatki włączamy dla danej kategorii dopiero, gdy działa cały przebieg jej pozyskiwania i uzupełniania.

## Zakres / poza zakresem

**Zakres:**
- sprawdzanie wszystkich siatek, odrzucanie nieznanych kluczy i lista braków;
- integracja z warunkiem pełnej karty, uzupełnianiem AI i ograniczonymi ponowieniami;
- zapis źródła poszczególnych form, telemetria oraz włączanie osobno dla języków;
- testy bez płatnych wywołań.

**Poza zakresem:**
- badanie źródeł w F-003 oraz ich podłączenie i mapowanie w F-004;
- inne wywołania AI, wyświetlanie i naprawa obecnych kart testowych.

Ocena poprawności językowej i przydatności form jest osobnym zakresem [E-006/F-005/T-002](./tasks/T-002-weryfikacja-jakosci-form.md), nie częścią kontroli strukturalnej T-001.

## Task

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-005/T-001 | [Sprawdzanie i uzupełnianie odmiany](./tasks/T-001-sprawdzanie-i-uzupelnianie.md) | `done` — kontrola, pochodzenie i ograniczone ponowienia także dla pełnego AI |
| E-006/F-005/T-002 | [Weryfikacja jakości i przydatności form](./tasks/T-002-weryfikacja-jakosci-form.md) | `done` — zabezpieczenia znanych błędów i ręcznie sprawdzone próbki, bez gwarancji dla każdego słowa |
| E-006/F-005/T-003 | [AI rozstrzyga pola, których nie ustaliły źródła](./tasks/T-003-ai-rozstrzyga-spory.md) | `in_progress` — kod usuwa listy wyjątków i trwałe `unresolved`; lokalne CI z PostgreSQL przeszło; próbka modelu ze źródłami: `verification_required` |
| E-006/F-005/T-004 | [Pełna odmiana dla każdego znaczenia karty](./tasks/T-004-odmiana-dla-kazdego-znaczenia.md) | `in_progress` — wiązanie i `inflection_variants` są w kodzie; lokalne CI z PostgreSQL przeszło; próbka modelu ze źródłami: `verification_required` |

## Kryteria akceptacji

1. Dla każdej siatki komplet daje `complete`, jeden brak daje `partial` z dokładnym polem, pusty wynik daje `missing`, a brak zastosowania `not_applicable`. Nieznane klucze są wskazywane i odrzucane.
2. Wyjątki, w tym słowo bez liczby pojedynczej, nie powodują żądania nieistniejącej formy. Brak danych nie jest uznawany za brak formy w języku.
3. Testy z fałszywym LLM potwierdzają brak wywołania uzupełniającego luki dla strukturalnego `complete` i dla `not_applicable`, zapytanie wyłącznie o braki dla `partial` oraz pełne uzupełnienie dla `missing`. Formy ze źródła pozostają bez zmian, a wynik jest ponownie sprawdzany. Po T-004 strukturalne `complete` nadal nie woła uzupełnienia luk, ale bez powiązania niezależnych form ze znaczeniami nie daje `ready`. To powiązanie opisuje T-004 i nie jest sprzeczne z tym kryterium.
4. Niepełna odpowiedź AI podlega ograniczeniom ponowień side jobs, bez pętli. Karta jest w pełni gotowa tylko przy `complete` lub uzasadnionym `not_applicable` i spełnieniu pozostałych wymagań; etap nauki ze znaczeniami i przykładami się nie opóźnia.
5. Starszy cache jest ponownie sprawdzany i nie daje gotowości bez wymaganej tożsamości, wersji siatki i pochodzenia; migracja starych kart nie jest wymagana. Telemetria pozwala mierzyć odmiany bez AI według języka i części mowy.

## Zależności i otwarte kwestie

- **Przygotowanie:** siatki [F-002](../F-002-siatki-odmian/README.md); dane i mapowanie można przygotowywać równolegle.
- **Integracja:** [F-003](../F-003-darmowe-zrodla/README.md) i [F-004](../F-004-mapowanie-form/README.md); przygotowanie F-004 nie wymaga ukończenia F-005.
- **Przed implementacją:** wykonawca opisuje format jawnego oznaczenia formy nieistniejącej na podstawie modelu F-002. Próg oszczędności nie blokuje użycia darmowych źródeł.

## Dowody i ograniczenia

Implementacja, testy i pomiary są opisane w [E-006/F-005/T-001](./tasks/T-001-sprawdzanie-i-uzupelnianie.md#dowody-wykonania). Szeroki audyt 166 czasowników w 16 językach wykazał m.in. błędne lub nieużywane formy mimo `complete`. Celowane poprawki zabezpieczają znane wyjątki i kontekst znaczenia. Kontrola pełnego AI obejmuje obecnie wszystkie 14 języków z odmianą czasownika także przy wyłączonym źródle; sprawdza pochodzenie i nie uznaje pojedynczej formy za pełną siatkę. Szczegóły są w [końcowej kontroli](./tasks/T-001-sprawdzanie-i-uzupelnianie.md#końcowa-kontrola-fallbacku-i-jakości-5-xii-2026).

Końcowe lokalne `python scripts\ci_check.py` z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1` przeszło: **1583 testy backendu** bez pominiętych testów pg, cztery testy skryptów oraz kontrole UI strings i LSP. Testy Androida, lint i kompilacja debug przeszły wcześniej.

`complete` oznacza kompletność strukturalną, nie niezależne potwierdzenie poprawności wszystkich form AI. Próbki nie gwarantują jakości całego słownictwa ani powtarzalności modelu. Od 6 XII 2026 kod nie ukrywa już spornych form `clore`, `falloir`, `ある`, `potrafić`, `móc`, `pójść` i `победить`: poprawna kształtem forma zostaje, a brak albo konflikt idzie do AI. Powiązanie ze znaczeniem, w tym `lie`/`hang`, jest w [T-004](./tasks/T-004-odmiana-dla-kazdego-znaczenia.md). Arabskie `3du_m`/`3du_f` są w ścieżce czasownika; samo `3du` nie zamyka pól rodzajowych. Źródła są domyślnie wyłączone; produkcji nie zmieniano. Lokalne `python scripts/ci_check.py` z `REQUIRE_PG_TESTS=1` przeszło (1590 testów backendu). Próbka prawdziwego modelu na włączonym indeksie źródeł pozostaje `verification_required`.

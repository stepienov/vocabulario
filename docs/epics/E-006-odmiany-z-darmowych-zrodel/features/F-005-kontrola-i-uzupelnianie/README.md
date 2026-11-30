# E-006/F-005 · Wykrywanie i uzupełnianie braków w odmianie

**Status:** `verification_required` · **Epic:** [E-006](../../README.md).

## Problem i rezultat

Dziś niepusty blok odmiany może zostać uznany za gotowy, choć brakuje w nim form ([`has_required_inflection`](../../../../../backend/app/lsp/enrichment.py)). Obecna walidacja nie sprawdza pełnej siatki ([`validate.py`](../../../../../backend/app/lsp/validate.py)). Z kolei [prompt odmiany](../../../../../backend/app/lsp/prompts.py) prosi AI o cały paradygmat.

Przy tworzeniu nowej karty mechanizm porównuje formy z darmowego źródła z siatką [F-002](../F-002-siatki-odmian/README.md), ustala dokładne braki i zleca AI uzupełnienie tylko tych braków. Jeśli źródło zna wszystkie wymagane formy, nie wywołuje AI; jeśli nie ma żadnych, AI generuje potrzebną odmianę. Gotowe formy ze źródła nie są nadpisywane przez AI.

## Przebieg

1. Pobranie i dopasowanie danych ze źródeł podłączonych w [F-004](../F-004-mapowanie-form/README.md) na podstawie wyników badania [F-003](../F-003-darmowe-zrodla/README.md).
2. Sprawdzenie względem siatki z F-002: status `complete`, `partial`, `missing` albo `not_applicable`, lista brakujących pól i nieznanych kluczy.
3. Dla `complete` zapis bez AI; dla `partial` zapytanie o braki z posiadanymi formami jako kontekstem; dla `missing` zapytanie o wymaganą odmianę; dla `not_applicable` bez zapytania.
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
- ocena poprawności językowej formy, np. literówek, i poprawianie form ze źródła przez AI;
- inne wywołania AI, wyświetlanie i naprawa obecnych kart testowych.

## Task

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-005/T-001 | [Sprawdzanie i uzupełnianie odmiany](./tasks/T-001-sprawdzanie-i-uzupelnianie.md) | `done` — lokalnie |

## Kryteria akceptacji

1. Dla każdej siatki komplet daje `complete`, jeden brak daje `partial` z dokładnym polem, pusty wynik daje `missing`, a brak zastosowania `not_applicable`. Nieznane klucze są wskazywane i odrzucane.
2. Wyjątki, w tym słowo bez liczby pojedynczej, nie powodują żądania nieistniejącej formy. Brak danych nie jest uznawany za brak formy w języku.
3. Testy z fałszywym LLM potwierdzają brak wywołania dla `complete` i `not_applicable`, zapytanie wyłącznie o braki dla `partial` oraz pełne uzupełnienie dla `missing`. Formy ze źródła pozostają bez zmian, a wynik jest ponownie sprawdzany.
4. Niepełna odpowiedź AI podlega ograniczeniom ponowień side jobs, bez pętli. Karta jest w pełni gotowa tylko przy `complete` lub uzasadnionym `not_applicable` i spełnieniu pozostałych wymagań; etap nauki ze znaczeniami i przykładami się nie opóźnia.
5. Istniejące kompletne odmiany czasowników zachowują zgodność; telemetria pozwala mierzyć odmiany bez AI według języka i części mowy.

## Zależności i otwarte kwestie

- **Przygotowanie:** siatki [F-002](../F-002-siatki-odmian/README.md); dane i mapowanie można przygotowywać równolegle.
- **Integracja:** [F-003](../F-003-darmowe-zrodla/README.md) i [F-004](../F-004-mapowanie-form/README.md); przygotowanie F-004 nie wymaga ukończenia F-005.
- **Przed implementacją:** wykonawca opisuje format jawnego oznaczenia formy nieistniejącej na podstawie modelu F-002. Próg oszczędności nie blokuje użycia darmowych źródeł.

## Dowody ukończenia

Implementacja, testy i pomiar na pełnym indeksie F-004 są opisane w [E-006/F-005/T-001](./tasks/T-001-sprawdzanie-i-uzupelnianie.md#dowody-wykonania). Pełne `ci_check` z PostgreSQL przeszło. Feature czeka na weryfikację środowiskową. Indeks F-004 działa na stagingu Railway, a smoke test [E-006/F-004/T-003](../F-004-mapowanie-form/tasks/T-003-indeks-na-stagingu-railway.md#dowody) potwierdził przebieg źródło → `inflection_gaps` dla siedmiu języków. Do weryfikacji należą jeszcze porównanie kosztu z pełnym `inflection` na tej samej próbce i przegląd próbek przez właściciela. Porównanie kosztu robimy po [F-004/T-005](../F-004-mapowanie-form/tasks/T-005-formy-skladane-z-walidacja.md), który zmniejsza liczbę pól wysyłanych do AI.

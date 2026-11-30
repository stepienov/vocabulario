# E-006/F-002 · Siatki odmian dla części mowy w każdym języku

**Status:** `done` — lokalnie · **Epic:** [E-006](../../README.md).

## Cel

Określić dla każdego języka i części mowy, **jakie formy mogą być potrzebne na karcie**. Przykład: dla polskiego rzeczownika siatka opisze przypadki i liczby, a dla koreańskiego przymiotnika m.in. czas i formy grzecznościowe.

Siatka jest opisem pól, a nie samą odmianą konkretnego słowa. Niektóre słowa nie mają wszystkich form: np. rzeczownik może występować tylko w liczbie mnogiej. Nie wolno więc automatycznie wymagać każdego możliwego pola dla każdego słowa.

## Trzy taski

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-002/T-001 | [Model siatek i wyjątków](./tasks/T-001-model-siatek.md) | `done` — lokalnie |
| E-006/F-002/T-002 | [Siatki dla wszystkich 16 języków](./tasks/T-002-siatki-wszystkich-jezykow.md) | `done` — lokalnie, z opisanymi granicami klasyfikacji leksemu |
| E-006/F-002/T-003 | [Kontrola manifestów i synchronizacji](./tasks/T-003-kontrola-i-synchronizacja.md) | `done` — lokalnie |

Kolejność integracji: **T-001 → T-002 → T-003**. Prace nad opisami języków i przypadkami testowymi mogą zacząć się równolegle; włączenie danych do kodu wymaga uzgodnionego modelu. Połączyliśmy wszystkie języki w jeden task zgodnie z decyzją właściciela z 28.11.2026.

## Zakres

- Jeden model opisu siatek, form i wyjątków dla `verb`, `noun`, `adj`, `adv`, `pron`, `det` oraz opisów liczebników. Siatka przysłówka dotyczy stopniowania tam, gdzie język i słowo je mają. To nie dodaje jeszcze liczebnika jako POS w aplikacji: jego obsługa należy do [E-006/F-006](../F-006-odmiany-wszystkich-czesci-mowy/README.md).
- Dane dla wszystkich 16 kodów L2 według [tabeli w epiku](../../README.md#jakie-odmiany-są-istotne-na-karcie), w tym osobne warianty `pt-br` i `pt-pt`. Zapis jawnie rozróżnia odmianę, nieodmienność oraz sytuację wymagającą rozpoznania cech konkretnego słowa.
- Sprawdzenie struktury manifestów, powiązań kluczy i zgodności obecnych danych czasowników backendu i Androida. Kontrola uwzględnia brakujące oraz błędne dane, nie tylko obecność pliku.
- Przygotowanie danych i etykiet potrzebnych późniejszemu [E-006/F-007](../F-007-odmiany-w-androidzie/README.md). Nowe napisy w Androidzie wymagają wszystkich 17 lokalizacji; sam ekran nie jest częścią tego feature'a.

**Poza zakresem:** pobieranie lub generowanie form; ocena kompletności konkretnej odmiany ([E-006/F-005](../F-005-kontrola-i-uzupelnianie/README.md)); pobieranie danych z darmowych źródeł; wywołania AI; nowe widoki; migracja i uzupełnianie obecnych kart testowych.

## Aktualny stan i ograniczenia

- [`models.py`](../../../../../backend/app/lsp/models.py) ma model siedmiu kategorii z T-001 oraz tri-state `slot_applicability`: cecha brakująca/nieznana daje `None`, nie `False`. `invariant` nie może zawierać slotów. Starsze opisy czasowników, rzeczowników i przymiotników pozostają bez zmian.
- Wszystkie 16 manifestów ma `inflection_grids` v1 i jawny wynik dla każdej kategorii. Pola i wyjątki, zakres dydaktyczny oraz granice klasyfikacji leksemu opisuje [T-002](./tasks/T-002-siatki-wszystkich-jezykow.md). To nie jest generator form ani weryfikacja każdego leksemu.
- [`lsp_sync.py`](../../../../../scripts/lsp_sync.py) porównuje **klucze czasów i form nieosobowych** dla legacy Androida; sprawdza także model siatek, powiązania starych czasów z nowymi polami i językowe warunki kontrolne.
- Nie zastępujemy istniejącego kontraktu czasowników dla aktualnych konsumentów niezapowiedzianą zmianą formatu. Przejście na nowe siatki i widok ODMIANA musi być zgodne z [E-006/F-007](../F-007-odmiany-w-androidzie/README.md); brakujące nowe dane nie mogą po cichu usuwać obecnej koniugacji.

## Kryteria akceptacji feature'a

1. Wszystkie 16 manifestów przechodzą walidację, a każda z siedmiu kategorii opisanych w zakresie ma jawny wynik: siatka, nieodmienność albo zastosowanie zależne od klasy słowa. Brak danych nie udaje nieodmienności.
2. Siatki pokrywają kategorie z tabeli epiku; jawne odstępstwo ma uzasadnienie i źródło. Osobno sprawdzone są `pt-br`/`pt-pt`, japoński i koreański bez odmiany czasownika przez osoby oraz brak takiej odmiany w `zh`/`vi`.
3. Przykłady testowe obejmują formy istniejące, nieregularne i nieistniejące, bez wymuszania nieprawidłowego iloczynu wszystkich osi. Etykiety opisują właściwy język i kategorię.
4. Błędne manifesty: brak kategorii, powielony klucz, nieistniejące odwołanie lub nieprawidłowa siatka powodują jawny błąd kontroli. Testy pokrywają każdy przypadek.
5. Istniejące klucze i odczyt czasowników dla wspieranych klientów zachowują zgodność; kontrola synchronizacji i ukierunkowane testy przechodzą. Nowe siatki nie zmieniają same z siebie statusu gotowości karty.

## Zależności i status

- **Start:** specyfikacja i testy nie wymagają wdrożenia F-001. Implementacja nie może cofnąć jego zakresu. Obowiązują [E-002/F-004](../../../E-002-szybka-nauka/features/F-004-karty/README.md) oraz [E-005/F-001](../../../E-005-wspolna-tresc-kart/features/F-001-wspolna-tresc/README.md).
- **Odbiorcy wyników:** [E-006/F-004](../F-004-mapowanie-form/README.md), [E-006/F-005](../F-005-kontrola-i-uzupelnianie/README.md), [E-006/F-006](../F-006-odmiany-wszystkich-czesci-mowy/README.md) i [E-006/F-007](../F-007-odmiany-w-androidzie/README.md).
- **Wyniki tasków:** konkretny kontrakt modelu powstaje w T-001, lista pól i wyjątków wraz z weryfikacją językową w T-002, a sposób kontroli w T-003. Wykonawca zapisuje te ustalenia w dokumentacji **przed napisaniem zależnego kodu**, nie podejmuje ich po cichu podczas kodowania. Jeżeli odkryje potrzebę zmiany zakresu produktu względem tabeli epiku, wraca do właściciela.
- T-001–T-003 są wykonane lokalnie, a pełne CI przeszło. Późniejsze feature'y muszą ustalić faktyczne cechy i formy konkretnych słów.

## Weryfikacja i dowody

Testy ukierunkowane i pełne `python scripts/ci_check.py` przeszły lokalnie: 1156 testów backendu bez pominięć, 4 testy skryptów, kontrola 17 lokalizacji UI i synchronizacji 16 LSP. Szczegóły środowiska i ponowienia testu czasowego są w [T-003](./tasks/T-003-kontrola-i-synchronizacja.md). Same siatki nie zmieniają gotowości kart ani nie zastępują mapowania cech i form.

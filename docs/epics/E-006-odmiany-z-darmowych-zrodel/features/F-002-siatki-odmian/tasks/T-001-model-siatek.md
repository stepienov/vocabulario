# E-006/F-002/T-001 · Model siatek i wyjątków

**Status:** `done` · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-002](../README.md).

## Cel i rezultat

Zdefiniować wspólny sposób opisu tego, jakie formy mogą wystąpić dla danej części mowy i języka. Z tego opisu skorzystają językowe manifesty, późniejsza kontrola kompletności i Android.

## Zakres

- Rozszerzenie modelu [`LanguageManifest`](../../../../../../backend/app/lsp/models.py) i ładowania manifestu, bez usuwania obecnych pól czasowników używanych przez aplikację.
- Jawne kategorie `verb`, `noun`, `adj`, `adv`, `pron`, `det` oraz opis liczebników. Siatka przysłówka obejmuje stopniowanie tam, gdzie dotyczy. Opis siatki nie włącza nowego POS w wyszukiwaniu/importach.
- Dla każdej kategorii rozróżnić: siatkę form, brak takiej odmiany w języku oraz przypadki zależne od rodzaju słowa. Brak sekcji lub nierozpoznana wartość ma być błędem danych, a nie automatycznym `not_applicable`.
- Opisać klucze i etykiety, dozwolone wartości osi, powiązania i warunki zastosowania pól. Nie zakładać, że wszystkie kombinacje osi istnieją: np. tryb rozkazujący nie musi mieć wszystkich osób; rzeczownik tylko w liczbie mnogiej nie wymaga wymyślonej pojedynczej.
- Rozróżnić **formę niewystępującą w języku dla konkretnego słowa** od formy nieznanej/brakującej. Model musi pozwalać opisać ten wyjątek; samo rozstrzyganie kompletności należy do [E-006/F-005](../../F-005-kontrola-i-uzupelnianie/README.md).
- Zasady stabilnych kluczy, wersjonowania manifestu i zgodności istniejących odbiorców; testy struktury, w tym błędów. Model dotyczy danych językowych, nie przechowuje treści użytkowników.

**Poza zakresem:** opracowanie 16 manifestów (T-002), kontrola wyniku odmiany słowa (F-005), pobieranie form, zapytania LLM, UI i migracja kart.

## Projekt jako część taska

W ramach tego taska wykonawca zapisze konkretny format manifestu **przed implementacją modelu**: nazwy pól i typy, sposób identyfikacji osi i komórek, zapisu warunków oraz wersji. Musi pokazać przykłady dla polskiego rzeczownika, niemieckiego przymiotnika, japońskiego przymiotnika `-i`/`-na` i chińskiego czasownika bez odmiany. Warunki muszą dać się sprawdzić przez F-005 bez interpretowania tekstu przez LLM.

Model ma umożliwiać różne klasy słów bez wywodzenia formy tylko z POS. Nie może uznawać nieznanej klasy słowa za dowód, że wszystkie jej formy istnieją albo że odmiana nie dotyczy.

### Kontrakt formatu v1

Nowe, opcjonalne na czas wprowadzania danych pole `inflection_grids` manifestu ma `version: 1` i obowiązkową mapę `categories` z kluczami `verb`, `noun`, `adj`, `adv`, `pron`, `det`, `num`. Brak całego pola w dotychczasowym manifeście nie zmienia zachowania; brak kategorii w obecnym polu jest błędem. F-002/T-003 ma wymagać pola we wszystkich 16 manifestach po ukończeniu T-002. Obecne `verbs`, `nouns`, `adjectives` i odpowiedź API pozostają bez zmian.

Kategoria zawiera `state` (`grid`, `conditional`, `invariant`), słowniki `axes` i `features` oraz listę `slots`. Każda oś i cecha ma niepuste wartości z jednoznacznymi kluczami i etykietami. `axes` opisuje komórkę widoczną użytkownikowi, a `features` — informacje o danym słowie, które muszą zostać ustalone niezależnie od POS.

Slot ma stabilny `key`, `label`, `axes` (mapa kluczy osi na ich wartości), `kind` (`synthetic` albo `construction`) i `when` (lista warunków `feature`/`one_of`). Warunki łączy się przez AND; wartości `one_of` przez OR. Brak `when` oznacza zastosowanie bez dodatkowych warunków. Nieznana cecha przy ocenie warunku daje wynik **nieznany**, a nie prawdę ani fałsz. `invariant` nie ma slotów ani warunków; `grid` i `conditional` mają co najmniej jeden slot. To jawna lista komórek, nie iloczyn osi. Powtórzone klucze slotów, nieistniejące osie/wartości/cechy i puste etykiety są błędami. Nieistniejącą formę dla leksemu należy potwierdzić osobno w F-005; brak formy w źródle nie jest takim potwierdzeniem.

Przykłady semantyczne w tym formacie (pozostałe pola kategorii pominięte dla czytelności):

- Polski rzeczownik: osie `case` i `number`, slot `genitive_singular` z `axes: {case: genitive, number: singular}` oraz warunkiem `number_class: [singular_and_plural, singular_only]`; slot mnogi warunkowany analogicznie. Nieznana `number_class` nie potwierdza istnienia formy.
- Niemiecki przymiotnik: slot z osiami `case`, `number`, `gender`, `declension`, np. `declension: strong`; stopniowanie jest warunkowane cechą `gradable`.
- Japoński przymiotnik: osobne sloty warunkowane `class: [i]` lub `class: [na]`; formy z łącznikiem mogą mieć `kind: construction`. Brak klasy daje wynik nieznany.
- Chiński czasownik: `state: invariant`, puste `axes`, `features` i `slots`; partykuły nie są slotami odmiany czasownika.

Zmiana znaczenia stabilnego klucza lub semantyki warunków wymaga nowej wersji formatu; dodanie odrębnej komórki nie zmienia istniejącej. Etykieta `label` jest danymi języka nauki, nie tłumaczeniem interfejsu na 17 języków.

## Kryteria i testy

1. Powtórny odczyt zapisanego manifestu zachowuje wszystkie opisane osie, pola i warunki; istniejące odczyty czasowników nadal działają.
2. Testy na syntetycznych manifestach wykrywają brak kategorii, powtórzenie klucza, błędny stan i odwołanie do nieistniejącej osi/wartości. Odróżniają nieodmienność od brakujących danych.
3. Podane wyżej cztery przykłady wyrażają rzeczywiste wyjątki bez fikcyjnych form. F-005 ma jednoznaczne identyfikatory pól, a F-007 może powiązać je z etykietami.
4. Zmiana modelu nie zmienia sama z siebie `learnable`, `ready`, importu ani zawartości karty.

Uruchomić odpowiednie testy [`test_lsp_pl.py`](../../../../../../backend/tests/test_lsp_pl.py), [`test_lsp_all_manifests.py`](../../../../../../backend/tests/test_lsp_all_manifests.py) i nowe testy modelu. Bez produkcji i płatnego LLM.

## Zależności i stan

- **Start:** brak technicznej zależności; implementacja po zapisaniu i uzgodnieniu formatu w ramach tego taska.
- **Integracja:** model jest wejściem dla [E-006/F-002/T-002](./T-002-siatki-wszystkich-jezykow.md) i [E-006/F-002/T-003](./T-003-kontrola-i-synchronizacja.md).
- **Odbiór:** wynik wszystkich testów i zapisany konkretny format, zgodność z obecnymi czytelnikami.
- **Decyzje produktu:** brak dodatkowych decyzji potrzebnych do rozpoczęcia. Techniczny format i wersjonowanie są wynikiem pracy wykonawcy, nie wymogiem zrealizowania taska przed jego rozpoczęciem.
- **Dowody lokalne, 28 XI 2026:** model i walidacja w [`models.py`](../../../../../../backend/app/lsp/models.py), ochrona dotychczasowej odpowiedzi LSP w [`meta.py`](../../../../../../backend/app/api/v1/meta.py) oraz testy w [`test_lsp_inflection_grids.py`](../../../../../../backend/tests/test_lsp_inflection_grids.py). Python 3.12.10, Windows: pierwotne testy modelu i manifestów oraz synchronizacja 16 języków przeszły. Testy nie potwierdzały jeszcze siatek językowych z T-002. Zmiany lokalne, bez wdrożenia.

**Doprecyzowanie semantyki, 28 XI 2026:** `InflectionCategory.slot_applicability(slot, feature_values)` zwraca `True`, gdy warunki są znane i spełnione, `False`, gdy znana cecha wyklucza slot, i `None`, gdy którejś cechy brakuje albo jej wartość jest nieznana. Warunki listy `when` łączy AND, a wartości `one_of` — OR; jawny znany brak zastosowania może więc zwrócić `False`, ale brak klasy nigdy sam nie oznacza nieodmienności. Stan `invariant` nie może zawierać slotów. Regresje obejmują brakującą i nieznaną wartość cechy oraz kategorię nieodmienną.

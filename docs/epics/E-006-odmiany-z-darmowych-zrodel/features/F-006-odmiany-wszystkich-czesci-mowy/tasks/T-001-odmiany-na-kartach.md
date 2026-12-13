# E-006/F-006/T-001 · Odmiany na kartach

**Status:** `in_progress` — backend ścieżki slotów i rozpoznanie `num`; Android i ręczna próbka nie są zrobione · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-006](../README.md).

## Cel

Nowe karty otrzymują odmiany wszystkich części mowy z siatek [F-002](../../F-002-siatki-odmian/README.md), tam gdzie dana forma dotyczy słowa. Odmiana powstaje w przebiegu z [F-005](../../F-005-kontrola-i-uzupelnianie/README.md) i jest zapisywana we wspólnej treści.

## Zakres i kontrakt

1. Rozpoznawanie wszystkich części mowy z F-002 działa spójnie w wyszukiwaniu, normalizacji, imporcie i Androidzie. Zachować obecne aliasy i zachowanie innych części mowy; nie zastępować nierozpoznanego POS fałszywą informacją o nieodmienności.
2. Dla każdej właściwej kombinacji język × część mowy włączyć przebieg F-005: źródła najpierw, AI tylko na braki. Decyzję powiązać z końcowym lematem, językiem i POS; obsłużyć zmianę POS podczas równoległego wzbogacania.
3. Tymczasowe `not_applicable` wprowadzone dla obecnego braku obsługi przez [F-001](../../F-001-bez-platnych-pustych-odmian/README.md) nie może wyłączać nowej wymaganej odmiany. Potwierdzona nieodmienność pozostaje odrębna od braku danych lub błędu.
4. Zapisać formy i ich pochodzenie we wspólnej treści dla tej samej tożsamości słowa i pary języków. Warianty odmiany według znaczeń biorą kontrakt z [E-006/F-005/T-004](../../F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md); F-006 go używa i nie wymyśla drugiego. Schemat karty zostaje `vocabulario.card.v1`. Dane potrzebne wyświetlaniu, w tym potwierdzone oznaczenia nieregularności, przekazać w uzgodnionym kontrakcie F-007; nie zgadywać, że forma jest regularna lub nieregularna.
5. Znaczenia bez przykładów pozostają `pending`/`preparing`; nauka wymaga `learnable` i przykładów, nie czeka na odmianę. Pełne `ready`, `content_is_complete` i wpis w `lexical_entries` wymagają także wymaganej odmiany oraz pozostałych treści. Zachować wspólną treść i osobny postęp użytkowników.
6. Włączać kategorię i język dopiero, gdy działają dla niej wszystkie wymagane części przebiegu, i zachować dotychczasowe zachowanie przed przełączeniem. Błąd źródła lub niepełny wynik AI pozostaje jawny; ponowienia są ograniczone.

**Arabski kontrakt:** obecna karta ma jedno pole osoby `3du`, a siatka F-002 osobne formy 3. osoby liczby podwójnej dla rodzaju męskiego i żeńskiego. Uzgodnić z F-007 i wdrożyć pola pozwalające zachować obie tam, gdzie się różnią; pojedyncza stara wartość nie dowodzi kompletnej odmiany. Uwzględnić obie formy w testach i ręcznej kontroli.

Przed implementacją wykonawca zapisuje na podstawie F-002 i F-005 konkretne zmiany POS, przepływu i kontraktu danych backend–Android oraz plan przełączenia i wycofania. Kontrakt musi zachować odczyt istniejących form czasowników oraz kart bez nowej odmiany.

**Poza zakresem:** budowa źródeł i mapowania, kontrola braków i prompt AI, wyświetlanie tabel, ćwiczenia na odmianę oraz migracja i naprawa obecnych kart testowych.

## Kryteria i testy

1. Dla wszystkich 16 kodów i wszystkich części mowy z siatek testy obejmują odpowiednie nowe karty albo uzasadniony brak odmiany. Przykłady z formami regularnymi, nieregularnymi i wyjątkami są porównane z ręcznym wzorcem; brak formy nie powoduje wymyślania jej.
2. Testy normalizacji, wyszukiwania i importu potwierdzają rozpoznanie kategorii z siatek, także dla aliasów. Android odczytuje odpowiadający im POS; nowe napisy przechodzą kontrolę 17 lokalizacji.
3. Fałszywe źródło i LLM potwierdzają użycie przebiegu F-005 i zachowanie danych źródła. „Kompletne dane” znaczą formy już powiązane ze znaczeniami karty według [E-006/F-005/T-004](../../F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md), nie samą tabelę lematu w źródle. Błędy, niepełny wynik, zmianę POS i opóźnione zakończenie zadania sprawdzono bez prawdziwych wywołań LLM.
4. Dla dwóch użytkowników tej samej pary języków test potwierdza wspólną treść i oddzielny postęp; istniejące odmiany czasowników nie znikają. Zmiana źródła nie nadpisuje automatycznie zapisanej pełnej treści.
5. Testy gotowości sprawdzają brak przykładów, dostępność nauki po przykładach oraz brak pełnego cache przy brakującej wymaganej odmianie lub innych wymaganych danych. Import zachowuje limity 25 pozycji na job i 25 kart na profil na dobę UTC, brak `import_verify` oraz kolejkę po `learnable` lub zapisie adaptive.
6. Ręczna kontrola udokumentowanej próbki każdego języka i objętej części mowy potwierdza poprawność sprawdzonych form. Wynik próbki nie jest dowodem poprawności całego słownika.

Uruchomić odpowiednie testy [`test_pos_normalize.py`](../../../../../../backend/tests/test_pos_normalize.py), [`test_lookup_pos.py`](../../../../../../backend/tests/test_lookup_pos.py), wzbogacania, gotowości i importu oraz testy współdzielonego zapisu na lokalnej testowej bazie. Sprawdzić Android i `python scripts\ci_check.py`; pominięty test nie jest dowodem. Bez produkcji i płatnego LLM.

## Zależności i dowody

- **Przygotowanie:** kontrakty i siatki [E-006/F-002](../../F-002-siatki-odmian/README.md).
- **Integracja:** działający przebieg [E-006/F-005](../../F-005-kontrola-i-uzupelnianie/README.md); widok powstaje w [E-006/F-007](../../F-007-odmiany-w-androidzie/README.md), a wymagania licencji przed wydaniem w [E-006/F-008](../../F-008-atrybucja-zrodel/README.md).
- **Odbiór:** wyniki testów i ręcznej kontroli z wersją kodu i środowiskiem. Brak wymaganego środowiska lub dowodu oznacza `verification_required`, nie `done`.
- **Dowody:** backend nie jest `done`. `num` jest w [`pos_normalize.py`](../../../../../../backend/app/services/pos_normalize.py). Samo arabskie `3du` nie zamyka `3du_m`/`3du_f`. Etykiety Androida i ręczna próbka: `verification_required`.

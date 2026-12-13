# E-006/F-002/T-003 · Kontrola manifestów i synchronizacji

**Status:** `done` — lokalnie · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-002](../README.md).

## Cel

Wykryć brakujące i niespójne definicje odmian, zanim trafią do aplikacji. Potwierdzić, że istniejący kontrakt czasowników backendu i Androida nadal jest zgodny, a nowe siatki można bezpiecznie przekazać kolejnym feature'om.

## Zakres

- Rozszerzyć kontrolę wszystkich 16 manifestów o model i kategorie z [E-006/F-002/T-001](./T-001-model-siatek.md) oraz dane z [E-006/F-002/T-002](./T-002-siatki-wszystkich-jezykow.md).
- Zachować obecną kontrolę `scripts/lsp_sync.py` dla czasowników. Dodatkowo sprawdzać kompletność i integralność nowych definicji, zamiast uznawać porównanie kluczy czasów za kontrolę wszystkich odmian.
- Sprawdzić granicę danych przekazywanych Androidowi: dotychczasowe klucze nadal działają; nowe klucze i etykiety mają jednoznaczne powiązania. Nie deklarować, że nowy widok działa, zanim nie powstanie w [E-006/F-007](../../F-007-odmiany-w-androidzie/README.md).
- Testy pozytywne i negatywne oraz komunikaty wskazujące język, kategorię i błędny klucz. Gdy manifest jest błędny, kontrola kończy się błędem, a nie cichym pominięciem.

**Poza zakresem:** kontrola prawdziwej odmiany konkretnego słowa, uzupełnianie braków, nowe UI, ręczne sprawdzanie kont i produkcyjnej bazy.

## Kryteria i testy

1. Kontrola przechodzi dla wszystkich 16 prawidłowych manifestów oraz porównuje obecne klucze czasów z Androidem.
2. Testy syntetycznie usuwają kategorię, duplikują klucz, wstawiają nieistniejące odwołanie i psują zgodność istniejącego klucza Androida: każdy przypadek kończy się błędem ze wskazaniem problemu.
3. Testy potwierdzają, że nowe dane są dostępne odbiorcom w formacie T-001, a brak nowego widoku nie jest raportowany jako wdrożone wyświetlanie.
4. Ukierunkowane testy [`test_lsp_all_manifests.py`](../../../../../../backend/tests/test_lsp_all_manifests.py), testy kontrolera oraz `python scripts/lsp_sync.py` przechodzą. Przed odbiorem feature'a uruchomić `python scripts/ci_check.py`; pominięte wymagane testy nie są dowodem.
5. W razie nowych kluczy UI kontrola tłumaczeń obejmuje 17 lokalizacji; samo dodanie modelu backendu nie wymaga zmian napisów Androida.

## Zależności i stan

- **Przygotowanie testów:** równolegle z T-001/T-002.
- **Integracja i końcowy odbiór:** [E-006/F-002/T-001](./T-001-model-siatek.md) i [E-006/F-002/T-002](./T-002-siatki-wszystkich-jezykow.md).
- **Praca w tasku:** po ustaleniu formatu w T-001 wykonawca opisuje sposób kontroli nowych definicji przed napisaniem zależnego kodu. Przygotowanie przypadków testowych można zacząć wcześniej.
- **Dowody lokalne, 28 XI 2026:** `scripts/lsp_sync.py` wczytuje wszystkie manifesty, odrzuca błędy YAML/modelu, sprawdza zbiór kodów, siedem kategorii, sloty i osie starego katalogu czasowników, uzgodnione inwarianty dla `ja`, `ko`, `zh`, `vi`, `pt-br` i `pt-pt` oraz klucze Androida. Loader odrzuca powtórzone klucze YAML na dowolnym poziomie. Testy obejmują brak kategorii/odwołania lub slotu, błędne osie, duplikaty slotów i kluczy YAML, nieprawidłowe stany i warunki, rozjazd wariantu PT i kluczy Androida, tri-state cech i wykluczenie nowych siatek z dotychczasowego endpointu. Kontrola `scripts\\lsp_sync.py` przechodzi dla 16 języków. Wyniki ukierunkowanych testów podano w [T-002](./T-002-siatki-wszystkich-jezykow.md).
- **Pełne CI:** `python scripts/ci_check.py` na Windows i Python 3.12.10, z izolowanym PostgreSQL 18 i `REQUIRE_PG_TESTS=1`: **1156 passed, 0 skipped** w backendzie, 4 testy skryptów oraz poprawne kontrole 17 lokalizacji UI i synchronizacji 16 LSP; Ruff dla nowego kodu przeszedł. Pierwsze pełne uruchomienie miało 1155 sukcesów i jeden istniejący niestabilny test czasu na Windows; test przeszedł osobno i przy ponownym pełnym CI bez zmiany niezwiązanego kodu. PostgreSQL zatrzymano i sprawdzono jego stan, a izolowany klaster usunięto.

# E-006/F-007 · Wyświetlanie odmian wszystkich części mowy w Androidzie

**Status:** `ready` · **Epic:** [E-006](../../README.md).

## Problem

Android czyta wyłącznie odmianę czasownika ([`CardInflection.kt`](../../../../../android/app/src/main/java/com/vocabulario/app/data/CardInflection.kt), [`CardDetailContent.kt`](../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/CardDetailContent.kt), [`FlashcardBackContent.kt`](../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/FlashcardBackContent.kt)). Odmiana rzeczownika, przymiotnika i zaimka, nawet zapisana na karcie, nie zostanie pokazana.

## Rezultat

Na dole widoku karty sekcja **ODMIANA** pokazuje odmiany opisane w tabeli epiku, tak jak obecnie odmianę czasowników. Etykiety są właściwe dla części mowy i języka: np. przypadki oraz liczba pojedyncza i mnoga zamiast nazw czasów. Tył fiszki również pokazuje odmianę w odpowiednim układzie. Przykłady:
- tabela przypadek × liczba dla polskiego rzeczownika;
- odmiana mocna, słaba i mieszana dla niemieckiego przymiotnika;
- poziomy grzeczności dla koreańskiego;
- stopnie wyższy i najwyższy dla stopniującego się przysłówka.

Zakres języków i istotnych form opisuje [tabela w epiku](../../README.md#jakie-odmiany-są-istotne-na-karcie).

Formy nieregularne są wyróżnione, gdy ich nieregularność jest potwierdzona w danych; nie zgadujemy jej.

## Zakres / poza zakresem

**Zakres:**
- model danych w Androidzie, w tym Room z obecnym JSON treści;
- komponenty tabel;
- etykiety osi ze wszystkimi 17 lokalizacjami;
- stany ładowania i braku odmiany;
- dostępność;
- obsługa kart bez nowej sekcji, które mogą powstać po resecie przed wdrożeniem odmian. Nie wymaga to migracji obecnych kart testowych ([decyzja E-006](../../README.md#decyzje)).

**Poza zakresem:**
- ćwiczenia na odmianę;
- zmiany backendu poza kontraktem pola.

## Task

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-007/T-001 | [Wyświetlanie odmian na karcie i fiszce](./tasks/T-001-wyswietlanie-odmian.md) | `ready` |
| E-006/F-007/T-002 | [Odmiana według znaczeń na karcie i fiszce](./tasks/T-002-odmiana-wedlug-znaczen.md) | `todo` — kontrakt z F-005/T-004 |

## Kryteria akceptacji

1. Dla syntetycznych kart testowych każdego języka z nową odmianą dolna sekcja ODMIANA na karcie i tył fiszki pokazują właściwe formy i etykiety. Dowodem są zrzuty ekranu z telefonu lub emulatora.
2. Karta bez sekcji odmiany wygląda tak jak dziś.
3. Testy jednostkowe Androida i lint przechodzą: `:app:testDebugUnitTest :app:lintDebug :app:assembleDebug`.
4. `python scripts/check_ui_strings.py` przechodzi: nowe klucze są we wszystkich 17 lokalizacjach.

## Zależności

- Warunek rozpoczęcia: kształt danych z [F-002](../F-002-siatki-odmian/README.md).
- Warunek integracji: [F-006](../F-006-odmiany-wszystkich-czesci-mowy/README.md).
- Zgodność wydań: zmiana dotyczy wyłącznie Androida i nie trafia na Railway. Backend musi wysyłać nowe pole przed wydaniem aplikacji albo razem z nim.

## Otwarte decyzje

**Układ tabeli.** Wykonawca projektuje sposób rozmieszczenia i przewijania form na małym ekranie w T-001 przed implementacją; nie pomijamy odmian tylko dlatego, że są rozbudowane.

## Dowody ukończenia

Brak.

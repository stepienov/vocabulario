# E-006/F-007/T-002 · Odmiana według znaczeń na karcie i fiszce

**Status:** `todo` — zakres gotowy · **Feature:** [E-006/F-007](../README.md) · **Kontrakt danych:** [E-006/F-005/T-004](../../F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md).

## Cel

Gdy znaczenia karty odmieniają się inaczej, sekcja **ODMIANA** pokazuje pełną odmianę każdego z nich, z jasnym wskazaniem, którego znaczenia dotyczy. Przykłady: `lie` „leżeć” *lay, lain* i „kłamać” *lied*; `колено` z trzema liczbami mnogimi; `Band` z różnym rodzajem.

## Kontrakt (z F-005/T-004)

- Schemat karty zostaje `vocabulario.card.v1`. `inflection_variants` jest polem dodatkowym. Starszy klient je ignoruje i czyta tylko `inflection`.
- `inflection` to pełna tabela grupy zawierającej znaczenie 0. Kształt jest bez zmian: `verbs`, `check` i `provenance` są tam, gdzie dziś.
- `inflection_variants` to opcjonalna lista `{ "meanings": [indeksy 0-based], "inflection": { pełna tabela } }`. Znaczenia spoza wariantów należą do `inflection`. Błędny wariant nie psuje widoku `inflection`.
- Dziś karta ma najwyżej trzy znaczenia (`MAX_MEANINGS`). To limit produktu, nie limit schematu. Widok nie zakłada dwóch tabel i nie obcina trzeciej.

## Zakres

- Odczyt `inflection_variants` w [`CardInflection.kt`](../../../../../../android/app/src/main/java/com/vocabulario/app/data/CardInflection.kt) obok obecnego `inflection` i starszego `conjugation`, także z treści zapisanej w Room i offline. Błędny wariant nie może zepsuć widoku `inflection`.
- Brak wariantów: widok jak dziś, bez dodatkowych nagłówków.
- Są warianty: w [szczegółach karty](../../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/CardDetailContent.kt) i na [odwrocie fiszki](../../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/FlashcardBackContent.kt) każda tabela ma nagłówek z numerem i glosą znaczenia, np. „1. leżeć” i „2. kłamać”. Gdy jedna tabela obejmuje kilka znaczeń, nagłówek wymienia je wszystkie. Kolejność tabel odpowiada kolejności znaczeń.
- Różnice cech, np. rodzaj (`der/das/die Band`) albo posiłkowy (`être/avoir`), są widoczne w nagłówku lub tabeli danego wariantu. Wykonawca sprawdza, czy nagłówek karty pokazuje rodzaj lub rodzajnik. Jeśli tak, przy wariantach z innym rodzajem nie może sugerować jednego rodzaju dla wszystkich znaczeń.
- Układ, przewijanie i rozwijanie jak w [T-001](./T-001-wyswietlanie-odmian.md): bez obcinania form, czytelnie na małym ekranie, przy powiększonym tekście, z czytnikiem ekranu i z prawostronnym kierunkiem pisma. Domyślnie rozwinięta jest pierwsza tabela, pozostałe zwinięte; ostateczny układ ustala projekt T-001.
- Stany oczekiwania i wyniku częściowego jak w T-001.
- Nowe napisy, np. etykieta „znaczenie”, we wszystkich 17 lokalizacjach.

**Poza zakresem:** zmiany backendu, ćwiczenia na odmianę i zmiana sposobu nauki.

## Kryteria i testy

1. Testy jednostkowe odczytu: brak wariantów, jeden wariant, dwa warianty, wariant obejmujący kilka znaczeń, błędny wariant (np. indeks spoza zakresu) bez utraty `inflection`, starsze `conjugation`, odczyt offline po ponownym otwarciu.
2. Widok syntetycznych kart `lie`, `passer`, `колено` i `Band` na karcie i fiszce. Zrzuty z telefonu lub emulatora oraz kontrola małego ekranu, powiększonego tekstu i czytnika ekranu.
3. `python scripts\check_ui_strings.py` przechodzi.
4. Z katalogu `android\`: `.\gradlew.bat --console=plain :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest`.

## Zależności

- **Start:** kontrakt z F-005/T-004. Można realizować razem z [T-001](./T-001-wyswietlanie-odmian.md), bo oba zmieniają te same widoki.
- **Wydanie:** backend z T-004 przed wydaniem aplikacji albo razem z nim. Starsze wersje aplikacji pokazują `inflection`, czyli odmianę pierwszego znaczenia. Android nie jest wdrażany na Railway.

## Dowody

Brak — task nie został wykonany.

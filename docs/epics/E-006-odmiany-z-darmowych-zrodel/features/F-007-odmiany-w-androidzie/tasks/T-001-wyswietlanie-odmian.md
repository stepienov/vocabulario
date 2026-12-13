# E-006/F-007/T-001 · Wyświetlanie odmian na karcie i fiszce

**Status:** `ready` · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-007](../README.md).

## Cel

Pokazać formy z siatek F-002 w sekcji **ODMIANA** na dole karty i na odwrocie fiszki. Nazwy i układ odpowiadają językowi oraz części mowy.

## Punkt wyjścia

[`CardInflection.kt`](../../../../../../android/app/src/main/java/com/vocabulario/app/data/CardInflection.kt) odczytuje obecnie odmianę czasowników lub starsze `conjugation`. Wykorzystują ją [szczegóły karty](../../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/CardDetailContent.kt) i [odwrotna strona fiszki](../../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/FlashcardBackContent.kt).

## Zakres i kontrakt

- Odczytać pola i metadane uzgodnione w F-002 i F-006, także ze wspólnej treści zapisanej lokalnie w Room. Pokazać wszystkie dostępne formy z siatki, bez obcinania ze względu na rozmiar tabeli; dla większych odmian umożliwić wygodne przewijanie lub rozwijanie.
- W szczegółach karty sekcja jest na dole, a na fiszce dostępna na odwrocie. Zachować obecne zachowanie czasowników oraz odczyt starszego `conjugation`; karta bez odmiany nie dostaje wymyślonej tabeli.
- Etykiety osi i form mają odpowiadać językowi i części mowy. Obsłużyć teksty we wszystkich 17 lokalizacjach, kierunek pisma i długie wartości. Nieregularność wyróżnić, gdy wynika z wiarygodnych danych; nie oznaczać nieznanej nieregularności jako regularnej.
- Podczas przygotowania zachować aktualne stany oczekiwania; gdy wynik jest częściowy, nie przedstawiać go jako kompletnego ani nie pokazywać brakujących form jako rzeczywistych. Błąd odczytu nie może być po cichu przedstawiony jako brak odmiany.
- Ekran i fiszka pozostają czytelne na małym ekranie i przy powiększeniu tekstu; elementy rozwijania i etykiety są dostępne dla czytnika ekranu. Nie zmieniać sposobu nauki ani dodawać ćwiczeń.
- Arabski: zgodnie z kontraktem F-006 pokazać odrębne formy 3. osoby liczby podwójnej rodzaju męskiego i żeńskiego, gdy się różnią; dotychczasowy pojedynczy klucz `3du` nie wystarcza do przedstawienia obu.

Przed implementacją wykonawca zapisuje kontrakt danych i projekt rozmieszczenia, stanów, przewijania i dostępności dla różnych siatek. Szczegóły układu są częścią tego taska; nie wolno pomijać form dlatego, że tabela duża.

## Kryteria i testy

1. Na syntetycznych kartach każdego języka i każdej stosownej części mowy sekcja na karcie i odwrotna strona fiszki pokazują właściwe dostępne formy i ich etykiety. Sprawdzić także duże siatki, prawostronny kierunek pisma i warianty portugalskiego.
2. Testy obejmują istniejącą odmianę czasownika, starsze `conjugation`, brak odmiany, oczekiwanie, wynik częściowy i błędne dane. Poprzedni prawidłowy widok nie znika, a nieistniejące formy nie są przedstawiane jako istniejące.
3. Testy potwierdzają odczyt po zapisie i ponownym otwarciu karty offline, a także wyróżnienie potwierdzonych form nieregularnych bez fałszywego oznaczania pozostałych.
4. Ręcznie sprawdzić mały ekran, przewijanie, powiększony tekst i czytnik ekranu; zapisać zrzuty lub inne dowody z telefonu/emulatora, wersję aplikacji i środowisko.
5. Wszystkie nowe klucze i tłumaczenia przechodzą `python scripts\check_ui_strings.py`; brak kopiowania angielskich napisów poza regułami tego skryptu.

Uruchomić odpowiednie testy Androida, w tym testy odczytu i stanów, oraz z katalogu `android\` `.\gradlew.bat --console=plain :app:testDebugUnitTest :app:lintDebug :app:assembleDebug`. Niedostępny telefon, emulator lub pominięty test należy zgłosić; to nie jest dowód odbioru.

## Zależności i dowody

- **Przygotowanie:** projekt i syntetyczne dane można opracować na podstawie siatek [E-006/F-002](../../F-002-siatki-odmian/README.md).
- **Integracja:** kontrakt i rzeczywisty zapis z [E-006/F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md); nie wymaga migracji obecnych kart testowych.
- **Wydanie:** backend musi obsługiwać uzgodniony kontrakt przed wydaniem Androida lub razem z nim. Android nie jest wdrażany na Railway.
- **Dowody:** brak — task nie został wykonany.

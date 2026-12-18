# Vocabulario: review kodu przez Copilota

Wspólne zasady projektu (opis, komendy, inwarianty produktu, mapa repozytorium, język, czego nie robić) są w [AGENTS.md](../AGENTS.md), które review Copilota też czyta. Ten plik dodaje tylko styl review. Wybieraj konkretne, istotne uwagi zamiast drobiazgów stylistycznych.

## Na czym skupić review

- Naruszenia inwariantów produktu z `AGENTS.md`.
- Wyścigi i współbieżność przy wzbogacaniu karty, SAVEPOINT-y i blokowanie kolejki importu.
- Przypadkowe dodatkowe wywołania LLM, odczyty N+1 z bazy albo przywracanie pętli odpytywania usuniętych w E-002.
- i18n: nowy klucz `strings.xml` we wszystkich 17 lokalizacjach.
- Sekrety (`.env`, tokeny, adresy baz danych) w commitach.
- Zmiany dokumentacji: status w nagłówku i w indeksie rodzica zmieniony razem, dowody dla twierdzeń o stanie, poprawne linki względne.

## Styl komentarzy

- Komentarze review pisz po polsku (decyzja D-019). Identyfikatory, ścieżki, komendy i nazwy produktów zostaw w oryginale.
- Najpierw waga: błędy, naruszenia inwariantów, bezpieczeństwo, potem czytelność.
- Pomijaj refaktoryzacje „przy okazji”, niezwiązane z diffem.
- Proponując poprawkę, zachowaj ją minimalną i zgodną z istniejącymi wzorcami w zmienianych plikach.

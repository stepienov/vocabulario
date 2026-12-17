# Vocabulario: review kodu przez Copilota

Aplikacja Android + FastAPI do nauki słówek. Wybieraj konkretne, istotne uwagi zamiast drobiazgów stylistycznych.

## Inwarianty produktu (nie łam ich bez wyraźnego zamiaru w PR)

- `learnable` ≠ `ready`. Ćwiczenia, fiszki i wpisywanie wymagają `learnable` **oraz** istniejących przykładów.
- Wzbogacanie karty od znaczeń może pokazywać objaśnienia, gdy `examples_pending` jest prawdą; status zostaje `pending`/`preparing` do zakończenia nauki, potem `learnable`.
- Nie przesuwaj `ready` / `content_is_complete` / `lexical_entries` przed pełne wzbogacanie karty.
- Import: najwyżej **25** pozycji na job i **25** kart z importu na profil na dobę UTC; bez `import_verify`; kolejka profilu przesuwa się po `learnable` (albo po zapisie adaptacyjnym).
- Wyszukiwanie głosowe, mikrofon i STT zostały celowo usunięte. Nie proponuj przywrócenia rozpoznawania mowy na urządzeniu ani endpointu głosowego w backendzie.

## Mapa architektury

- Backend (FastAPI): `backend/app/`; wzbogacanie karty w `services/enrichment.py` + `services/card_jobs.py`, import w `services/import_jobs.py` + trasy importu w `api`.
- Android: `android/app/src/main/java/com/vocabulario/app/`; interfejs w `ui/`, lokalny Room i klienci API w `data/`.
- Kontrakty optymalizacji są w `docs/epics/E-002-szybka-nauka/`, zwłaszcza E-002/F-004/T-003 (nauka i powiązane), E-002/F-005/T-001 (import), E-002/F-004/T-004 (wcześniejsze znaczenia). Dawne numery tasków 10–12 są przypisane w `docs/epics/migracja.md`.

## Bieżąca praca i porządek w repozytorium

- `docs/epics/README.md` to rejestr tematów; bieżący priorytet to `docs/epics/E-001-google-play-beta/README.md`. Stosuj `docs/epics/zasady.md`: epic → feature → opcjonalne taski, stałe ścieżki i hierarchiczne ID, np. E-001/F-004/T-001.
- Zakończone epiki zostają na miejscu z aktualnym statusem i dowodami; nigdy ich nie archiwizuj ani nie zmieniaj ich numerów. Datowane analizy w `sources/` każdego epica są dowodami, a nie drugim aktywnym backlogiem. Historyczne ustalenia F-01…F-16 nie są ID feature'ów.
- Zasady publikacji są w `CONTRIBUTING.md`. Jednorazowe próby, surowe raporty i notatki zależne od komputera trzymaj w ignorowanym `.local/`, a nie w publicznej dokumentacji ani katalogach aplikacji.
- `docs/archive/` to publiczny kontekst historyczny, a nie druga aktywna roadmapa. Nie wznawiaj starych tasków optymalizacji tylko dlatego, że ich specyfikacje są w repozytorium.

## Na czym skupić review

- Wyścigi i współbieżność przy wzbogacaniu karty, SAVEPOINT-y i blokowanie kolejki importu.
- Przypadkowe dodatkowe wywołania LLM, odczyty N+1 z bazy albo przywracanie pętli odpytywania usuniętych przez taski.
- i18n: każdy nowy klucz `strings.xml` musi istnieć we wszystkich 17 lokalizacjach; CI odrzuca skopiowany angielski tekst poza `ALLOW_EN_COPY` w `scripts/check_ui_strings.py`.
- Sekrety (`.env`, tokeny, adresy baz danych) nigdy nie mogą trafić do commitów.
- Zmiany interfejsu Androida **nie** wdrażają się na Railway; wdraża się tylko `backend/`.

## Dystrybucja APK

- Po udanym, sprawdzonym buildzie APK zostaw w `dist/` tylko najnowszy APK o nazwie `Vocabulario.apk`; starsze APK usuń z tego katalogu.

## Weryfikacja

CI to `.github/workflows/ci.yml` → `python scripts/ci_check.py` plus job Androida. Pełna lista komend jest w `CONTRIBUTING.md`; odsyłaj do niej zamiast wymyślać nowe komendy kontrolne.

## Styl komentarzy

- Komentarze review pisz po polsku (decyzja D-019). Identyfikatory, ścieżki, komendy i nazwy produktów zostaw w oryginale.
- Najpierw waga: błędy, naruszenia powyższych inwariantów, bezpieczeństwo, potem czytelność.
- Pomijaj refaktoryzacje „przy okazji”, niezwiązane z diffem.
- Proponując poprawkę, zachowaj ją minimalną i zgodną z istniejącymi wzorcami w zmienianych plikach.

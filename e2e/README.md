# E2E (Maestro): szybki start

Bieżąca praca: [E-001 · beta w Google Play](../docs/epics/E-001-google-play-beta/README.md); scenariusze akceptacyjne: [A-01…A-24](../docs/epics/E-001-google-play-beta/sources/analiza-2026-11-17.md#10-macierz-testów-akceptacyjnych). Zasady repozytorium: [CONTRIBUTING](../CONTRIBUTING.md). Lokalne ani prywatne notatki historyczne nie są potrzebne do uruchomienia tych testów.

## Przygotowanie

1. Emulator + Maestro (`C:\maestro`) + JDK `C:\Java\jdk-17`
2. Backend: `.\start-backend.ps1` (albo `scripts/start-backend.ps1`), z `ENVIRONMENT=development` w `.env`. Bez tego backend używa domyślnych ustawień produkcyjnych i nie montuje tras `/api/v1/dev/*`, których potrzebuje seed; skrypt przygotowania zatrzymuje się wtedy z czytelnym błędem
3. Opcjonalnie dla przepływów z AI: `LLM_MOCK=true` w `.env`, restart backendu
4. Seed użytkownika i kart:

```powershell
.\scripts\e2e-prepare-backend.ps1
```

## Uruchomienie

```powershell
# Podstawowa bramka smoke (6 przepływów, ~4–6 min)
.\scripts\e2e-maestro.ps1

# Pełne pokrycie osiągalnego interfejsu (auth/home/lists/practice/settings/…; wolniej)
.\scripts\e2e-maestro.ps1 -All

# Jedna rodzina testów
.\scripts\e2e-maestro.ps1 -Tags settings
.\scripts\e2e-maestro.ps1 -Tags regression
```

Jeśli emulator pokaże **„Vocabulario isn't responding”**, zapisz ANR i sprawdź logi aplikacji i urządzenia; udane ponowne uruchomienie nie kasuje błędu. Na co dzień wystarczy smoke; `-All`, gdy komputer jest wolny.

## Pokrycie (osiągalny interfejs)

| Obszar | Przepływy | Tag |
|---|---|---|
| Logowanie | A-01, A-03, A-04, A-08, A-09, M-02 | smoke / regression |
| Onboarding | B-01 | regression |
| Ramka ekranu głównego | C-01…C-03, E-03 | smoke / regression |
| Wyszukiwanie / dodawanie | E-01, E-07 | `ai-mock` (wymaga `LLM_MOCK`) |
| Import | F-04 anulowanie; F-01 | regression / `ai-mock` |
| Listy | H-01…H-04 | regression |
| Ćwiczenia | I-01, I-03, I-05, I-08 | regression (karty z seeda) |
| Ustawienia | J-01, J-02, J-04, J-05, J-10–13 | regression |
| Języki | K-07 | regression |

**Na razie poza zakresem:** osierocone trasy (Learning / Profile / Packs), logowanie przez Google, systemowy wybór pliku (SAF), prawdziwe OpenAI bez mocka.

Selektory = `testTag` z Compose jako resource id. Seed: `POST /api/v1/dev/e2e-seed`.

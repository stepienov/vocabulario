---
paths:
  - "android/**"
---

# Android (Kotlin, Compose, Room, Hilt)

- Aplikacja działa offline-first: zapisy idą do Room (`data/local/`), a na serwer przez `SyncWorker` (`data/sync/`). Nie dodawaj zapytań do API tam, gdzie wystarcza stan lokalny, ani pętli odpytywania.
- Zmiana encji Room wymaga nowej wersji bazy, migracji, wyeksportowanego schematu w `android/app/schemas/` i testu migracji w `androidTest`.
- Ekrany: Compose z ViewModelem w `ui/<obszar>/`, zależności przez Hilt (`di/`).
- Tekst interfejsu tylko w `strings.xml`. Nowy klucz dodajesz we wszystkich 17 folderach `values*` (domyślny `values/` po angielsku); `scripts/check_ui_strings.py` odrzuca brakujące klucze i skopiowany angielski tekst poza `ALLOW_EN_COPY`.
- Klucze czasów w `data/LanguagePacks.kt` muszą zgadzać się z manifestami `backend/app/lsp/`; pilnuje tego `scripts/lsp_sync.py`.
- Zmiany Androida nie wdrażają się na Railway. Weryfikacja: komendy Gradle z [CONTRIBUTING.md](../../CONTRIBUTING.md#android-job-android).

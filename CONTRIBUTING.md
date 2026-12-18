# Zasady pracy nad Vocabulario

## Jeden kierunek pracy

Tematy produktu prowadzi [rejestr epików](docs/epics/README.md), obecnie priorytet ma [E-001 · Beta Google Play](docs/epics/E-001-google-play-beta/README.md). [Mapa dokumentacji](docs/README.md) rozdziela epiki, instrukcje, referencje i historię.

- Nowy temat opisujemy jako epic z celem biznesowym; dalej features i taski tylko tam, gdzie potrzebny jest podział. Obowiązują [stałe ID i statusy](docs/epics/zasady.md), np. `E-001/F-004/T-001`.
- Zmiana zachowania wymaga aktualizacji bezpośrednio związanej dokumentacji i weryfikacji.
- Zachowane taski 00–12 są teraz w [E-002](docs/epics/E-002-szybka-nauka/README.md); [mapa migracji](docs/epics/migracja.md) wskazuje nowe ID. Nadal opisują kontrakty nauki/importu, nie kolejkę do automatycznego ponowienia.
- Nie robimy przy okazji porządków refaktoryzacji logiki aplikacji, deployu ani napraw produkcyjnej bazy.

## Co publikujemy

| W Git | Poza Git |
|---|---|
| Kod aplikacji, testy i konfiguracja bez sekretów | `.env`, tokeny, prywatne klucze i dane logowania |
| Szablony `.env.example` / `.env.e2e.example` z fikcyjnymi wartościami | Ustawienia konkretnego komputera i prywatne adresy dostępu |
| Aktualne instrukcje, kontrakty i celowo zachowane archiwum | Surowe logi/raporty, eksporty z baz i dane użytkowników |
| Utrzymywane skrypty z jasnym zastosowaniem | Jednorazowe probe/hammer/repair i płatne eksperymenty |
| Małe, potrzebne fixture'y z ustalonym prawem do publikacji | Niepotrzebne decki/importy, APK/AAB, buildy i cache |

Materiały lokalne trzymaj w `.local/`. Dawny ignorowany `doc/` pozostaje zgodny wstecz, ale nie jest drugim miejscem na bieżący backlog. Automatycznie generowane pliki należy umieszczać w istniejących ignorowanych katalogach wyników.

Przejściowy wyjątek: współdzielony `android/keystore/debug.keystore` pozostaje dla zgodności obecnych APK. Jest celowo udostępnionym kluczem debug, **nie zabezpieczeniem produkcyjnego wydania**. Rozdzielenie od produkcyjnego podpisu należy do [E-001/F-002/T-001](docs/epics/E-001-google-play-beta/features/F-002-wydanie-play/tasks/T-001-release-i-aktualizacja.md); innych keystore'ów nie dodajemy do Git.

Wyjątek dla publicznej alfy: `backend/app/public_web/downloads/Vocabulario-alpha.apk` jest jedynym APK w Git i jest aktualizowany przez PR. To osobny pakiet i prywatny podpis, nie wydanie Play; procedura i kontrola podpisu są w [instrukcji wydania](docs/setup/wydanie-android.md#publiczna-alpha-przed-play). Poprzednie pliki pozostają w historii Git.

`.gitignore` nie usuwa już śledzonych plików ani historii. Wyciek prawdziwego sekretu wymaga jego odwołania/rotacji i osobnej decyzji o historii — nie wystarczy przenieść pliku.

## Dokumentacja bez bałaganu

- Każdy epic ma stały folder `docs/epics/E-NNN-slug/`, features wewnątrz `features/F-NNN-slug/`, a opcjonalne taski w `tasks/T-NNN-slug.md`. Numery features i tasków są lokalne w rodzicu; poza nim podajemy pełne ID.
- Zakończenie zmienia status i dowody, nie ścieżkę. Nie przenosimy ukończonych epików do archiwum, nie renumerujemy i nie odzyskujemy numerów.
- Każdy README rodzica indeksuje dzieci. Status w nagłówku i indeksie aktualizujemy razem; priorytet i zależności nie wynikają z numeracji.
- Analizy i dawne plany danego epica są kontekstem w jego `sources/`, nie równoległym backlogiem. Pierwotne ustalenia F-/B-/A- bety zachowują znaczenie.
- Instrukcje środowiska/usług: `docs/setup/`; opis zachowania i szablony: `docs/reference/`; scenariusze: `docs/testing/`.
- `docs/archive/` pozostaje dla historycznych audytów i dawnych instrukcji niezwiązanych z realizacją epica. Obecność specyfikacji lub kodu nie oznacza statusu `done`.
- Gdy przenosisz plik, aktualizuj linki, ścieżki w instrukcjach i indeks. Linki w Markdown powinny być względne wobec dokumentu.
- Nie publikuj raportów z prawdziwymi kontami, identyfikatorami, treścią importów lub wynikami z produkcji. Do testów używaj danych syntetycznych i wydzielonego środowiska.

## Język

Dokumenty, nowe i zmieniane komentarze w kodzie, commity, PR-y i komentarze review piszemy po polsku. W oryginale zostają identyfikatory, statusy, ID, typy commitów i nazwy produktów. Przykład tematu commita: `fix(E-007/F-009): usuń tryb persist_words`. Pełna reguła i wyjątki są w [zasadach epików](docs/epics/zasady.md#język), a nazwy pojęć w [słowniku terminów](docs/reference/slownik-terminow.md).

## Sprawdzenia przed zmianą i przed publikacją

To jedyna lista komend kontrolnych; inne dokumenty do niej linkują. Źródłem prawdy jest [workflow CI](.github/workflows/ci.yml).

### Backend, skrypty i dokumentacja (job `check`)

Potrzebne: Python 3.12, `uv` 0.13.10 (`python -m pip install uv==0.13.10`; gdy komendy `uv` nie ma w `PATH`, użyj `python -m uv`) i Node.js 22 (bez Node test strony usuwania konta zostanie pominięty). Z katalogu głównego repo:

```powershell
uv sync --frozen --project backend --extra dev
$env:PYTHONIOENCODING = "utf-8"
uv run --frozen --project backend --extra dev python scripts\ci_check.py
```

`start-backend.ps1` nie instaluje zależności `dev`, więc samo uruchomienie backendu nie wystarcza do kontroli.

`ci_check.py` uruchamia kolejno: `ruff` (`backend/`, `scripts/`), napisy UI, zgodność LSP, dokumentację (`check_docs.py`), testy skryptów i testy backendu.

Testy PostgreSQL (`pg`) wymagają osobnej lokalnej bazy `*_test` z `TEST_DATABASE_URL`; fixture wykonuje `TRUNCATE`. Test pominięty nie jest testem zaliczonym: CI ustawia `REQUIRE_PG_TESTS=1`, więc brak bazy albo pominięty test `pg` daje błąd. Ustaw tę flagę lokalnie, gdy zmieniasz kod korzystający z bazy. Szczegóły: [kontrakt testów PostgreSQL](docs/epics/E-002-szybka-nauka/features/F-001-fundamenty/tasks/T-001-testy-postgresql.md).

### Android (job `android`)

Potrzebne JDK 17. Lint przerywa build tylko na błędach, ostrzeżenia go nie blokują.

```powershell
cd android
.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug :app:assembleDebugAndroidTest
```

CI dodatkowo sprawdza opublikowaną alfę (`scripts/check_alpha_apk.py`), buduje testowy release z tymczasowym kluczem (`:app:lintRelease :app:bundleRelease`) i kontroluje wyrównanie 16 KB (`scripts/check_aab_16kb.py`). Lokalnie uruchom te kroki przy zmianie podpisu, buildu release lub bibliotek natywnych; parametry opisuje [wydanie Androida](docs/setup/wydanie-android.md#parametry-release). Job jest pomijany, gdy zmiana na pewno nie dotyczy Androida.

Kontrole wydania (release/AAB, urządzenia) dobieramy według [planu bety](docs/epics/E-001-google-play-beta/sources/analiza-2026-11-17.md#10-macierz-testów-akceptacyjnych).

Zmiana wyłącznie dokumentacji nie wymaga budowania APK. Sprawdź odnośniki i `git diff --check`. Przed commitem przejrzyj także listę dodawanych plików:

```powershell
git status --short
git diff --stat
git diff --cached --stat
git diff --cached --name-status
```

Nie dodawaj plików ignorowanych przez `git add -f`, nie uruchamiaj produkcyjnych skryptów w celu „sprawdzenia” repo. Commit/push, deploy, operacje na produkcji i przepisywanie historii wymagają osobnego uzgodnienia.

## Serwery języka dla Claude Code

`.claude/settings.json` włącza oficjalne pluginy `pyright-lsp` i `kotlin-lsp`. Dzięki nim agent szuka definicji i odwołań przez narzędzie `LSP` zamiast przeszukiwać tekst. Pluginy uruchamiają serwer języka z `PATH`, więc trzeba go zainstalować na każdym komputerze. Bez niego plugin tylko zgłasza błąd startu, a reszta działa.

- **Python:** `npm install -g pyright` (Node.js 22 jest już potrzebny do kontroli). Plugin uruchamia `pyright-langserver`. `pyrightconfig.json` w katalogu głównym wskazuje venv `backend/.venv` i katalog `backend/` jako korzeń importów `app.*`. Typy są wyłączone (`typeCheckingMode: off`), bo pyright służy do nawigacji, a nie jako kontrola CI.
- **Kotlin:** pobierz paczkę serwera dla swojego systemu ze [strony wydań kotlin-lsp](https://github.com/Kotlin/kotlin-lsp/releases), sprawdź sumę SHA-256 z opublikowaną i rozpakuj. Plugin uruchamia komendę `kotlin-lsp`. Na Windows dodaj do `PATH` katalog z plikiem `kotlin-lsp.cmd` (jest przestarzały, ale działa, a ostrzeżenie trafia tylko na stderr). Na macOS i Linux użyj skryptu `kotlin-lsp` z paczki albo `brew install JetBrains/utils/kotlin-lsp`. Na 18 grudnia 2026 serwer daje w tym projekcie symbole pliku i podpowiedzi, ale nie odwołania między plikami.

Serwer indeksuje projekt po starcie, więc pierwsze `findReferences` może zwrócić tylko definicję. Sesję zaczynaj w katalogu głównym repozytorium: sesja uruchomiona w `backend/` lub `android/` ma celowo zablokowane narzędzia do plików i powłoki (`backend/.claude/settings.json`, `android/.claude/settings.json`).

## Powiadomienie, gdy Claude Code czeka

Sygnał, że agent czeka na zgodę albo odpowiedź, to preferencja osobista, więc nie ma go w ustawieniach projektu ([E-007/F-002](docs/epics/E-007-claude-code-workflow/features/F-002-guardrails-and-hooks/README.md)). Kto go chce, dopisuje hook `Notification` do własnych ustawień użytkownika (`~/.claude/settings.json`). Przykład dla Windows, krótki dźwięk:

```json
{
  "hooks": {
    "Notification": [
      {
        "matcher": "permission_prompt|idle_prompt",
        "hooks": [
          {
            "type": "command",
            "command": "powershell",
            "args": ["-NoProfile", "-Command", "[console]::beep(880,300)"],
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

Na macOS zamiast tego `"command": "osascript"` z `"args": ["-e", "display notification \"Claude Code czeka\""]`, a na Linuksie `"command": "notify-send"` z `"args": ["Claude Code czeka"]`.

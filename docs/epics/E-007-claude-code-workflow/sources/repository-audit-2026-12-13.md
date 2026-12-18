# Audyt repozytorium · 13 grudnia 2026

> Tłumaczenie z 18 grudnia 2026 (E-007/F-012, D-019) dokumentu z 13 grudnia 2026; treść, daty, ustalenia i późniejsze dopiski o poprawkach bez zmian.

Datowany dowód dla [E-007](../README.md). To nie jest backlog: praca, którą wywołuje, jest zaplanowana w [E-007/F-009](../features/F-009-repository-cleanup/README.md), a utrzymanie repozytorium w tym stanie to [E-007/F-010](../features/F-010-repository-steward/README.md).

## Metoda

Audyt tylko do odczytu gałęzi `main` i dokumentów E-007, przeprowadzony przez pięciu równoległych agentów review, każdy z jednym obszarem, a potem ręczna weryfikacja najważniejszych ustaleń w kodzie.

| Obszar | Zakres |
|---|---|
| Prywatność i higiena | Wszystkie 749 śledzonych plików, `.gitignore`, ograniczone przeszukanie historii Git |
| Ogólna dokumentacja | 29 plików Markdown poza `docs/epics/`, sprawdzonych względem kodu i konfiguracji |
| Dokumentacja epików | 92 pliki Markdown w `docs/epics/` (około 9900 linii); około 150 ścieżek plików, 80 endpointów i 519 identyfikatorów porównanych z kodem |
| Backend | `backend/app` (128 plików, około 39 000 linii) i `backend/tests` (78 plików, 661 testów); `ruff` uruchomiony tylko do odczytu |
| Android, skrypty, katalog główny, CI | `android/app/src/main` (155 plików, około 39 500 linii), `scripts/`, `infra/`, `.railway/`, `.github/workflows/`, `e2e/` |

Ustalenia oznaczone **verified** zostały ponownie sprawdzone ręcznie po zgłoszeniu przez agentów.

## Podsumowanie

Struktura jest rozsądna. Żadne sekrety nie są śledzone ani obecne w wypchniętej historii, ogólna dokumentacja nie ma zepsutych linków, numeracja epików i indeksy statusów są spójne, a kod ma jedno TODO i żadnych pozostałości wyjść debugowych.

Problemem są rozjazdy treści. Duża część dokumentacji powstała przed implementacją i nigdy nie została uzgodniona z kodem, a kod wycofanych funkcji pozostał w repozytorium. Przy pracy z agentami to najbardziej szkodliwe połączenie: agent czyta nieaktualny opis albo martwy kod i traktuje go jako aktualny.

## 1. Błędy i ryzyka

| # | Ustalenie | Miejsce | Skutek | Status |
|---|---|---|---|---|
| 1.1 | `api_error` jest używane, ale nie zaimportowane | `backend/app/api/v1/sync.py:350` | `LookupError` daje HTTP 500 zamiast zamierzonego 503 | verified; naprawione w [PR #19](https://github.com/stepienov/vocabulario/pull/19) |
| 1.2 | `environment` ma domyślnie `"development"`, a `debug` `True`; trasy deweloperskie są montowane, gdy `environment == "development"` | `backend/app/core/config.py:37-38`, `backend/app/main.py:169` | Jeśli we wdrożonym środowisku brakuje `ENVIRONMENT`, trasy deweloperskie bez uwierzytelniania stają się dostępne, łącznie z trasą usuwającą wszystkie dane nauki; `deployment_errors()` tego nie wyłapuje | verified; naprawione w [PR #19](https://github.com/stepienov/vocabulario/pull/19) |
| 1.3 | `persist_words` ma domyślnie `False` | `backend/app/core/config.py:129` | Wdrożenie, które pominie zmienną, po cichu przestaje zapisywać karty | verified; naprawione w [PR #21](https://github.com/stepienov/vocabulario/pull/21): ustawienie i tryb są usunięte (D-013) |
| 1.4 | Zestawy rodzajników lematów różnią się między backendem a Androidem: dwóm kopiom w Androidzie brakuje `"l"` | `android/.../data/LemmaKeys.kt:3`, `android/.../data/imports/ImportModels.kt:183` względem `backend/app/core/lemma_keys.py` i `CardMembership.kt` | Różne klucze lematów na urządzeniu i na serwerze dla rodzajników z elizją (skróconych przed apostrofem) | verified |
| 1.5 | Lista zmiennych wdrożenia w README jest niekompletna | `README.md:77-90` względem `Settings.deployment_errors()` | Wdrożenie według README nie przechodzi `/health/ready` i zwraca 503 (brakuje np. `AUTH_RATE_LIMIT_KEY`, `SUPPORT_EMAIL`, ustawień poczty i budżetu AI) | verified; naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26): jedna lista zmiennych w `docs/setup/konfiguracja-wdrozenia.md`, zgodność z walidacją pilnuje test |
| 1.6 | `ruff` jest skonfigurowany minimalnie i nigdy nie działa w CI | `backend/pyproject.toml`, `scripts/ci_check.py` | 504 ustalenia przy obecnych ustawieniach domyślnych (31 przy klasycznym `E4,E7,E9,F`); ustalenie 1.1 nie zostało wyłapane | verified; naprawione w [PR #22](https://github.com/stepienov/vocabulario/pull/22): jawny zestaw reguł, `ruff` w `ci_check.py`; odłożone reguły są wymienione w [F-009](../features/F-009-repository-cleanup/README.md#świadomie-zostawione-lub-odłożone) |
| 1.7 | `GET /health` publicznie zwraca `environment` i `persist_words` | `backend/app/main.py:178-184` | Niepotrzebne ujawnienie konfiguracji | reported; naprawione w [PR #19](https://github.com/stepienov/vocabulario/pull/19) |

**Dalsze kroki, 13 grudnia 2026.** Ustalenia 1.1, 1.2 i 1.7 są naprawione w [PR #19](https://github.com/stepienov/vocabulario/pull/19), scalonym i wdrożonym na produkcję 13 grudnia 2026: przy braku `ENVIRONMENT` ustawienia działają w trybie fail-closed (`production`, `debug=false`), `/health` zwraca tylko status, a `sync.py` importuje `api_error`. Sprawdzenie usług Railway w trybie tylko do odczytu pokazało, że `ENVIRONMENT` jest jawnie ustawione w `production` i `staging`, a trasy deweloperskie zwracają 404 w obu, więc ustalenie 1.2 było ukrytym ryzykiem, a nie faktyczną ekspozycją.

## 2. Prywatność

W śledzonych plikach nie ma kluczy API, tokenów, kluczy prywatnych, prawdziwych adresów e-mail ani osobistych ścieżek. Wypchniętą historię przeszukano pod kątem typowych formatów sekretów bez trafień.

| Ustalenie | Miejsce | Zalecane działanie |
|---|---|---|
| Osobiste odniesienie do danych członka rodziny na produkcji | `docs/epics/E-001-google-play-beta/README.md:7` | Przeformułować na „tylko konta należące do opiekuna”; zrobione w [PR #21](https://github.com/stepienov/vocabulario/pull/21) |
| Budżety i ceny dostawców w dokumentach publicznych | README i taski E-001 | Właściciel decyduje, czy zostają publiczne; usunięte w [PR #27](https://github.com/stepienov/vocabulario/pull/27) (D-011) |
| Identyfikator projektu w chmurze i model urządzenia referencyjnego | `docs/setup/wydanie-android.md`, `beta-bramki.md`, `README.md` | Zastąpić neutralnym opisem; zrobione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) |
| Wyglądający na prawdziwy prywatny adres IP w sieci LAN w szablonie | `android/local.properties.example:6` | Użyć symbolu zastępczego; zrobione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) |
| Około 510 lokalnych referencji punktów kontrolnych agentów (`refs/agents/*`) z wczesnymi stanami pracy i lokalną ścieżką katalogu domowego | Tylko lokalne repozytorium, nie ma ich na zdalnym | Nigdy ich nie wypychać; usunąć lokalnie, gdy przestaną być potrzebne |
| Nazwa użytkownika Windows i adres e-mail konta testowego w usuniętych skryptach | Wypchnięta historia | Zaakceptować; przepisywanie historii nie jest uzasadnione |

## 3. Dokumentacja niezgodna z kodem

### Ogólna dokumentacja

- Dwie konkurencyjne ścieżki APK dla testerów: `build-apk.ps1` (build debug, stary adres produkcji) w `README.md` i `build-alpha.ps1` w `docs/setup/wydanie-android.md`; obie zapisują `dist/Vocabulario.apk`. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): zostaje podpisana alfa, D-020.*
- Dwa adresy produkcji używane w dokumentach i szablonach (`vocabulario.io` i domyślny adres Railway). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): `vocabulario.io`; stary adres zostaje w datowanych dowodach i danych testowych.*
- „16” i „17” języków interfejsu używane dla tego samego faktu (16 języków, 17 plików zasobów łącznie z domyślnym). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): fakt zapisany w `scripts/README.md`.*
- CI opisane niekompletnie w `README.md`, `CONTRIBUTING.md` i `.github/copilot-instructions.md`. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): jedna lista w `CONTRIBUTING.md`.*
- Szybki start instaluje bez zależności deweloperskich, więc `ci_check.py` nie da się uruchomić zgodnie z opisem; wersje Pythona i `uv` nie są podane. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a).*
- `scripts/README.md` pomija `check_alpha_apk.py`, `check_aab_16kb.py` i `compact_shared_card_content.py` (ostatni zapisuje do bazy danych). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a).*
- `docs/README.md` nie wymienia E-005, E-006 ani E-007.
- `docs/reference/wzbogacanie-karty-schemat.md` miesza utrzymywany kontrakt z datowanymi pomiarami, rejestrem zmian i stwierdzeniami „dziś”, które przestały być prawdziwe. *Naprawione w [PR #27](https://github.com/stepienov/vocabulario/pull/27) (F-009 etap 2b): kontrakt osobno, pomiary w `sources/` epica E-002.*
- `.env.example` wskazuje nieistniejącą ścieżkę, opisuje ustawienia, których kod nie czyta, i nie ma wymaganych. *Naprawione w [PR #24](https://github.com/stepienov/vocabulario/pull/24) (F-009 etap 1b): poprawna ścieżka, wszystkie pola `Settings`, bez kluczy spoza `Settings` i listy wyjątków; test pilnuje zgodności. Pola `Settings`, których kod nie używa (sekcja 4), usuwa etap 4.*

### Dokumentacja epików

Co najmniej 14 potwierdzonych błędów faktycznych dotyczących kodu, na przykład:

| Dokument | Twierdzi | Kod |
|---|---|---|
| E-001/F-004/T-001 | Hashowanie haseł przez bcrypt, minimum 8 znaków | Argon2, minimum 15 znaków (`backend/app/core/passwords.py`) |
| E-001/F-005/T-001 | Logowanie przez Google bez nonce | Nonce jest ustawiany |
| Taski E-001/F-003 | Bramki `require_identity` / `require_study_access`; plik `TokenRefresher.kt` | Żadne nie istnieje; kod używa `get_verified_user`; plik został zastąpiony. *Linki do pliku prowadzą od [PR #24](https://github.com/stepienov/vocabulario/pull/24) do jego wersji w historii; opis zostaje do etapu 3* |
| E-002/F-001/T-002 | Edytuj `backend/railway.toml` | Plik usunięty; konfiguracja jest w `.railway/railway.ts` |
| Źródła E-002 | Pełne prompty systemowe | Różnią się od promptów w `backend/app/ai/prompts/v1.py` |

Pozostałe ustalenia dotyczące epików:

- Osiem linków wskazuje kotwicę sekcji polityki konta, której nazwę zmieniono potem na „historyczną” i która nadal opisuje wycofaną zmianę adresu e-mail. *Kotwice poprawione w [PR #24](https://github.com/stepienov/vocabulario/pull/24), a `check_docs.py` zgłasza odtąd każdy zepsuty link; treść sekcji zostaje do etapu 3.*
- Niewłaściwe statusy: wycofany task zmiany adresu e-mail ma `done` zamiast `cancelled`; trzy taski istniejące tylko jako specyfikacja mają `done` bez dowodów implementacji.
- Dwa formaty nagłówków w epikach; kilka źródeł nadal nazywa analizę bety „bieżącym planem”, wbrew [zasady.md](../../zasady.md).
- E-005 opisuje scalony kod jako „tę gałąź”.
- E-002 ma 13 tasków w `verification_required` bez zapisanych dowodów.
- Rozmiar: E-001 i E-002 to 72% dokumentacji epików; największy plik źródłowy to dziennik pracy o długości 1279 linii.
- Canvas `.tsx` działający tylko w Cursorze w źródłach E-004.

## 4. Martwy kod, dublowanie i struktura

### Backend

- Martwe funkcje, około 1500–2000 linii: usługa zmiany adresu e-mail i jej schematy, `services/import_ai.py` z promptami i schematem, `_verify_ready_lemmas` z promptem `import_verify` (sprzeczne z opisanym inwariantem „bez `import_verify`”), około dziesięciu funkcji w `services/lookup_candidates.py`, `lsp/tense_labels.py`, nieużywane prompty i zaślepka push dla API Google, które już nie istnieje.
- Nieużywane ustawienia i zależności: `redis_url` i pakiet `redis`, `alembic`, `llm_provider`, `llm_rate_limit_per_minute`, `llm_max_retries`, dwa nieużywane ustawienia OAuth i drugi punkt wejścia migracji.
- Zdublowane funkcje pomocnicze: usuwanie rodzajnika z początku w pięciu miejscach, normalizacja tekstu w czterech, klucz pary języków budowany ręcznie w kilku modułach.
- Mylące nazwy: dwa moduły `enrichment`, dwa pakiety `schemas`, „LSP” oznaczające Language Spec Package.
- Duże pliki: `api/v1/learning.py` (1738 linii, router z logiką biznesową), `services/llm.py` (1476 linii, w tym duży mock w kodzie produkcyjnym).
- Nazwy modeli wpisane na stałe w promptach nadpisują ustawienia modeli.
- Deduplikacja jobów w procesie zakłada jedną replikę; to założenie nie jest opisane.
- Testy importują funkcje pomocnicze z innych modułów testowych; `test_email_change.py` testuje inną funkcję; brak bezpośrednich testów `services/srs.py` i `services/import_urls.py`.

### Android

- Około 840 linii nieosiągalnych ekranów (Learning, Profile, Packs) i nieużywany callback.
- Cztery pliki powyżej 2000 linii (`HomeScreen.kt`, `TenseUiLabels.kt`, `HomeViewModel.kt`, `LearningRepository.kt`).
- `TenseUiLabels.kt` jest generowany przez `scripts/lsp_fill_ui_labels.py`, ale nie ma nagłówka „generated”.
- Brak katalogu wersji Gradle; wersje powtarzają się w plikach buildu.

### Katalog główny, skrypty i CI

- Dwa skrypty startowe backendu i dwa sposoby instalacji (`pip install -e .` i `uv sync`).
- `scripts/i18n_export_gaps.py` zapisuje do `docs/` pod ścieżką, której `.gitignore` nie obejmuje; nieaktualne wpisy w `.gitignore`.
- Skrypt o nazwie `*_test.py`, który nie jest testem.
- CI uruchamia się dla nieistniejącej gałęzi `master`, nie ma grupy concurrency ani filtrów ścieżek, więc zmiana samej dokumentacji uruchamia pełny job Androida. Naprawione w [PR #22](https://github.com/stepienov/vocabulario/pull/22).
- Redis jest uruchamiany przez `infra/docker-compose.yml`, ale nieużywany.

### Instrukcje dla agentów

- `.github/copilot-instructions.md` opisuje CI i proces wzbogacania kart niekompletnie.
- Lokalne reguły Cursora odwołują się do plików, które już nie istnieją.
- Nie ma jeszcze wspólnego `CLAUDE.md` ani `AGENTS.md` ([E-007/F-001](../features/F-001-repository-foundation/README.md)).

## 5. Zalecana kolejność

Porządki są przed napisaniem `CLAUDE.md`, żeby kontekst opisywał czyste repozytorium. Plan, zakres i kryteria akceptacji są w [E-007/F-009](../features/F-009-repository-cleanup/README.md). Zapobieganie powrotowi do tego stanu to [E-007/F-010](../features/F-010-repository-steward/README.md).

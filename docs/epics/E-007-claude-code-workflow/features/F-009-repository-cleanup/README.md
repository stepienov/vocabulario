# E-007/F-009 · Porządki w repozytorium i dokumentacji

**Status:** `in_progress` · **Epic:** [E-007](../../README.md) · **Kolejność:** etapy 0–2 przed [F-001](../F-001-repository-foundation/README.md); etapy 3–5 równolegle z etapami rolloutu 1–2 (decyzja D-005)

## Problem

[Audyt repozytorium z 13 grudnia 2026](../../sources/repository-audit-2026-12-13.md) nie znalazł sekretów i potwierdził rozsądną strukturę, ale wykazał istotne rozjazdy treści: dokumentację sprzeczną z kodem, kod pozostawiony przez wycofane funkcje, zdublowane funkcje pomocnicze i skrypty oraz kilka prawdziwych błędów. Agent pracujący w tym repozytorium czyta nieaktualny opis albo martwy kod i traktuje go jako aktualny. Napisanie `CLAUDE.md` na takim stanie utrwaliłoby to zamieszanie.

## Rezultat

Repozytorium mówi prawdę: dokumentacja zgadza się z kodem, martwy kod i nieużywane ustawienia znikają, każde rutynowe zadanie da się wykonać w jeden sposób, a deterministyczne kontrole w CI nie pozwalają wrócić najczęstszym rodzajom rozjazdów. `CLAUDE.md` ([F-001](../F-001-repository-foundation/README.md)) powstaje potem na czystej bazie.

## Etapy

Każdy etap to jeden mały PR. Numery etapów wyrażają kolejność; zmiany zachowania ograniczają się do błędów wymienionych w etapie 0.

| Etap | Zakres | Sekcje audytu | Rozmiar |
|---|---|---|---|
| 0 · Pilne poprawki | Naprawione w [PR #19](https://github.com/stepienov/vocabulario/pull/19) (scalony 13 grudnia 2026): import `api_error` w `sync.py`, domyślne ustawienia środowiska w trybie fail-closed, konfiguracja usunięta z `/health`. Tryb `persist_words` (D-013) i osobiste odniesienie w README E-001 są usunięte w [PR #21](https://github.com/stepienov/vocabulario/pull/21), który zamyka etap 0. Dalsza poprawka E2E (czytelny błąd, gdy `/dev/e2e-seed` zwraca 404 bez `ENVIRONMENT`) jest w [PR #20](https://github.com/stepienov/vocabulario/pull/20), scalonym 13 grudnia 2026 | 1.1–1.3, 1.7, 2 | S |
| 1 · Kontrole jakości | Podzielony na dwa PR-y. **1a** w [PR #22](https://github.com/stepienov/vocabulario/pull/22): jawna konfiguracja `ruff` (z regułami dla FastAPI, przypięta wersja), bezpieczne automatyczne i ręczne poprawki, `ruff` dla `backend/` i `scripts/` w `ci_check.py`; CI bez `master`, z grupą concurrency i jobem `changes`, który pomija job Androida tylko przy znanym diffie bez plików Androida. **1b** w [PR #24](https://github.com/stepienov/vocabulario/pull/24): `scripts/check_docs.py` w `ci_check.py` sprawdza linki i kotwice we wszystkich śledzonych plikach Markdown oraz status w nagłówku każdego epica, feature'a i taska, jego wpis w indeksie rodzica i zgodność obu; test `backend/tests/test_env_example.py` pilnuje, by `.env.example` opisywał każde pole `Settings` i nie miał kluczy spoza listy wyjątków. Poprawione 11 zepsutych linków (3 do usuniętego `TokenRefresher.kt` teraz prowadzą do wersji pliku w historii, 8 kotwic do przemianowanej sekcji polityki konta; jej treść zostaje do etapu 3). `.env.example` uzupełniony o 25 brakujących ustawień, bez 4 nieczytanych kluczy (`SENTRY_DSN`, `FEATURE_*`) i z poprawną ścieżką do `docs/setup/railway-cli.md`. Odłożone reguły `ruff`: zob. [Świadomie zostawione lub odłożone](#świadomie-zostawione-lub-odłożone) | 1.6, 3 | S |
| 2 · Ogólna dokumentacja | Podzielony na dwa PR-y. **2a** w [PR #26](https://github.com/stepienov/vocabulario/pull/26): `docs/setup/konfiguracja-wdrozenia.md` jako jedyna lista zmiennych, pilnowana testem `backend/tests/test_deployment_docs.py`; jeden adres produkcji `vocabulario.io`; jedna ścieżka APK dla testerów (D-020); komendy CI tylko w `CONTRIBUTING.md`; uzupełnione indeksy; neutralne opisy telefonu, projektu Google Cloud i adresu LAN. **2b** w [PR #27](https://github.com/stepienov/vocabulario/pull/27): `docs/reference/wzbogacanie-karty-schemat.md` jest samym kontraktem porównanym z kodem, a pomiary, decyzje i rejestr zmian są w `sources/` epica E-002; kwoty budżetów i ceny dostawców usunięte z E-001 (D-011). Zakres całości: jedna pełna tabela zmiennych wdrożenia, do której odsyłają README i runbooki; jeden adres produkcji; jedna ścieżka APK dla testerów; pełna lista komend CI w jednym miejscu; kompletne `docs/README.md` i `scripts/README.md`; podział `wzbogacanie-karty-schemat.md` na kontrakt i datowane dowody; neutralne opisy urządzenia, identyfikatorów chmury i adresu IP w sieci LAN | 1.5, 2, 3 | S–M |
| 3 · Dokumentacja epików | Poprawne statusy (`cancelled` dla wycofanej pracy; taski istniejące tylko jako specyfikacja przeklasyfikowane albo uzupełnione o dowody); poprawione linki i sekcja polityki konta; usunięte nieaktualne sekcje „stan kodu” i linki do numerów linii; jeden format nagłówka i szablony w `docs/epics/`; jeden baner dla `sources/`; jedna weryfikacja zamykająca E-002; archiwizacja albo skrócenie największych dzienników pracy; zastąpienie canvasu działającego tylko w Cursorze | 3 | M |
| 4 · Martwy kod i zależności | Usunięcie martwych funkcji backendu, promptów, ustawień, `redis`, `alembic` i drugiego punktu wejścia migracji; usunięcie albo jawne odłożenie nieosiągalnych ekranów Androida; jeden zestaw rodzajników lematów z testem zgodności backend ↔ Android; scalenie funkcji pomocniczych do tekstu; usunięcie `CardResponse.persisted` (zawsze `true` od etapu 0, D-013) razem z `card.persisted` w Androidzie | 1.4, 4 | M |
| 5 · Struktura | Jeden skrypt startowy backendu w `scripts/` przez `uv`; przeniesienie albo wycofanie skryptów buildu z katalogu głównego; poprawiona ścieżka wyniku `i18n_export_gaps.py` i `.gitignore`; zmiana nazwy źle nazwanego skryptu testowego; nagłówek „generated” w `TenseUiLabels.kt`; opisanie założenia o jednej replice i zasady migracji | 4 | S–M |

Etapy 3 i 4 używają `/batch` do mechanicznych zmian w wielu plikach (ujednolicenie nagłówków epików, zastąpienie zdublowanych funkcji pomocniczych), żeby każda jednostka była zmianą możliwą do review.

Podział największych plików (`learning.py`, `llm.py`, `HomeScreen.kt`, `HomeViewModel.kt`, `LearningRepository.kt`) **nie** należy do tego feature'a. To praca o rozmiarze L i wymaga własnego taska po zakończeniu porządków.

## Zakres

- Sześć powyższych etapów, każdy jako osobny PR z własnymi kontrolami.
- Aktualizacja każdego dokumentu, którego dotyczy zmiana, w tym samym PR.

## Poza zakresem

- Nowe zachowanie produktu. Etap 0 naprawia błędy; nie zmienia funkcji.
- Operacje na produkcji. Każda zmiana konfiguracji na Railway jest zlecana osobno.
- Przepisywanie historii Git.

## Kryteria akceptacji

1. Każde ustalenie z sekcji 1–4 audytu jest naprawione albo zapisane w tym README jako świadomie zostawione, z powodem.
2. `python scripts/ci_check.py` uruchamia `ruff`, kontrolę linków Markdown, kontrolę struktury epików i kontrolę `.env.example`, a CI uruchamia je przy każdym PR.
3. Wdrożenie wykonane według dokumentacji przechodzi `/health/ready` w konfiguracji staging.
4. Żądanie do tras deweloperskich zwraca 404, gdy `ENVIRONMENT` nie jest ustawione.
5. Test zgodności rodzajników backend ↔ Android istnieje i przechodzi.
6. Żaden utrzymywany dokument nie podaje adresu, pliku, funkcji ani ustawienia, które nie istnieje (sprawdzane kontrolą linków i ręczną próbką 30 odwołań). Utrzymywane dokumenty to dokumenty w katalogu głównym, `docs/setup/`, `docs/reference/`, `docs/testing/` oraz README epików, feature'ów i tasków. Datowane dowody w `sources/` i `archive/` celowo opisują wcześniejszy kod ([zasady.md](../../../zasady.md)); są z tego wyłączone, ale mają datowany baner z etapu 3.

## Weryfikacja

PR każdego etapu zapisuje uruchomione komendy i ich wyniki. Stan końcowy jest sprawdzany przez ponowne przejście obszarów audytu w nowej sesji i porównanie z raportem bazowym.

## Świadomie zostawione lub odłożone

Ustalenia lub kontrole, które celowo nie są jeszcze naprawione, z powodem (kryterium akceptacji 1).

| Pozycja | Powód | Wznowić, gdy |
|---|---|---|
| Reguła `ruff` `FAST002` (zależności jako `Annotated[...]`) | Około 255 mechanicznych zmian w routerach, wiele w plikach zmienianych przez otwarty PR #17 z E-006; przepisanie bez konfliktów wymaga wcześniejszego scalenia tego PR | PR #17 z E-006 jest scalony |
| Zestaw reguł `ruff` `I` (sortowanie importów) | Zmienia kolejność importów w 34 plikach, z których kilka zmienia PR #17 | PR #17 z E-006 jest scalony |
| `ruff` `E402` w `backend/tests/conftest.py` | Zostawione przez `per-file-ignores`: środowisko testowe jest konfigurowane przed importem aplikacji, więc kolejność jest celowa | Nie planujemy |
| `# noqa` dla `B039` (`llm_usage.py`), `ASYNC230` (`restore_recovery.py`), `E402` (`scripts/check_alpha_apk.py`) | Fałszywe alarmy z powodem przy każdym `noqa`: domyślna wartość zamrożonej dataclass, jednorazowe narzędzie wiersza poleceń i import po ustawieniu `sys.path` | Nie planujemy |

## Decyzje

| ID | Decyzja | Etap |
|---|---|---|
| D-011 | Konkretne budżety i ceny dostawców są usuwane z dokumentów publicznych. Nazwy zmiennych i mechanizm (`AI_MONTHLY_WARN_USD`, `AI_MONTHLY_HARD_USD`) pozostają opisane; wartości są w konfiguracji środowiska i prywatnych notatkach | 2 |
| D-012 | Nieosiągalne ekrany Androida (Learning, Profile, Packs) są usuwane. Historia je zachowuje; odłożone epiki opisują zamiar produktowy, a nie ten kod | 4 |
| D-020 | Testerzy dostają wyłącznie podpisaną alfę (`build-alpha.ps1`); `build-apk.ps1` jest usunięty. Dwa skrypty zapisywały ten sam `dist/Vocabulario.apk`, a build debug ma publiczny klucz | 2 |
| D-013 | Tymczasowy tryb `persist_words = false` jest usunięty; karty są zawsze zapisywane. Testy, które na nim polegają, są przepisane | 0 |

## Zależności

- **Start:** brak.
- **Następnie:** [F-001](../F-001-repository-foundation/README.md) zaczyna się po etapie 2 i ponownie przegląda `CLAUDE.md`, gdy ten feature ma status `done`; kontrole z etapu 1 stają się deterministyczną podstawą dla [F-010](../F-010-repository-steward/README.md).
- **Ograniczenia:** trwające prace nad E-006 (PR #17) dotykają kodu odmian; etap 4 jest z nimi uzgadniany, żeby uniknąć konfliktów.

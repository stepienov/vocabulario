# E-006/F-004/T-003 · Indeks odmian na stagingu Railway

**Status:** `done` · zakres A i B wykonany, smoke test B7 przeszedł 30 XI 2026 · **Priorytet:** przed weryfikacją środowiskową F-004 i F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Przygotować infrastrukturę do testowania indeksu odmian F-004 i kontroli F-005 na **stagingu Railway**. Indeks jest budowany i odczytywany w środowisku zbliżonym do produkcji, a backend jawnie zgłasza brak lub uszkodzenie indeksu.

Ten task zamyka bramkę AC4 feature'u F-004: pomiar rozmiaru, czasu budowy i odczytu oraz kosztu poza maszyną lokalną. Umożliwia też weryfikację F-005 na stagingu.

## Stan wyjściowy (30 XI 2026)

- **Indeks:**
  - lokalny SQLite z 10 źródłami i 10 949 897 rekordami, około 1,83 GiB, w ignorowanym `.local`;
  - da się go odtworzyć z przypiętych artefaktów i SHA-256 z tabeli w [T-002](./T-002-formy-wszystkich-jezykow.md);
  - przy tworzeniu karty jest tylko odczytywany.
- **Ustawienia:** `INFLECTION_SOURCE_INDEX` i `INFLECTION_CHECK_LANGS` w [`config.py`](../../../../../../backend/app/core/config.py). Lista języków jest domyślnie pusta, więc produkcja działa po staremu.
- **Brak indeksu przy włączonym języku:**
  - [`enrichment.py`](../../../../../../backend/app/lsp/enrichment.py) loguje `source_error` i nie wywołuje AI;
  - odmiana karty pozostaje niekompletna;
  - readiness tego nie wykrywa.
- **[`Dockerfile`](../../../../../../backend/Dockerfile):**
  - kopiuje do obrazu tylko `backend/app`;
  - [`scripts/import_inflection_source.py`](../../../../../../scripts/import_inflection_source.py) nie trafia do obrazu, więc w kontenerze Railway nie da się dziś zbudować indeksu;
  - proces działa jako użytkownik `10001`.
- **[`.railway/railway.ts`](../../../../../../.railway/railway.ts):**
  - jedna usługa backendu, jedna replika w `europe-west4`;
  - healthcheck `/health/ready`;
  - brak wolumenu i środowiska staging.
- **Staging** jest zaprojektowany w [E-001/F-008/T-002](../../../../E-001-google-play-beta/features/F-008-jakosc-i-operacje/tasks/T-002-srodowiska-i-konfiguracja.md), ale jeszcze nie istnieje. Limit dodatkowej infrastruktury to najwyżej 50 EUR miesięcznie ([T-004](../../../../E-001-google-play-beta/features/F-008-jakosc-i-operacje/tasks/T-004-monitoring-koszty-i-incydenty.md)).

## Decyzja wykonawcza

**Indeks trzymamy w pliku SQLite na wolumenie Railway**, podpiętym do usługi backendu, np. `/data/inflection.sqlite`. Uzasadnienie:
- koszt rzędu ułamka USD miesięcznie;
- odczyt lokalny, bez sieci i bez obciążania PostgreSQL.

**Odrzucone warianty:**
- **Indeks w PostgreSQL:** rosną backupy i PITR, a odtwarzalne dane mieszają się z danymi użytkowników.
- **Indeks w obrazie Dockera:** obraz rozrasta się o około 2 GB przy każdym deployu.
- **Osobna usługa:** wyższy koszt bez korzyści.

**Kopia na każdą replikę:** wolumen Railway obsługuje jedną instancję. Przy kilku replikach każda potrzebuje własnej kopii. To ograniczenie zapisujemy, ale nie rozwiązujemy w tym tasku.

## Zakres A · kod (agent, bez zgód na infrastrukturę)

1. **Budowa indeksu w kontenerze.**
   - Logika budowy jest w pakiecie `app`: `python -m app.services.inflection_index`. [`scripts/import_inflection_source.py`](../../../../../../scripts/import_inflection_source.py) zostaje lokalnym narzędziem do importu pojedynczego źródła.
   - Polecenie `build` buduje komplet źródeł wymaganych przez `QUALIFIED_SOURCES` w [`inflection_mapping.py`](../../../../../../backend/app/services/inflection_mapping.py). Źródła, adresy URL i SHA-256 bierze z rejestru w kodzie, a nie z ręcznie wklejanych argumentów.
2. **Atomowa podmiana.**
   - Pełny indeks powstaje w pliku tymczasowym na tym samym wolumenie. Po imporcie wszystkich źródeł i kontroli (`PRAGMA quick_check`, rewizja i SHA-256, liczba rekordów na źródło) zastępuje plik docelowy przez `os.replace`.
   - Błąd pobrania, SHA-256, parsowania albo brak miejsca zostawia poprzedni indeks bez zmian i kończy polecenie niezerowym kodem.
   - Polecenie ma też tryb `verify`, który tylko sprawdza istniejący plik.
3. **Zachowanie odczytu.**
   - Działający proces nie widzi częściowego indeksu.
   - Opisać, kiedy po podmianie zaczyna czytać nowy plik: nowe połączenie albo najpóźniej restart. Dodać test, jeśli połączenia są cache'owane.
4. **Readiness.**
   - Gdy `INFLECTION_CHECK_LANGS` nie jest pusta, `/health/ready` w [`readiness.py`](../../../../../../backend/app/core/readiness.py) sprawdza trzy rzeczy:
     - czy plik `INFLECTION_SOURCE_INDEX` istnieje i otwiera się w trybie tylko do odczytu;
     - czy tabela `sources` zawiera wszystkie źródła wymagane przez włączone języki;
     - czy wersja i SHA-256 tych źródeł zgadzają się z rejestrem.
   - Wynik kontroli jest cache'owany do zmiany `mtime` lub rozmiaru pliku. Readiness nie skanuje tabeli `forms` i mieści się w obecnym limicie 2 s.
   - Odpowiedź publiczna pozostaje `200 {"status":"ok"}` albo `503`. Log podaje tylko kategorię błędu, np. `inflection index missing` albo `inflection source mismatch`, bez ścieżek i sekretów.
   - Z pustą listą języków readiness nie dotyka indeksu.
5. **Walidacja ustawień.** `deployment_errors()` zgłasza:
   - `inflection_check_langs`, gdy lista zawiera kod spoza manifestów LSP;
   - `inflection_source_index`, gdy lista języków jest niepusta, a ścieżki brak.
   Zwraca same nazwy pól, zgodnie z istniejącym kontraktem.
6. **Testy bez sieci i płatnych wywołań.** Pokrywają:
   - atomową budowę na małych artefaktach testowych, w tym przerwanie w połowie i zły SHA-256;
   - `verify`;
   - macierz readiness: pusta flaga, brak pliku, uszkodzony plik, brak źródła, niezgodna rewizja, poprawny indeks;
   - nowe błędy `deployment_errors()`.

   Dowodem jest pełne `python scripts\ci_check.py` z `REQUIRE_PG_TESTS=1`.
7. **Runbook** w sekcji niżej, z dokładnymi poleceniami po wdrożeniu kodu.

**Poza zakresem A:**
- zmniejszanie indeksu, czyli usuwanie nieużywanych POS, slotów i surowego payloadu: to osobny task, jeśli pomiar w zakresie B pokaże taką potrzebę;
- zmiany mapowania i kontroli F-005.

## Zakres B · staging Railway (wymaga zgody właściciela)

Każdy krok tej części wykonuje właściciel, albo agent z jawnie przekazanym dostępem Railway CLI, i dopiero po akceptacji kosztu. Agent nie tworzy kont ani usług i nie odczytuje istniejących sekretów.

1. **Kosztorys.**
   - Spisać aktualny plan i region bez wypisywania sekretów.
   - Policzyć wolumen: rozmiar indeksu, plus kopia tymczasowa przy przebudowie, plus artefakty i dziennik, czyli zapas co najmniej 2,5× rozmiaru indeksu.
   - Policzyć compute stagingu na okno testowe i limit AI.
   - Właściciel akceptuje kwotę.
2. **Środowisko `staging`** w projekcie Railway, zgodnie z E-001/F-008/T-002:
   - osobny backend z gałęzi testowej i osobny PostgreSQL w regionie UE;
   - osobne sekrety;
   - `ENVIRONMENT=staging`;
   - tylko syntetyczne konta, bez kopii danych bety.
3. **AI na stagingu.**
   - Osobny klucz OpenAI ustawia właściciel.
   - Małe `AI_MONTHLY_WARN_USD` i `AI_MONTHLY_HARD_USD` (`deployment_errors()` wymaga obu).
   - Prawdziwe AI tylko w ręcznym smoke teście.
4. **Wolumen.**
   - Podpięty do usługi backendu stagingu, np. pod `/data`.
   - Sprawdzić prawa zapisu dla użytkownika `10001`. Rozwiązanie z najmniejszymi uprawnieniami zapisać w runbooku; uruchamianie całej aplikacji jako root to ostateczność wymagająca uzasadnienia.
5. **Kolejność uruchomienia**, bez pułapki readiness:
   1. deploy z pustą `INFLECTION_CHECK_LANGS`; backend ma być ready;
   2. `build` indeksu na wolumenie przez `railway ssh` lub jednorazowe polecenie;
   3. `verify`;
   4. ustawienie `INFLECTION_SOURCE_INDEX=/data/inflection.sqlite` i `INFLECTION_CHECK_LANGS` (początkowo `es,fr,it,pl,de,en,ja`);
   5. restart; `/health/ready` ma dać 200.
6. **Pomiary na Railway:**
   - rozmiar pliku i zajętość wolumenu;
   - czas budowy z pobraniem;
   - pierwszy i kolejne odczyty `lookup_mapped_inflection` dla kilku słów na język;
   - pamięć procesu przed indeksem i po nim.
7. **Smoke test:**
   - utworzenie po jednej syntetycznej karcie na włączony język, np. `tener`, `comer`, `pisać`, `Haus`, `食べる`;
   - w telemetrii `inflection_check` widać formy ze źródła;
   - w `llm_usage` pojawia się cel `inflection_gaps` zamiast pełnego `inflection` tam, gdzie były braki;
   - celowe usunięcie lub zmiana nazwy indeksu daje `/health/ready` 503;
   - przywrócenie daje 200.
8. **Po oknie testowym:** wyłączyć compute stagingu i zapisać, co nadal jest płatne, w tym wolumen i baza.

## Decyzje właściciela dla stagingu (30 XI 2026)

- **Plan i koszt:** Railway Pro. Staging działa tylko w oknach testowych; szacunek to około 1–2 USD miesięcznie plus około 0,75 USD za wolumen 5 GB.
- **Konfiguracja:** agent konfiguruje środowisko przez zalogowane Railway CLI i dotyka wyłącznie środowiska `staging`.
- **AI:** prawdziwy OpenAI z limitem `AI_MONTHLY_WARN_USD=15` i `AI_MONTHLY_HARD_USD=20`. Osobny klucz stagingu wpisuje właściciel.
- **Poczta:**
  - staging działa bez poczty (`MAIL_TRANSPORT=log`), więc nie wysyła maili;
  - `deployment_errors()` dopuszcza transport `log` wyłącznie przy `ENVIRONMENT=staging`;
  - `LogTransport` we wdrożonym środowisku trwale odrzuca wiadomości i nie loguje ich treści.
- **Uprawnienia wolumenu:** Railway montuje wolumen jako root. Wybrany wariant z najmniejszymi uprawnieniami:
  - na czas jednorazowego `chown 10001:10001 /data` ustawić `RAILWAY_RUN_UID=0`;
  - potem usunąć tę zmienną;
  - aplikacja dalej działa jako `10001`, a własność katalogu zostaje na wolumenie.

## Runbook

Moduł: [`inflection_index.py`](../../../../../../backend/app/services/inflection_index.py). Źródła, adresy, SHA-256 i oczekiwane liczby rekordów są przypięte w kodzie (`PINNED_SHA256`, `PINNED_ROWS`).

**Zmienne:**
- `INFLECTION_SOURCE_INDEX=/data/inflection.sqlite`;
- `INFLECTION_CHECK_LANGS`: na start pusta, po weryfikacji `es,fr,it,pl,de,en,ja`.

**Miejsce:** wolumen 5 GB. Indeks ma około 1,9 GB, a podczas przebudowy dochodzi jego tymczasowa kopia `inflection.sqlite.building` oraz pobierane artefakty (katalog tymczasowy obok indeksu, usuwany po budowie).

**Budowa i weryfikacja** (w kontenerze, np. `railway ssh --environment staging --service vocabulario`):

```sh
python -m app.services.inflection_index build --index /data/inflection.sqlite
python -m app.services.inflection_index verify --index /data/inflection.sqlite
```

- `build` pobiera przypięte artefakty, sprawdza SHA-256 i buduje `<index>.building`. Potem wykonuje pełne `verify` (`PRAGMA quick_check`, rewizje, SHA-256, liczby rekordów na źródło) i dopiero wtedy podmienia plik przez `os.replace`.
- Każdy błąd zostawia poprzedni indeks bez zmian, usuwa plik `.building` i kończy się kodem różnym od zera.
- `--langs es,pl` ogranicza budowę do źródeł wymaganych przez wybrane języki. `--artifacts DIR` używa lokalnych kopii artefaktów zamiast pobierania.
- `verify` sprawdza istniejący plik bez zmian i kończy się kodem 0 albo 1.

**Odczyt po podmianie:** `lookup_source` otwiera nowe połączenie tylko do odczytu przy każdym wyszukiwaniu, więc nowy plik jest widoczny od następnego odczytu, bez restartu. Wynik readiness jest cache'owany po ścieżce, `mtime_ns`, rozmiarze i liście języków, więc podmiana unieważnia cache.

**Przebudowa po zmianie rewizji źródła:**
1. Zaktualizować wpis w `SOURCES` oraz `PINNED_SHA256` i `PINNED_ROWS`.
2. Uruchomić testy.
3. Wdrożyć kod.
4. Uruchomić `build`.

Do czasu przebudowy readiness zgłasza `inflection source mismatch` (503). Dlatego na środowisku z włączoną flagą przebudowę wykonuje się zaraz po deployu albo z tymczasowo pustą flagą.

**Awaria:**
- `INFLECTION_CHECK_LANGS=""` i restart wyłączają kontrolę. Karty powstają wtedy jak przed E-006, a readiness nie dotyka indeksu.
- Uszkodzony indeks odbudowuje się poleceniem `build`, bo stary plik pozostaje do chwili udanej podmiany.

**Pierwsze uruchomienie stagingu** (wykonane 30 XI 2026):
1. `railway environment new staging --duplicate production --service-config vocabulario variables.<KEY>.value <wartość> …`.
   - Wszystkie sekrety podaje się jako nadpisania już przy tworzeniu, więc staging nigdy nie startuje z sekretami produkcji:
     - nowe losowe `JWT_SECRET`, `AUTH_RATE_LIMIT_KEY`, `ACCOUNT_ERASURE_KEY` i dane admina;
     - nowe klucze Fernet `AUTH_REFRESH_RETRY_KEY` i `MAIL_OUTBOX_KEY`;
     - `POSTGRES_PASSWORD` w usłudze `Postgres`;
     - placeholdery `OPENAI_API_KEY` i `RESEND_API_KEY`.
   - Pozostałe nadpisania: `ENVIRONMENT=staging`, `MAIL_TRANSPORT=log`, progi AI 15/20 USD, `source.branch` = gałąź testowa, `INFLECTION_SOURCE_INDEX` i `RAILWAY_RUN_UID=0`.
   - Duplikat dostaje własne instancje wolumenów, puste. CLI pokazuje ten sam ID wolumenu Postgresa, bo ID jest projektowy. Domeny własnej nie kopiuje; generuje `vocabulario-staging.up.railway.app`.
2. Wolumen: `railway volume --environment <ENV_ID> --service <SERVICE_ID> add --mount-path /data`. Z nazwami usługi i środowiska CLI 5.71 kończy się błędem `panic`, a z ID działa.
3. `ALLOWED_ORIGINS` i `PUBLIC_APP_ORIGIN` ustawić na `https://vocabulario-staging.up.railway.app`.
4. Uprawnienia wolumenu:
   - `railway ssh` wymaga klucza SSH zarejestrowanego na koncie Railway; po teście klucz należy wyrejestrować (`railway ssh keys remove`) i usunąć z dysku;
   - wykonać `chown 10001:10001 /data`;
   - usunąć `RAILWAY_RUN_UID` i wymusić `railway redeploy`, bo samo usunięcie zmiennej nie uruchamia deployu.
   - Sesja SSH zawsze działa jako root, więc polecenia na indeksie uruchamia się jako aplikacja: `setpriv --reuid=10001 --regid=10001 --clear-groups /app/.venv/bin/python -m app.services.inflection_index …`.
   - Długą budowę uruchamiać w tle przez `nohup`, z logiem na wolumenie.
5. Kolejność z punktu B5.
   - W PowerShell wartość z przecinkami trzeba cytować: `railway variable set 'INFLECTION_CHECK_LANGS=es,fr,it,pl,de,en,ja'`. Bez cudzysłowu zapisuje się `es fr it …`. Walidacja słusznie zgłasza wtedy `inflection_check_langs` i blokuje start.
6. Właściciel wpisuje prawdziwy `OPENAI_API_KEY` stagingu przed smoke testem B7. Zmiana zmiennej uruchamia nowy deploy, a indeks zostaje na wolumenie.
7. Skrypty jednorazowe przez SSH uruchamiać z `HOME=/tmp` przed `setpriv`. Inaczej asyncpg próbuje czytać `/root/.postgresql` i budżet AI kończy się `ai_budget_unavailable`, jeszcze przed wywołaniem OpenAI.
8. Po oknie testowym zatrzymać backend: `railway down --environment staging --service vocabulario --yes`. Każdy push na gałąź stagingu automatycznie uruchamia go ponownie, więc po pushu poza oknem testowym trzeba powtórzyć `railway down`.

## Dowody

**Zakres A (30 XI 2026):**
- **Kod:**
  - [`inflection_index.py`](../../../../../../backend/app/services/inflection_index.py): `build`, `verify`, atomowa podmiana i cache readiness;
  - kontrola w [`readiness.py`](../../../../../../backend/app/core/readiness.py);
  - błędy `inflection_check_langs` i `inflection_source_index` w [`config.py`](../../../../../../backend/app/core/config.py).
- **Testy:**
  - [`test_inflection_index.py`](../../../../../../backend/tests/test_inflection_index.py): przypięcia, budowa i podmiana, nieudana przebudowa zachowuje stary indeks, niezgodna liczba rekordów, macierz `verify`, cache readiness, 503 bez ścieżki;
  - [`test_readiness.py`](../../../../../../backend/tests/test_readiness.py): nowe błędy konfiguracji i poczta `log` tylko na stagingu.
- **`verify` na pełnym lokalnym indeksie:** OK, 10 źródeł, 46,0 s.
- **CI:** pełne `python scripts\ci_check.py` z PostgreSQL i `REQUIRE_PG_TESTS=1`: 1366 passed, wszystkie kontrole OK.

**Zakres B, Railway `staging` (30 XI 2026, region EU West):**
- **Środowisko:**
  - backend z gałęzi `docs/e-006-specyfikacja`, osobny pusty PostgreSQL i osobne sekrety;
  - poczta `log`, limit AI 15/20 USD;
  - wolumen `vocabulario-volume` pod `/data`, 46 GB pojemności;
  - produkcja bez zmian.
- **Budowa na wolumenie:** 114,5 s z pobraniem wszystkich 10 artefaktów. Indeks ma 1 957 982 208 B, czyli 1,82 GiB, a zajętość wolumenu po budowie to 1,9 GB. Szczytowa pamięć procesu budowy wynosi 46,8 MB. Katalog artefaktów i plik `.building` zostały usunięte.
- **`verify`** (pełny): OK, 10 źródeł, 2,1 s.
- **Odczyt `lookup_mapped_inflection`** (pierwszy / kolejny):

  | Słowo | Pierwszy | Kolejny | Form |
  |---|---|---|---|
  | es `tener` | 144 ms | 6,2 ms | 46 |
  | es `comer` | 9,7 ms | 9,4 ms | 46 |
  | pl `pisać` | 220 ms | 3,2 ms | 18 |
  | pl `dom` | 0,8 ms | 0,5 ms | 14 |
  | de `Haus` | 165 ms | 0,6 ms | 7 |
  | de `gehen` | 2,4 ms | 2,3 ms | 15 |
  | fr `avoir` | 120 ms | 3,5 ms | 36 |
  | it `essere` | 152 ms | 8,1 ms | 31 |
  | en `go` | 113 ms | 3,4 ms | 15 |
  | ja `食べる` | 37 ms | 1,8 ms | 7 |

  Proces pomiarowy ma 46,6 MB maxrss.
- **Pamięć uvicorn:** 141 MB RSS przed włączeniem flagi i 142 MB po (VmHWM). Indeks nie jest ładowany do pamięci.
- **Readiness z `INFLECTION_CHECK_LANGS=es,fr,it,pl,de,en,ja`:**
  - poprawny indeks: 200; zmiana nazwy pliku: 503; przywrócenie: 200;
  - kontrola indeksu trwa 0,5 ms przy pierwszym wywołaniu i około 0 ms z cache;
  - całe `/health/ready` na localhost trwa 0,9–1,2 s. Ten czas dają wcześniejsze kontrole bazy i stanu, nie indeks. To blisko budżetu 2 s z E-001/F-008/T-002, do obserwacji poza tym taskiem.
- **Koszt:**
  - budowa jest jednorazowa i trwa około 2 min compute;
  - wolumen z około 2 GB zajętości kosztuje około 0,3 USD miesięcznie przy stawce 0,15 USD/GB;
  - po oknie testowym backend jest zatrzymany przez `railway down`, a staging PostgreSQL pracuje bezczynnie za mniej niż 1–2 USD miesięcznie;
  - łącznie mieści się w zaakceptowanym szacunku i w limicie T-004.

**Smoke test B7 (30 XI 2026, prawdziwy klucz OpenAI stagingu):**
- **Metoda:**
  - jednorazowy skrypt w kontenerze, spoza repozytorium, uruchomiony jako `10001`;
  - pełne `run_lemma_enrichment` dla każdego słowa, osobny `operation_id` na słowo;
  - po zakończeniu odczyt `llm_usage` dla tych operacji;
  - do bazy nie trafiły żadne karty ani wpisy `lexical_entries`.
- **Wynik:** każdy czasownik ma status `complete`. Formy ze źródła mają pochodzenie i licencję źródła. AI dostało jedno wywołanie `inflection_gaps` tylko o brakujące pola, bez pełnego `inflection`, i zwróciło 0 odrzuconych form.

  | Słowo | Źródło | Ze źródła | Od AI | Koszt karty | W tym `inflection_gaps` |
  |---|---|---|---|---|---|
  | es `tener` | `unimorph-spa-seg1` | 45 | 39 | 0,0319 USD | 0,0136 USD |
  | es `comer` | `unimorph-spa` | 45 | 39 | 0,0309 USD | 0,0139 USD |
  | fr `manger` | `morphynet-fra` | 35 | 13 | 0,0209 USD | 0,0059 USD |
  | it `mangiare` | `morphit-ud` | 26 | 15 | 0,0242 USD | 0,0060 USD |
  | pl `pisać` | `polimorf` | 18 | 32 | 0,0344 USD | 0,0185 USD |
  | de `gehen` | `morphynet-deu` | 8 | 33 | 0,0287 USD | 0,0092 USD |
  | en `take` | `morphynet-eng` | 14 | 42 | 0,0322 USD | 0,0105 USD |
  | ja `食べる` | `unimorph-jpn` | 7 | 7 | 0,0197 USD | 0,0032 USD |
  | de `Haus` (noun) | — | — | — | 0,0175 USD | — |

  - `Haus` ma `not_applicable`, bo kontrola obejmuje dziś tylko czasowniki. Rzeczowniki należą do [F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md).
  - Łącznie 44 wiersze `llm_usage` i 0,24 USD.
  - Telemetria `inflection_check` dla każdego czasownika podaje `before=partial`, `after=complete` i `ai_called=True`.
- **Wniosek do F-005:** AI nadal generuje 27–80% pól czasownika. Są to głównie formy złożone i analityczne, których źródła nie mają. `inflection_gaps` to 16–54% kosztu karty. Porównanie z pełnym `inflection` należy do weryfikacji F-005.
- **Sprzątanie:** backend zatrzymany przez `railway down`, klucz SSH wyrejestrowany i usunięty z dysku.

## Kryteria akceptacji

1. **Obraz.** Obraz backendu zawiera polecenie budowy i weryfikacji indeksu. Polecenie odtwarza indeks wyłącznie z przypiętych artefaktów z kontrolą SHA-256. Liczby rekordów na źródło zgadzają się z tabelą [T-002](./T-002-formy-wszystkich-jezykow.md).
2. **Błędy budowy.** Przerwana albo błędna budowa nie podmienia poprawnego indeksu. Testy to pokazują.
3. **Readiness przy włączonej kontroli.** Przy niepustym `INFLECTION_CHECK_LANGS` brak, uszkodzenie albo niezgodność indeksu dają 503 bez ujawniania szczegółów. Poprawny indeks daje 200.
4. **Readiness przy wyłączonej kontroli.** Przy pustej fladze readiness i tworzenie kart działają jak przed zmianą.
5. **CI.** Pełne `ci_check` z PostgreSQL przechodzi.
6. **Staging (po zgodzie):**
   - na wolumenie stagingu zbudowano i zweryfikowano indeks;
   - zapisano rozmiar, czas budowy, czasy odczytu, pamięć i miesięczny koszt wolumenu oraz okien testowych;
   - smoke test z punktu B7 przeszedł;
   - koszt mieści się w limicie T-004 i został zaakceptowany.
7. **Dokumentacja.** Wyniki z Railway uzupełniają dowody F-004 AC4. Runbook jest kompletny.

## Zależności

- **Kod (zakres A):** bez blokad, na podstawie [T-001](./T-001-obsluga-zrodel.md), [T-002](./T-002-formy-wszystkich-jezykow.md) i [F-005/T-001](../../F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md).
- **Staging (zakres B):**
  - zgoda właściciela na koszt i konfigurację;
  - topologia i sekrety z [E-001/F-008/T-002](../../../../E-001-google-play-beta/features/F-008-jakosc-i-operacje/tasks/T-002-srodowiska-i-konfiguracja.md);
  - budżet z [E-001/F-008/T-004](../../../../E-001-google-play-beta/features/F-008-jakosc-i-operacje/tasks/T-004-monitoring-koszty-i-incydenty.md).
- **Atrybucja:** staging z syntetycznymi kontami nie jest wydaniem danych. Włączenie na becie lub produkcji nadal wymaga [F-008](../../F-008-atrybucja-zrodel/README.md).

## Poza zakresem

- **Włączenie flagi na becie lub produkcji.**
- **Porównanie kosztu odmiany przed zmianą i po niej oraz ręczny przegląd próbki słów dla każdego języka.** To weryfikacja F-005, wykonywana na infrastrukturze z tego taska.
- **Kilka replik i współdzielenie indeksu.**
- **Automatyczna, cykliczna aktualizacja źródeł.**

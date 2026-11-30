# E-006/F-001/T-001 · Wyłączenie zbędnych zapytań o odmianę

**Status:** `done` · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-001](../README.md).

## Cel

Dla rzeczownika i przymiotnika oraz dla czasownika chińskiego i wietnamskiego nie wysyłać osobnego zapytania `inflection` i nie ponawiać go tylko z powodu braku odmiany. Nie zmieniać sposobu nauki, pozostałych składników karty ani odmiany innych czasowników.

## Punkt wyjścia przed zmianą

- `inflect_pos_key` kwalifikował `noun` i `adj` oraz `verb` we wszystkich językach; `fetch_lsp_inflection` według tego wyniku wywoływał model. Prompt opisuje czasowniki, a dla `nouns` i `adjectives` podaje `null` ([`prompts.py`](../../../../../../backend/app/lsp/prompts.py)).
- Wstępny POS może się różnić od wyniku meanings/study. Odmiana uruchamiana jest równolegle; po zmianie lemma/POS część zadań może być anulowana i uruchomiona ponownie. Żądania już wysłanego dostawcy nie da się uznać za bezpłatne tylko dlatego, że je anulowano.
- `has_required_inflection` uznawał `inflection_status=not_applicable` bez sprawdzenia aktualnej tożsamości; `finish_side_jobs` korzystał z tej samej oceny. [`content_is_complete`](../../../../../../backend/app/services/card_jobs.py) wymaga poza odmianą treści do nauki, zakończonych powiązań oraz minimum siedmiu podobnych słów.
- Obecne traktowanie fraz i konstrukcji jest odrębne: np. fraza z rodzajnikiem może nie potrzebować koniugacji, a inna zwraca pusty paradygmat i dostaje `not_applicable`. Błąd pobrania nie oznacza „nie dotyczy” ([testy](../../../../../../backend/tests/test_enrichment_pipeline.py)).

## Kontrakt zmiany

1. **Wspólna kwalifikacja:** dla bieżącego języka, lemma i znormalizowanej części mowy `noun`/`adj` oraz `verb` w `zh`/`vi` odmiana w tym etapie nie jest wymagana. Te same reguły muszą obowiązywać przy pierwszym pobraniu, scaleniu, ocenie kompletności i ponowieniu. Alias POS musi działać tak samo jak jego kanoniczna postać.
2. **Bez wywołania:** gdy POS w chwili decyzji jest znany i należy do powyższych grup, nie wywoływać `generate_lsp_inflection`. Pozostałe wywołania przygotowania karty nie są wyłączane.
3. **Zapis:** na końcowej karcie z tych grup zapisać `inflection_status=not_applicable`, bez generowania pustej tabeli czy nadpisywania innych części. To stan **obecnej obsługi**, nie twierdzenie, że rzeczowniki i przymiotniki językowo się nie odmieniają. Późniejsze [E-006/F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md) musi zastąpić tę regułę, a znacznik nie może wtedy automatycznie blokować nowej odmiany.
4. **Zmiana tożsamości:** decyzję i scalany wynik powiązać z końcowym lemma/POS/językiem. Przy zmianie na część mowy wymagającą odmiany poprzednie `not_applicable` nie może zapewnić kompletności; uruchomić wymagany etap. Przy zmianie na wyłączoną grupę nie doklejać odmiany poprzedniego POS i nie ponawiać jej po rozpoznaniu zmiany.
5. **Równoległość:** zachować wczesne znaczenia i równoległą pracę pozostałych etapów, bez nowego pollingu. Jeśli zapytanie dla wcześniej rozpoznanego czasownika zostało wysłane zanim wynik zmienił POS na rzeczownik/przymiotnik, mogło już zostać rozliczone: nie obiecujemy zerowego kosztu dla takiej spekulacyjnej próby. Po ustaleniu wyłączonego POS nie wysyłać następnej. Odwrotna zmiana musi umożliwić potrzebną odmianę.
6. **Inne przypadki:** czasowniki pozostałych 14 kodów zachowują dotychczasowe generowanie, walidację, limity retry i obsługę błędów. Dla fraz/konstrukcji zachować aktualny kontrakt, w tym rozróżnienie pustej odpowiedzi i awarii. Adaptive/import nie przestawiać na inny pipeline.
7. **Gotowość:** `examples_pending` i glosy bez przykładów to nadal `pending`/`preparing`; nauka wymaga `learnable` i przykładów. `ready`, `content_is_complete` i wpis w `lexical_entries` dopiero po spełnieniu wszystkich obowiązujących wymagań dla danego POS. W przypadku omawianych grup brak odmiany nie jest już jedyną przeszkodą.

## Błędy, dane i dostarczenie

- Anulowanie, timeout lub błąd dostawcy **nie** zamieniają wymaganej odmiany w `not_applicable`; zachować obecne logowanie, ograniczone ponowienia i stan oczekującej karty. Brak sieci nie blokuje samej decyzji o niewykonywaniu wyłączonego wywołania, ale inne etapy mogą nadal wymagać sieci.
- Przy restarcie i ponownym wykonaniu decyzja dla tych samych języka/lemma/POS daje ten sam wynik, bez dodatkowego wywołania odmiany. Równoległe zadania nie mogą przywrócić starej odmiany ani starego statusu po zmianie POS.
- Nie zmieniamy API, uprawnień, schematu bazy, modeli ani kontraktu odpowiedzi; używamy istniejącego pola `inflection_status`. Bez migracji danych, nowych sekretów i nowego dostawcy. Pełne wpisy nadal są współdzielone dla tej samej pary języków i tożsamości.
- Nie zmieniamy Androida, tekstów, nawigacji, powiadomień ani dokumentów prawnych. Zwykłe przykłady zdań pozostają częścią karty. Osobne wyświetlanie nowych odmian nie należy do tego taska.
- Zmiana dotyczy backendu; bez zależności od nowej wersji Androida. Reset bazy, deploy i publikacja nie są częścią tego zadania. Przy wycofaniu kodu obowiązują wcześniejsze reguły wymagania odmiany; bez masowej zmiany kart i bez usuwania danych. Skutki przywrócenia starszego kodu dla treści oznaczonej `not_applicable` trzeba sprawdzić w testowym środowisku przed rollbackiem.

## Kryteria i testy

W testach użyć syntetycznych słów i fałszywego LLM z licznikiem rzeczywistych wywołań metody modelu, a nie tylko licznikiem wejść do funkcji pomocniczej. Testować pierwszy przebieg i `finish_side_jobs`.

| Przypadek | Wymagany wynik |
|---|---|
| 16 języków × `noun`/`adj`, POS niezmienny | Zero wywołań `inflection` zarówno w pierwszym przebiegu, jak i przy ponowieniu; stan `not_applicable`; pozostała treść nie ginie. |
| `zh` i `vi` × `verb`, POS niezmienny | Zero wywołań odmiany i brak jej ponowienia; znaczenia i przykłady nadal powstają. |
| Pozostałe 14 kodów × `verb`, wynik poprawny, lemma/POS niezmienne | Jedno wywołanie podczas pierwszego przebiegu; wynik trafia na kartę; kompletna odmiana nie powoduje kolejnego wywołania w `finish_side_jobs`. Nie jest to gwarancja jednego wywołania przy błędach lub zmianie lemma/POS. |
| `noun` → `verb` w języku z odmianą; odwrotnie `verb` → `noun` | Ostateczny status i treść odpowiadają końcowemu POS; po rozpoznaniu rzeczownika nie ma kolejnego wywołania; czasownik nie dziedziczy `not_applicable`. Sprawdzić także zmianę lemma i opóźnione zakończenie zadania. |
| Fraza z rodzajnikiem, inna fraza i konstrukcja; odpowiedź pusta oraz błąd | Zachować obecne rozróżnienie „nie dotyczy” i błędu; nie zmieniać ogólnie logiki fraz. |
| Brak przykładów, `related_pending`, mniej niż 7 podobnych słów | Odpowiednio nie ma nauki lub nie ma pełnej gotowości / zapisu pełnego wpisu, mimo niewymaganej odmiany. Z kompletem pozostałych danych karta może być `ready`. |
| Timeout/błąd odmiany wymaganego czasownika; restart/ponowienie wyłączonej grupy | Błąd nie daje fałszywego `not_applicable`; ponowienia pozostają ograniczone. Po restarcie wyłączona grupa nie wywołuje odmiany. |
| Import i treść współdzielona | Zachowane limity 25 pozycji/job i 25 kart/profil/dobę UTC, brak `import_verify`, kolejka po `learnable` lub zapisie adaptive; pełny wpis dopiero po komplecie. |

Uruchomić w skonfigurowanym środowisku najpierw ukierunkowane testy backendu, w szczególności `backend/tests/test_enrichment_pipeline.py` i `backend/tests/test_enrich_meanings_split.py`, oraz testy gotowości/importu obejmujące zmienione zachowanie. Testy zapisu i współdzielenia wymagające bazy uruchomić na lokalnym testowym PostgreSQL; pominięty test nie jest dowodem. Następnie kontrola repo: `python scripts/ci_check.py` ([CI](../../../../../../scripts/ci_check.py)). Nie łączyć testów z produkcją ani prawdziwym LLM.

## Zależności i odbiór

- **Start:** bez innego taska; osobne zlecenie implementacji.
- **Integracja:** kontrakty [E-002/F-004](../../../../E-002-szybka-nauka/features/F-004-karty/README.md), [E-002/F-005](../../../../E-002-szybka-nauka/features/F-005-import/README.md) i [E-005/F-001](../../../../E-005-wspolna-tresc-kart/features/F-001-wspolna-tresc/README.md).
- **Końcowa akceptacja:** wyniki wszystkich wierszy tabeli, ukierunkowanych testów i CI z wersją kodu oraz środowiskiem. Jeżeli wymagana baza/test nie jest dostępny, `verification_required`, nie `done`.
- **Wynik:** wspólna kwalifikacja, anulowanie/odrzucanie nieaktualnych wyników i ponowne ustalanie tożsamości w [`enrichment.py`](../../../../../../backend/app/lsp/enrichment.py); normalizacja zapisu i kompletności w [`card_jobs.py`](../../../../../../backend/app/services/card_jobs.py). `not_applicable` pozostaje tymczasowym stanem obecnej obsługi.
- **Dowody, 28 XI 2026:** Windows, Python 3.12.10, pytest 9.2.0, izolowany PostgreSQL 18.6; lokalne drzewo na `69cfbd8`, bez deployu. Ukierunkowane testy enrichmentu i wczesnej nauki: 100 przeszło. Pełne `python scripts/ci_check.py`: 1064 testy backendu i 4 testy skryptów przeszły; kontrola 17 lokalizacji oraz synchronizacja 16 języków przeszły. Użyto fikcyjnych danych i kluczy, bez prawdziwych wywołań LLM. PostgreSQL uruchomiono na oddzielnym testowym klastrze i porcie, z `REQUIRE_PG_TESTS=1`; po testach zatrzymano go i usunięto.
- **Zakres weryfikacji:** testy w [`test_enrichment_pipeline.py`](../../../../../../backend/tests/test_enrichment_pipeline.py) obejmują 16 × `noun`/`adj`, `zh`/`vi` × `verb`, pozostałe 14 czasowników, aliasy POS, zmianę tożsamości, opóźniony wynik, udostępnienie nauki przed zakończeniem anulowania, błędy i wymagania gotowości. [`test_shared_content.py`](../../../../../../backend/tests/test_shared_content.py) potwierdza w PostgreSQL współdzielenie gotowej treści rzeczownika; testy fraz, importu i wczesnych etapów przeszły w zestawach i CI.
- **Dodatkowy Ruff:** `enrichment.py` i `test_enrichment_pipeline.py` przechodzą; sprawdzenie wszystkich czterech zmienionych plików wskazuje trzy istniejące problemy poza zmienionymi fragmentami `card_jobs.py` i `test_shared_content.py`.
- **Identyfikacja testowanego kodu:** Git blob `6f3cf7189038b282fb761e4bc8c5837846068572` dla `enrichment.py`, `333b2c6bebd61cad84a0781362cb0b755ac32715` dla `card_jobs.py`, `b97d9b14dd7c96c22185507c52662183146652e6` dla `test_enrichment_pipeline.py` i `a9294aeead6c3967a8e7ae99c288ab5d27d039d3` dla `test_shared_content.py`.

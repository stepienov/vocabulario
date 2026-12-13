# E-006/F-004/T-001 · Obsługa wybranych źródeł odmian

**Status:** `done` — lokalnie, bez wdrożenia · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-004](../README.md).

## Cel

Udostępnić backendowi dane z darmowych źródeł wybranych na podstawie [F-003](../../F-003-darmowe-zrodla/README.md): pobieranie, przechowywanie, aktualizację i wyszukiwanie danych słowa. To fundament dla dopasowania form w T-002.

## Zakres i kontrakt

- Dla źródeł dopuszczających bezpłatne komercyjne użycie i lokalną kopię przygotować odpowiednie klienty/importery, konfigurację bez sekretów w repozytorium, przechowywanie oraz indeksy. Główne i dodatkowe źródła wybierać według wyników F-003; nie zakładać, że każde źródło pokryje każdy język.
- Lokalna kopia ma pozwalać na wyszukanie po języku, lemacie i części mowy bez zewnętrznego zapytania w chwili tworzenia karty. Wynik zawiera dane źródła i jego wersję; homografy różnych części mowy nie mogą się mieszać.
- Zwracać jawnie znalezione dane albo brak wpisu. Awaria, niekompletna aktualizacja, niepoprawne dane lub brak dostępu nie są dowodem braku słowa: wymagają jawnego błędu i odpowiedniego logowania.
- Aktualizować dane źródłowe w powtarzalny sposób. Przerwana lub błędna aktualizacja nie może zastąpić poprawnej kopii niekompletną ani automatycznie zmienić wspólnej treści zapisanych kart.
- Przed kodowaniem zapisać techniczny kontrakt wybranych źródeł i wyszukiwania, sposób aktualizacji i odtwarzania po błędzie, wymagania licencji, rozmiar i koszt infrastruktury. Wybór metody składowania jest pracą wykonawcy; koszt i zobowiązania akceptuje właściciel przed wdrożeniem.
- Jeśli wyniki F-003 nie potwierdzają legalności, dostępu lub możliwości lokalnej kopii, nie używać takiego źródła w produkcie. Zapisać konkretną blokadę; nie podmieniać bez uzgodnienia lokalnej kopii na odpytywanie zewnętrznego API dla każdej karty.

**Poza zakresem:** dopasowanie form do siatek — T-002; kontrola kompletności i AI — F-005; wyświetlanie i migracja obecnych kart testowych.

## Kryteria i testy

### Kontrakt przygotowania implementacji — 28 XI 2026

Pierwszy zakres to wersjonowane pliki UniMorph `eng`, `spa`, `por`, `jpn` oraz German-nouns, wskazane w [raporcie F-003](../../../sources/badanie-zrodel-2026-11-28.md). Nie importujemy Kaikki, UniMorph PL/KR ani generatorów z nierozstrzygniętą proweniencją. Wikidata pozostaje kandydatem, nie obowiązkowym adapterem pierwszego zakresu. Dla `por` dane mają wariant nieokreślony: odczyt dla BR/PT nie jest potwierdzeniem regionalnej poprawności.

Rejestr kodu zawiera identyfikator, URL pliku przypięty do rewizji, język bazowy, format i licencję. Narzędzie administracyjne pobiera plik albo korzysta z istniejącego lokalnego pliku, sprawdza SHA-256 przekazane przez operatora z zaufanego kanału i importuje pełny plik. Nie używać obciętych próbek badania jako produkcyjnego słownika. Nie ma pobierania przy tworzeniu karty, automatycznego cyklicznego odpytywania ani zmiany kart.

Lokalny indeks SQLite (biblioteka standardowa Pythona) przechowuje osobno metadane źródła i wiersze form. Klucz wyszukiwania: źródło, język bazowy, dokładny lemat z normalizacją NFC i POS. Wynik zawiera wersję, checksum, licencję i surowe tagi/atrybuty; nie mapuje ich do siatek. UniMorph rozróżnia POS według tagu, German-nouns zachowuje identyfikator wiersza i rodzaj. Nie scalać homografów.

Aktualizacja jednego źródła jest transakcją: usunięcie starych wierszy, pełny import i metadane zatwierdzane razem; błąd parsowania, checksum lub przerwanie powodują rollback. Pusty plik jest błędem. SQLite serializuje zapis; czytelnik dostaje poprzedni lub nowy zatwierdzony wynik, nigdy częściowy import. Nieobecny/niedostępny/uszkodzony indeks lub niewgrane źródło są jawnym błędem, a brak słowa w poprawnie wgranym źródle daje pustą listę. Ścieżkę indeksu podaje operator; repozytorium i paczka aplikacji nie zawierają kopii słowników.

Pobranie i import są ręczne. Koszty miejsca/czasu mierzymy lokalnie; koszt docelowego wolumenu i wdrożenie wymagają akceptacji właściciela. Znane licencje pozwalają na komercyjne wykorzystanie przy spełnieniu warunków; odbiór F-008 i spełnienie atrybucji/share-alike nadal blokują wydanie danych, ale nie lokalną implementację i testy.

### Obsługa i pomiar lokalny

Importer: [`import_inflection_source.py`](../../../../../../scripts/import_inflection_source.py); odczyt i transakcje: [`inflection_sources.py`](../../../../../../backend/app/services/inflection_sources.py). Z katalogu repozytorium:

```powershell
python scripts\import_inflection_source.py unimorph-jpn --index .local\inflection.sqlite --file <pelny-plik> --sha256 <oczekiwany-sha256>
```

Bez `--file` narzędzie pobiera przypięty URL. Checksum operator ustala z zaufanego artefaktu, nie z nieweryfikowanej częściowej odpowiedzi. Import używa prywatnej kopii pliku, aby zmiana wejścia podczas odczytu nie unieważniła sprawdzenia. Po awarii ponowić cały import tego samego artefaktu; zatwierdzone źródła pozostają dostępne. Nie trzeba restartować aplikacji ani modyfikować istniejących kart. Indeks nie jest automatycznie włączony do pipeline'u — to F-004/T-002 i F-005.

Puste formy w poprawnie zbudowanym TSV są odrzucane z podsumowaniem ostrzeżenia; w badanym hiszpańskim pliku było ich 21. Błędna struktura wiersza/nieznany główny POS powoduje rollback. Tag `PRO` po `V` oznacza dołączany zaimek, nie POS lematu; portugalskie `V.PTCP` zachowuje tożsamość czasownika. Surowe wartości, np. metadane omyłkowo zapisane jako forma, nie są jeszcze dowodem poprawnej odmiany i wymagają filtrowania w T-002.

Pełne przypięte pliki sprawdzono lokalnie 28 XI 2026 (Windows, Python 3.12.10). Liczby wierszy są wielkością indeksu, nie pomiarem pokrycia:

| Źródło | Rozmiar pliku (bajty) | Zaimportowane wiersze | Import (s) | Odczyt próbny (ms) |
|---|---:|---:|---:|---:|
| UniMorph EN | 18 022 905 | 652 477 | 10,250 | 6,04 |
| UniMorph ES | 50 335 761 | 1 196 224 | 7,297 | 7,79 |
| UniMorph PT | 10 982 524 | 303 996 | 1,522 | 5,37 |
| UniMorph JA | 645 197 | 12 687 | 0,082 | 6,03 |
| German-nouns | 20 194 356 | 102 444 | 1,631 | 5,69 |

Łączny świeży indeks: **337 489 920 bajtów** (około 322 MiB). German-nouns zachowuje niepuste kolumny; nie magazynujemy pustych pól CSV. Przy aktualizacji potrzebne jest dodatkowe miejsce na kopię artefaktu i dziennik transakcji. Wyniki są lokalne, nie gwarantują czasu na Railway; docelowy wolumen i koszt należy potwierdzić przed wdrożeniem. Pełne pliki i surowe wyniki są w ignorowanym `.local/e006-source-validation/`. Potwierdzono odczyt `mouse`, `comer` (ES/PT), `食べる` i `Haus`; poszczególne rekordy zachowują tagi i wersję.

1. Dla każdej wybranej kombinacji źródło × język testy na syntetycznych danych zwracają właściwy wpis i jego źródło oraz wersję; nieznane słowo daje jawny brak. Testy homografów potwierdzają filtr części mowy.
2. Testy obejmują pierwsze załadowanie, powtórzenie i aktualizację, przerwaną lub niepoprawną aktualizację oraz niedostępną kopię. Brak słowa jest odróżniony od błędu; poprawna kopia i istniejące karty pozostają nienaruszone.
3. Wyszukiwanie z przygotowanej kopii działa przy zablokowanym dostępie do zewnętrznego serwera. Sekrety i dane użytkowników nie trafiają do logów ani testowych fixture'ów.
4. Zapisano źródła, wersje, warunki użycia, sposób odtworzenia danych oraz wyniki pomiaru rozmiaru, wyszukiwania i aktualizacji na środowisku zbliżonym do produkcji.

Uruchomić ukierunkowane testy backendu i testy integracyjne na lokalnych, syntetycznych danych. Testy wymagające bazy przeprowadzić na lokalnej bazie testowej; pominięcia nie są dowodem. Bez produkcji i płatnych wywołań.

## Zależności i dowody

- **Przygotowanie:** bez wyników F-003 można opracować przypadki testowe; wybór konkretnych źródeł i implementacja ich obsługi wymagają wyników [E-006/F-003/T-001](../../F-003-darmowe-zrodla/tasks/T-001-wyszukanie-i-testy-zrodel.md), potwierdzenia warunków oraz akceptacji kosztu infrastruktury.
- **Integracja:** wynik wykorzystuje [E-006/F-004/T-002](./T-002-formy-wszystkich-jezykow.md); warunki wydania i atrybucję zapewnia [E-006/F-008](../../F-008-atrybucja-zrodel/README.md).
- **Dowody lokalne:** 21 testów w [`test_inflection_sources.py`](../../../../../../backend/tests/test_inflection_sources.py) przeszło, w tym aktualizacja, rollback po błędzie/przerwaniu, czytelnik podczas zapisu, spójny snapshot metadanych i form, checksum, prywatny snapshot, niedostępny indeks, homografy i wariant PT. Regresję mieszania metadanych i form różnych wersji potwierdzono niepowodzeniem testu przed poprawką. Zweryfikowano pełne pliki wszystkich pięciu wybranych źródeł oraz rzeczywiste wywołanie CLI dla japońskiego.
- **Odbiór po F-002:** pełne `python scripts\ci_check.py` przeszło: 1156 testów backendu, 4 testy skryptów, 17 lokalizacji UI i synchronizacja 16 języków. Python 3.12.10 / Windows, nowy izolowany PostgreSQL 18 z `REQUIRE_PG_TESTS=1`, bez pominiętych testów PG; klaster zatrzymano i usunięto. Ruff dla nowego kodu przechodzi. Pierwszy pełny przebieg miał niezwiązany ze zmianami niestabilny test pomiaru czasu w `test_background.py`; test oraz ponowne pełne CI przeszły bez zmiany tego kodu. Wynik dotyczy lokalnej implementacji; akceptacja docelowego kosztu wolumenu i obowiązki F-008 pozostają wymagane przed wdrożeniem.

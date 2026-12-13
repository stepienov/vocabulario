# E-006/F-002/T-002 · Siatki dla wszystkich 16 języków

**Status:** `done` — lokalnie · **Priorytet:** zgodnie z kolejnością epiku · **Feature:** [E-006/F-002](../README.md).

## Cel

Opisać dla każdego obsługiwanego języka formy istotne w nauce w jednym, uzgodnionym modelu. Task obejmuje **wszystkie języki łącznie**, nie dwa osobne taski według regionu.

## Zakres

- Manifesty `ar`, `de`, `en`, `es`, `fr`, `hi`, `it`, `ja`, `ko`, `pl`, `pt-br`, `pt-pt`, `ru`, `tr`, `vi`, `zh`; lista pochodzi z [`SUPPORTED_L2_LANGS`](../../../../../../backend/app/lsp/constants.py).
- Czasownik, rzeczownik, przymiotnik, przysłówek, zaimek, określnik/rodzajnik i opis liczebnika według [tabeli w epiku](../../../README.md#jakie-odmiany-są-istotne-na-karcie). Dla każdej pary język × kategoria jawnie opisać także brak odmiany albo zależność od klasy słowa. Siatka przysłówka obejmuje stopniowanie tam, gdzie język i słowo je mają; nie wymuszamy go dla przysłówków niestopniujących się. Nie dodawać nowego POS ani ekranu.
- Dla każdej siatki określić rzeczywiste pola i etykiety, ich zastosowanie, przykłady i wyjątki. Formy nieistniejące nie są polami obowiązkowymi do wygenerowania. Oddzielić warianty regionalne `pt-br` i `pt-pt`.
- Zmiany w dotychczasowych manifestach czasowników nie mogą po cichu zepsuć obecnej karty ani włączyć nowego sposobu sprawdzania gotowości. Adaptacja wyświetlania jest w [E-006/F-007](../../F-007-odmiany-w-androidzie/README.md), a wymaganie nowych form w [E-006/F-005](../../F-005-kontrola-i-uzupelnianie/README.md). Właściciel jawnie dopuścił wymianę istniejących kart i brak zgodności ze starą, lokalną wersją; zmiana kontraktu `pt-br` jest zatem celowa, wersjonowana i synchronizowana z Androidem.

**Poza zakresem:** pobranie form słów, ocena odpowiedzi LLM, synchronizowanie UI poza przekazaniem wymaganych metadanych, masowe przetwarzanie kart.

## Wymagane przykłady kontroli

| Przypadek | Co musi wynikać z siatki |
|---|---|
| Polski rzeczownik, np. „kot” | 7 przypadków i 2 liczby, z możliwością opisania słowa bez jednej z liczb. |
| Niemiecki przymiotnik | Przypadek, liczba, rodzaj i odmiana mocna/słaba/mieszana oraz stopniowanie. |
| Angielski `mouse` i `good` | Nieregularna liczba mnoga oraz stopniowanie; brak wymyślonych przypadków rzeczownika. |
| Arabski i hindi | Arabska liczba podwójna i przypadki; hindi forma prosta/zależna i właściwa zgoda. |
| Turecki | Przypadki i przynależność rzeczownika; nie wprowadzamy polskiej odmiany przymiotnika przez rodzaj. |
| Japoński i koreański | Klasy `-i`/`-na` oraz odmiana koreańskich przymiotników; poziomy grzeczności bez fikcyjnej odmiany czasownika przez osoby. |
| Chiński i wietnamski | Brak odmiany czasownika przez czas/osoby; partykuły nie są końcówkami odmiany. Nie pomijać innych odmiennych form, jeśli rzeczywiście dotyczą konkretnego słowa. |
| Portugalski BR/PT | Oddzielne manifesty, formy zgodne z wariantem; bezokolicznik osobowy uwzględniony w obu. |
| Przysłówek stopniujący się, np. polski „szybko” lub angielski „quickly” | Stopnie wyższy i najwyższy (także opisowe *more/most*); przysłówek niestopniujący się nie dostaje wymyślonych stopni. |

## Kryteria i weryfikacja

1. Wszystkie 16 manifestów przechodzą walidację T-001. Dla każdej z siedmiu kategorii w każdym języku jest jawny opis zastosowania.
2. Dla wszystkich kodów zapisano pełną listę pól i wyjątków odpowiadającą tabeli epiku, wraz ze źródłami językowymi; nie opieramy się wyłącznie na przykładowych słowach z tabeli powyżej.
3. Przypadki w tabeli przechodzą testy danych; inne słowa o odmiennych właściwościach nie są zmuszane do identycznego paradygmatu. Różnice względem epiku wymagają jawnego uzgodnienia.
4. Obecne testy manifestów i istniejące kontrakty czasowników przechodzą bez płatnych wywołań i bez produkcyjnej bazy.

## Zależności i stan

- **Start analizy języków:** bez zależności; nie wymagamy ukończonego F-001.
- **Implementacja i integracja:** uzgodniony model [E-006/F-002/T-001](./T-001-model-siatek.md). Kontrola całego zestawu: [E-006/F-002/T-003](./T-003-kontrola-i-synchronizacja.md).
- **Praca w tasku:** szczegółowa lista pól i wyjątków oraz ich weryfikacja językowa są wynikiem tego taska. Przed wprowadzeniem ich do manifestów wykonawca zapisuje listy i źródła w dokumentacji; zakres wykraczający poza tabelę epiku wymaga decyzji właściciela produktu.
- **Wykonano lokalnie, 28 XI 2026:** [materiały językowe](../../../sources/siatki-materialy-jezykowe-2026-11-28.md) zawierają źródła i przykłady. Jawne listy pól i ich etykiet w `inflection_grids` manifestów są wykonanym opisem zakresu poniżej; szczegółową listą jest sam manifest, a nie iloczyn jego osi.
- **Weryfikacja:** model i skrypt kontroli sprawdzają 16 × 7 kategorii, odwołania, wszystkie pozycje i osoby starego katalogu (z wyjątkami `ja`/`ko`/`zh`/`vi`), warianty PT i zgodność kluczy Androida. Testy pokrywają istniejące, nieregularne i nieistniejące formy oraz niewiadomą cechę. `PYTHONUTF8=1`, `PYTHONPATH=backend`: `backend\\.venv\\Scripts\\python.exe -m pytest -q backend\\tests\\test_lsp_inflection_grids.py backend\\tests\\test_lsp_all_manifests.py backend\\tests\\test_lsp_pl.py` — **143 passed**; ten sam wynik z katalogu `backend` (`PYTHONPATH=.`). `backend\\.venv\\Scripts\\python.exe scripts\\lsp_sync.py` sprawdził 16 języków, Ruff i `git diff --check` przeszły. Porównanie z `HEAD` potwierdziło niezmienione legacy pola wszystkich 16 manifestów.
- **Pełne CI:** `python scripts/ci_check.py` przeszło na Windows, Python 3.12.10 i izolowanym PostgreSQL 18 z `REQUIRE_PG_TESTS=1`: 1156 testów backendu bez pominięć i 4 testy skryptów; przeszły także kontrole 17 lokalizacji UI i 16 LSP. Szczegóły ponowienia w [T-003](./T-003-kontrola-i-synchronizacja.md).

## Zrealizowany zakres 28 XI 2026

Zakres pozostaje dydaktyczny jak w tabeli epiku, nie obejmuje wszystkich rzadkich form każdego korpusu. Zapis to jawna lista komórek, a nie algorytm odmiany; jednakowo brzmiące formy mogą zajmować różne komórki. Źródła i przykłady dla każdego języka pozostają w [materiałach językowych](../../../sources/siatki-materialy-jezykowe-2026-11-28.md).

- Czasowniki: pozycje istniejącego katalogu i właściwe dla nich osoby, z wyłączeniem fikcyjnych osi osób w `ja`/`ko` i pozornych czasów partykułowych `zh`/`vi`. Rozkaz ma właściwe osoby, w tym arabskie dualne; uzupełniono czasy, imiesłowy, koniunktiw, stronę i konstrukcje opisane w materiałach. Wielowyrazowe są `construction`. Aspekt słowiański i dostępność formy/osoby zależą od cech leksemu. Turecki obejmuje też negację czasów i osobne formy stron, japoński możliwość i rozkaz, koreański poziomy grzeczności.
- Rzeczowniki: jawne komórki przypadek × liczba tam, gdzie język je rozróżnia; ograniczenia liczby i nieodmienność są cechami słowa. Arabski ma trzy liczby i trzy przypadki, turecki sześć przypadków, liczby i wybrane kombinacje posiadacza. Rodzaj rzeczownika to cecha leksemu, nie dodatkowy iloczyn jego komórek.
- Przymiotniki: `pl`/`ru` przypadek × rozróżniane rodzaje i liczba (męskoosobowa i niemęskoosobowa mnoga w polskim); `de` cztery przypadki × rodzaje lp./liczba mnoga × trzy odmiany; arabski przypadek × rodzaj × liczba i stan, hindi direct/oblique × rodzaj/liczba tylko dla odmiennej klasy; romańskie rodzaj × liczba dla odmiennych. Nie dopisywać rodzaju do niezgodowych przymiotników tureckich ani przypadków japońskich i koreańskich.
- Stopnie przymiotników i przysłówków: komórki syntetyczne lub opisowe w zależności od rzeczywistej klasy; brak stopniowalności daje wykluczenie tylko przy znanej cesze. Pozytyw jest formą podstawową także dla słów niestopniowalnych. Japońskie `-i`/`-na` i koreańskie formy predykatywne pozostają osobne od porównania.
- Zaimki, określniki i liczebniki: jawne klasy, funkcje, przypadki, liczba i rodzaj oraz warunki na dostępność każdej komórki; także klityki romańskie, niezależne i dołączane zaimki arabskie, rodzajniki i warianty zależne od kontekstu. Liczebnika porządkowego nie tworzy się automatycznie z głównego. Nieznana klasa daje nieznane zastosowanie, nie nieodmienność.

### Granice i decyzje językowe

- `has_*` i `allows_*` są **nieznane**, dopóki klasyfikacja leksemu ich nie ustali; `slot_applicability` zwraca `None`, nie `False`. `False` wymaga jawnego wykluczenia. Znane `invariant` nie ma pól. Siatki nie zawierają faktycznych form ani reguł ich tworzenia.
- Legacy hindi grupuje formy według zaimka osoby, choć właściwa zgoda aspektowa wymaga także rodzaju/liczby: osobne komórki aspektu i zgody opisują tę informację, nie zakładają zgodności z podmiotem przy konstrukcji ergatywnej. Legacy arabski scala rodzaj trzeciej osoby dualnej: siatka dodaje oba warianty. Rosyjska przeszłość używa rodzajów/liczby zamiast fikcyjnych osób.
- BR i PT mają osobne warunki wariantu, ale wybór rzadkiej/regionalnej osoby, np. `vós`, wymaga jawnej cechy `has_person_*`; sam kod kraju nie dowodzi jej braku. Podobnie arabskie formy łamanej liczby mnogiej i zgodę nieżywotną, nieregularne stopniowanie oraz formy wadliwe należy ustalić dla leksemu. Warianty przymiotników `bel`/`bei` są sygnalizowane kontekstem, nie regułą fonologiczną.
- Domyślna karta `pt-br` pokazuje pięć grup zgodności: `eu`, `tu`, `você/ele/ela/a gente` (3. os. lp.), `nós` oraz `vocês/eles/elas` (3. os. lm.); rozkazujący ma `tu`, `você`, `nós`, `vocês`. `vós` nie jest deklarowane jako nieistniejące: pozostaje warunkową komórką katalogu, ale nie należy do domyślnej siatki współczesnego brazylijskiego portugalskiego. Dodajemy także osobowy bezokolicznik z tym samym grupowaniem. To jawny kontrakt dydaktyczny, nie pełny opis regionalnej mowy; badania potwierdzają wariancję `nós`/`a gente` i zgody w różnych regionach ([Rubio i Gonçalves, 2012](https://www.scielo.br/j/alfa/a/G8mB39yXnhyNDjtXd6yKKgt/)); analizator [MorphoBr](https://github.com/LR-POR/MorphoBr) rozdziela dane brazylijskie i europejskie.
- Klasy zaimków i liczebników opisują możliwe funkcje i pola zgodności, ale ich szczegółowa realizacja (synkretyzm, klityka vs forma akcentowana, zależność od liczebnika, konkretne partykuły i warianty grzecznościowe) wymaga przypisania cech przez późniejsze mapowanie. Nie jest to dowód ręcznej weryfikacji każdego leksemu ani obietnica wyczerpania rzadkich konstrukcji. Nieoznaczone braki nie są traktowane jako nieodmienność.

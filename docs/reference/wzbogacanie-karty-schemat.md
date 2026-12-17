# Wzbogacanie jednej karty

> Utrzymywany kontrakt: co dzieje się z kartą od zapisu do `ready` i co widzi użytkownik. Zmieniaj go w tym samym PR co kod. Pomiary czasu, historia decyzji i rejestr zmian są w [źródle z listopada 2026](../epics/E-002-szybka-nauka/sources/wzbogacanie-karty-pomiary-2026-11.md).

Dokument opisuje przebieg po zapisie wiersza w `learning_cards`. Kod: [card_jobs.py](../../backend/app/services/card_jobs.py) (statusy, zapis, ponowienia) i [lsp/enrichment.py](../../backend/app/lsp/enrichment.py) (wywołania modeli i składanie treści).

## Co leci równolegle

Najpierw zadanie szuka gotowej treści w `lexical_entries`. Gdy ją znajdzie, karta od razu dostaje `ready` i modele nie są wołane. W przeciwnym razie cztery wywołania startują razem, a piąte (`enrich_study_finish`) czeka na znaczenia.

```mermaid
sequenceDiagram
    participant Ekran
    participant Zadanie
    participant Modele
    Note over Ekran,Modele: Wiersz learning_cards istnieje. Status pending.
    par Cztery wywołania razem
        Zadanie->>Modele: enrich_meanings
        Zadanie->>Modele: enrich_related
        Zadanie->>Modele: similar_words
        Zadanie->>Modele: inflection
    end
    Modele-->>Zadanie: znaczenia bez zdań
    Zadanie-->>Ekran: znaczenia, examples_pending, status bez zmian
    Zadanie->>Modele: enrich_study_finish z zablokowanymi znaczeniami
    Modele-->>Zadanie: synonimy, przeciwieństwa, rodzina, skojarzenia
    Zadanie-->>Ekran: te sekcje, status bez zmian
    Modele-->>Zadanie: zdania, zwroty, IPA
    Zadanie->>Zadanie: zapis statusu learnable
    Zadanie-->>Ekran: pełna nauka
    Note over Ekran: Da się ćwiczyć
    Modele-->>Zadanie: słowa podobne i odmiana
    Zadanie->>Zadanie: kopia w lexical_entries, zapis statusu ready
    Zadanie-->>Ekran: słowa podobne i odmiana
    Note over Ekran: Karta pełna
```

Kolejność powrotów jest przykładowa, nie obowiązkowa:

- Powiązane, które wrócą po znaczeniach, są zapisywane od razu. Te, które wrócą przed znaczeniami, czekają na nie i wchodzą w tym samym zapisie.
- Słowa podobne i odmiana wchodzą na kartę razem, dopiero gdy skończą się wszystkie wywołania.
- Gdy znaczenia zmienią hasło albo część mowy, wywołania oparte na starych danych startują od nowa.

Serwer wzbogaca naraz najwyżej 3 karty (`_ENRICH_CONCURRENCY`), a jedno zadanie trwa najwyżej 120 s (`_ENRICH_TIMEOUT_S`).

Powyższy przebieg dotyczy haseł (`entry_kind = lemma`). Zwroty, konstrukcje i zdania z importu (`vocabulario.adaptive.v1`) dostają znaczenia, zdania i zwroty w jednym wywołaniu `adaptive`, a potem słowa podobne. Nie mają powiązanych ani odmiany. Gdy słów podobnych jest dość, przechodzą od razu do `ready`; w przeciwnym razie zostają `learnable` i dostają ponowienia jak hasła.

## Co jest na karcie

| Moment | Status | Co użytkownik widzi | Co karta zawiera | Ćwiczenie | Pełna |
|---|---|---|---|---|---|
| Zapis wiersza | `pending` | Hasło, tłumaczenie wybrane z listy, nazwa listy. Sekcje bez treści mają kółko | Hasło, część mowy, jedno tłumaczenie | Nie | Nie |
| Same znaczenia | `pending` | Lista tłumaczeń. Kółka przy zdaniach i pozostałych sekcjach. Kafelek nie wygląda już jak puste „Tworzę…” | 1–3 znaczenia (`gloss_l1`) bez zdań, `examples_pending: true`, `ui_hints` | Nie | Nie |
| Koniec nauki | `learnable` | Znaczenia ze zdaniami A2, B2 i C2, zwroty, notka przy haśle | Zdania i zwroty przy każdym znaczeniu, IPA, `headword_note`; bez `examples_pending`; `related_pending`, dopóki brakuje powiązanych | Tak | Nie |
| Koniec dopisania | `ready` | Kółek nie ma. Pusta sekcja zostaje pusta | Nauka, powiązane, co najmniej 7 słów podobnych, wymagana odmiana, kopia w `lexical_entries` | Tak | Tak |

Ćwiczenie to fiszka, quiz i wpisywanie. Wymaga zdań przy każdym znaczeniu (`content_is_learnable`).

Pełna karta (`content_is_complete`) wymaga zdań, braku znacznika `related_pending`, wymaganej odmiany i co najmniej 7 słów podobnych (`MIN_SIMILAR_FOR_QUIZ`). Model jest proszony o 12 (`MIN_SIMILAR_WORDS`). Listy synonimów, przeciwieństw i rodziny mogą być puste.

Odmiana, która „nie dotyczy” hasła (zwrot bez czasownika, na przykład `de repente`), jest zapisana jako wynik końcowy (`inflection_status: not_applicable`) i nie blokuje `ready`.

## Ekran, niezależnie od widoku

Karta jest widoczna od razu po zapisie wiersza, a reszta dochodzi w swoich sekcjach. Żadna czynność użytkownika nie zatrzymuje dociągania.

1. Po dodaniu karta jest zapisana. Na liście i w wyniku szukania widać hasło, wybrane tłumaczenie i nazwę listy. Nie czeka się z pokazaniem karty na przykłady, odmianę ani powiązane. Gdy dojdą same tłumaczenia znaczeń, kafelek i podgląd przestają wyglądać jak puste „Tworzę…”, choć status nie jest jeszcze `learnable`.
2. Ćwiczenie włącza się, gdy doszła pełna nauka ze zdaniami (`learnable`). Nie czeka na synonimy, rodzinę, skojarzenia, słowa podobne ani odmianę. Same znaczenia bez zdań **nie** włączają ćwiczenia.
3. Oglądanie karty w nauce, otwarcie jej z listy, zamknięcie karty, przerwanie nauki, wyjście z aplikacji i każde inne przejście między ekranami nie anuluje zadania na serwerze. Serwer dociąga dalej.
4. Otwarta karta pokazuje treść sekcji natychmiast, jeśli ta treść już jest w karcie. Nie ma osobnego odświeżenia.
5. Pusta sekcja pokazuje kółko tylko wtedy, gdy telefon jeszcze odpytuje kartę. Wyjątek: przy `examples_pending` kółko przy zdaniach zostaje, dopóki karta ma status `pending` albo `preparing`. Tak samo kółko na kafelku listy.
6. Gdy karta jest otwarta i w sekcji widać kółko, treść zastępuje kółko w chwili zapisu tej sekcji. Dotyczy listy, podglądu karty i nauki. Użytkownik nie zamyka karty, żeby zobaczyć nową treść.

W nauce SRS, gdy pytanie jest w języku interfejsu (`l1_to_l2`), fiszka, quiz i wpisywanie pokazują wszystkie dostępne `meanings[].gloss_l1` z lokalnej treści karty, w kolejności z pełnej karty. Jeśli ich nie ma, używane jest `gloss_primary`; w przeciwnym kierunku pytaniem pozostaje hasło. Nie zmienia to warunków dopuszczenia karty do ćwiczeń.

Quiz zachowuje stałą siatkę dwóch kolumn (osiem odpowiedzi w czterech wierszach), zawija odpowiedzi na granicach słów i indywidualnie dopasowuje rozmiar tekstu, nie powiększając ani nie przemieszczając błędnych kafelków. Po zamknięciu komunikatu błędu szczegóły trafiają do stopki o zarezerwowanej wysokości; ponowne dotknięcie błędnego kafelka przełącza stopkę, nie wysyła kolejnej odpowiedzi. Stopka zawiera hasło, tłumaczenie oraz standardowy plus albo zielony ptaszek z nazwą listy. Hasło obecne na dowolnej liście nie może zostać ponownie dodane. Na mniejszym ekranie pytanie jest kompaktowe, a przy skrajnym braku miejsca lub powiększeniu systemowym dostępne jest przewijanie. Tło pytania jest miętowe w obu motywach; błędne kafelki mają osobny przygaszony czerwony odcień.

Plus i wskaźnik obecności na liście w wyszukiwaniu oraz listach słów powiązanych mają wspólny rozmiar 40 dp i ikonę 22 dp, wyrównaną do środka. Wskaźnik używa zieleni dopasowanej do motywu.

### Odpytywanie

Telefon odświeża kartę przez `GET /api/v1/cards/{id}` co 2,5 s, dopóki ma ona status `pending`, `preparing` albo `learnable`. Odpytywanie kończy się wcześniej, gdy:

- karta `preparing` albo `learnable` wróci z `enrichment_active=false`, czyli serwer nad nią teraz nie pracuje;
- miną 3 minuty przy `learnable` albo 5 minut przy pozostałych statusach.

Zmiana statusu uruchamia limit czasu od nowa. Karta z trwającą operacją (`card_activity_status`) jest odpytywana do jej końca, bez limitu.

Kod: [EnrichmentPoller.kt](../../android/app/src/main/java/com/vocabulario/app/data/EnrichmentPoller.kt) (pętla w procesie aplikacji, nie ekranu) i [EnrichmentStatus.kt](../../android/app/src/main/java/com/vocabulario/app/data/EnrichmentStatus.kt) (limity i kółka sekcji). Otwarta karta czyta treść z Room przez `observeCard`.

## Skąd który fragment

Modele podaje konfiguracja; wartości domyślne są w [config.py](../../backend/app/core/config.py).

| Fragment | Wywołanie | Model | Kiedy wchodzi na kartę |
|---|---|---|---|
| Same tłumaczenia znaczeń (`gloss_l1`) | `enrich_meanings` | `LLM_LOOKUP_MODEL`, bez myślenia | jako pierwsze; status zostaje `pending` |
| `ui_hints` (pismo, kierunek, rodzaj odmiany, pokazanie koniugacji) | kod, manifest języka | brak | razem ze znaczeniami |
| Zdania, zwroty, IPA, `headword_note` | `enrich_study_finish` | `LLM_LOOKUP_MODEL`, bez myślenia | `learnable`; tłumaczeń znaczeń już nie zmienia |
| Synonimy, przeciwieństwa, rodzina, skojarzenia | `enrich_related` | `LLM_LOOKUP_MODEL`, bez myślenia | gdy wywołanie wróci, ale nie przed znaczeniami; nie zmienia statusu |
| Brakujące rodzajniki w powiązanych | `article_repair` | `LLM_LIGHT_MODEL` | razem z powiązanymi, tylko gdy rzeczownikowi brakuje pola `article` |
| Słowa podobne | `similar_words`, przy brakach także `filler` | `LLM_LIGHT_MODEL` | na końcu zadania |
| Odmiana | `inflection` | `LLM_ENRICHMENT_MODEL` | na końcu zadania |
| Rodzina spięta z kartami profilu | odczyt kart profilu i `word_families` | brak | po powiązanych |
| Kopia dla następnego użytkownika tej samej pary | zapis do `lexical_entries` | brak | `ready` |

## Gdy coś nie dojdzie

| Co się stało | Status karty | Co widzi użytkownik | Co dalej |
|---|---|---|---|
| Nauka padła pierwszy raz | `preparing` z `enrichment_retry_at` | Hasło i tłumaczenia, które już doszły | Jedno automatyczne ponowienie po 15 minutach |
| Nauka padła także po ponowieniu | `prep_problem` | Znacznik problemu na kafelku i przycisk ponowienia | Użytkownik może ponowić ręcznie (`POST /api/v1/cards/{id}/retry-enrichment`) |
| Padła trzecia ręczna próba | `failed` | Znacznik błędu na kafelku | Koniec prób |
| Brakuje powiązanych, słów podobnych albo odmiany | `learnable` | Ćwiczenie działa. Kółka tylko w czasie odpytywania | Ponowienie co 15 minut. Dociągane są tylko braki, a słowa podobne także wtedy, gdy jest ich mniej niż 12. Karta nie trafia do `lexical_entries` |
| Limit ponowień wyczerpany | `learnable` na stałe | Ćwiczenie działa, sekcje zostają puste | Koniec prób, gdy `enrichment_side_retries` dojdzie do `_MAX_SIDE_RETRIES` (3). Hasło dostaje `learnable` jeszcze w trakcie pierwszego przebiegu, więc ten przebieg liczy się do limitu i ponowienia są dwa. Karta z importu (`adaptive`) dostaje `learnable` dopiero na końcu pierwszego przebiegu, więc ma trzy ponowienia |
| Odmiana „nie dotyczy” | `ready` | Sekcja odmiany pusta, bez kółka | Nic, wynik końcowy |
| Dostawca odmówił odpowiedzi | `failed`, a przy gotowej nauce `learnable` | Jak wyżej | Bez ponowień |
| Wyczerpany limit AI | bez zmiany, `enrichment_error = waiting_budget` | Jak przed próbą | Karta czeka i nie traci prób. Wznawia ją maintenance, gdy limit ma znowu miejsce |

Po restarcie serwera i potem co 30 s zadania wznawia `resume_pending_enrichment`; karta nie zależy od tego, czy telefon ją odpytuje.

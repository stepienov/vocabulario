# Wzbogacanie karty: pomiary i decyzje z listopada 2026

> Datowane źródło epica [E-002](../README.md), wydzielone z dokumentu referencyjnego. Czasy, liczby i słowo „dziś” dotyczą daty pomiaru, nie bieżącego wydania, i nie są SLA. Obowiązujący kontrakt: [Wzbogacanie jednej karty](../../../reference/wzbogacanie-karty-schemat.md). Tekst sprzed podziału: [wersja w historii](https://github.com/stepienov/vocabulario/blob/f6444daadeca4797e6675ef43dc50e462622fa84/docs/reference/wzbogacanie-karty-schemat.md).

## Pomiary z 8 listopada 2026

Nauka i powiązane: pomiar 8 listopada 2026, `gpt-5.6-terra`, bez myślenia, para polski–hiszpański. Nauka przy dwóch znaczeniach 5,1–5,3 s, w weryfikacji na pięciu hasłach 2,9–5,7 s. Powiązane 4,4–5,3 s, w weryfikacji w formacie REL2 3,2–5,7 s. Słowa podobne i odmiana: produkcja z 90 dni, bez zmiany polecenia. Słowa podobne typowo 7,6 s (90. percentyl 12,3 s). Odmiana typowo 4,4 s (90. percentyl 19,8 s). Czas spięcia rodziny z kartami profilu i kopii do `lexical_entries` nie był mierzony osobno.

Wykresy pokazują same wywołania modeli. Zakładają, że API stoi przy bazie, a zapisy metryk idą w tle (`docs/epics/E-002-szybka-nauka/features/F-001-fundamenty/tasks/T-002-region-api-i-bazy.md`, `docs/epics/E-002-szybka-nauka/features/F-001-fundamenty/tasks/T-003-zapisy-w-tle.md`). Dziś typowa karta od wiersza do `ready` to 43 s przy oknie modeli 24,7 s. Reszta to podróże do bazy po około 141 ms (`docs/epics/E-002-szybka-nauka/sources/optymalizacja-requestow.md`, rozdział 0).

## Oś czasu

Cztery wywołania startują razem, w chwili gdy wiersz karty już jest.

```mermaid
gantt
    title Przebieg jednej karty, czasy typowe
    dateFormat x
    axisFormat %s
    section Ekran
    Hasło, wybrane tłumaczenie, nazwa listy     :screen_shell, 0, 5000
    Znaczenia, zdania, zwroty, ćwiczenie        :screen_learn, 5000, 3000
    Synonimy, rodzina, skojarzenia              :screen_rel, 5000, 3000
    Słowa podobne i odmiana                     :screen_ready, 8000, 1000
    section Modele
    Nauka, terra, około 5 s                     :study, 0, 5300
    Powiązane, terra, 4,4–5,3 s                 :related, 0, 5000
    Słowa podobne, luna, typowo 7,6 s           :similar, 0, 7600
    Odmiana, terra, typowo 4,4 s                :infl, 0, 4400
    section Status karty
    learnable, do ćwiczenia                     :milestone, learn, 5300, 0
    ready, karta pełna                          :milestone, ready, 8000, 0
```

Pasek `ready` stoi przy 8 s, bo przy typowych czasach ostatnie z czterech wywołań to słowa podobne, 7,6 s. Gdy odmiana jest w 90. percentylu, 19,8 s, `ready` jest po niej.

## Typowe czasy stanów karty

Po podziale nauki na dwa wywołania (12 listopada 2026), liczone od zapisu wiersza.

| Moment | Status | Czas od wiersza |
|---|---|---|
| Zapis wiersza | `pending` | 0 |
| Same znaczenia | `pending` / `preparing` | około 1–3 s |
| Koniec nauki | `learnable` | około 8–12 s |
| Koniec dopisania | `ready` | typowo do około 20 s |

## 6a. Wcześniejsze znaczenia (task 12) — decyzja

Domknięte 12 listopada 2026 po pomiarze gołego API (`lleno`, `el atasco`, `la droga`).

**Cel:** wcześniej widać tłumaczenia znaczeń na karcie i kafelku; zdania, zwroty, powiązane, podobne i odmiana dochodzą ze spinnerami. **`ready` bez zmian** (`content_is_complete` + `lexical_entries`).

**Decyzje:**

1. Ćwiczenie dopiero przy `learnable` (są zdania) — `content_is_learnable` bez zmian.
2. Po samych glosach status zostaje `pending`/`preparing`; w `content` jest `examples_pending: true`. **Nie** nowy status, **nie** `ready`. Telefon: kafelek i podgląd nie wyglądają jak puste „Tworzę…”.
3. Drugi call nauki = jeden `enrich_study_finish` (zdania + zwroty + IPA + `headword_note`) z **zablokowanymi** glosami z `enrich_meanings`.
4. Related / similar / inflection startują od razu obok meanings (5 torów; finish czeka na meanings).
5. Adaptive poza zakresem.
6. Pomiar 12 listopada (terra/luna, `reasoning_effort=none`): meanings 1,5–5,6 s; finish 5,9–8,2 s; related 4,8–7,0 s; similar 12–21 s; inflection 4,1–5,4 s; walidacja OK, glosy nie przepisane w finish.

Instrukcja: `docs/epics/E-002-szybka-nauka/features/F-004-karty/tasks/T-004-wczesniejsze-znaczenia.md`. Prompty: punkt 6a w `docs/epics/E-002-szybka-nauka/sources/optymalizacja-requestow.md`.

## Rejestr zmian

### 12 listopada 2026: wcześniejsze znaczenia (decyzja + task 12)

- Propozycja z 11 listopada zamieniona na decyzję 6a; dodany wiersz tabeli „Same znaczenia”, tabela „Skąd który fragment” rozcięta na `enrich_meanings` + `enrich_study_finish`. Powód: pomiar 5 calli na trzech pełnych kartach — earlier paint bez zmiany `ready`.

### 11 listopada 2026: propozycja wcześniejszego paintu znaczeń

- Wersja robocza (zastąpiona 12 listopada).

### 8 listopada 2026: weryfikacja

- Czasy nauki i powiązanych uzupełnione o weryfikację (2,9–5,7 s i 3,2–5,7 s) i o zastrzeżenie, że wykres pomija podróże do bazy. Powód: pomiar gołego API i produkcja (43 s od wiersza do `ready` przy 24,7 s modeli).
- `dateFormat X` zamienione na `dateFormat x`. Powód: w Mermaid `X` to sekundy uniksowe, a wartości osi są w milisekundach. Przy `X` pasek nauki miałby 5300 s.
- Było: pełna karta wymaga 12 słów podobnych. Jest: co najmniej 7 (`MIN_SIMILAR_FOR_QUIZ`), 12 to cel prośby do modelu. Powód: kod `content_is_complete` i `finish_side_jobs`.
- Dodany znacznik `related_pending` w bramce `ready` i w tabeli. Powód: po podziale rdzenia `content_is_complete` nie sprawdza powiązanych i zapisałoby niepełną kartę do `lexical_entries`.
- Dodane `headword_note` w nauce. Powód: telefon pokazuje to pole pod hasłem, a polecenie nauki z pomiaru go nie miało.
- Dodane wiersze `article_repair` i `ui_hints`. Powód: kod `run_lemma_enrichment` i `assemble_core_card`. Dokument ich nie przypisywał do żadnej części.
- Dodana sekcja „Gdy coś nie dojdzie” i zdanie o odmianie „nie dotyczy”. Powód: siedem kart-zwrotów na produkcji zostaje `learnable` na zawsze i jest odpytywanych bez końca.
- Limit odpytywania opiera się na fladze `enrichment_active` z `GET /cards/{id}` i na 3 minutach, nie na `updated_at`. Powód: `CardResponse` nie ma pola `updated_at`. Limit ponowień to 3. Powód: decyzja w tasku 03.

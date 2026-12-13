# E-006/F-005/T-004 · Pełna odmiana dla każdego znaczenia karty (backend)

**Status:** `in_progress` — poprawiono wykryte błędy wiązania i walidacji wariantów; ponowne próby wymagają szerszej kontroli językowej. Źródła produkcyjne nadal wyłączone. · **Feature:** [E-006/F-005](../README.md) · **Wymaga:** [E-006/F-005/T-003](./T-003-ai-rozstrzyga-spory.md) · **Widok w Androidzie:** [E-006/F-007/T-002](../../F-007-odmiany-w-androidzie/tasks/T-002-odmiana-wedlug-znaczen.md).

Nie włączać źródeł i nie usuwać osłon `lie`/`hang` w wydaniu, które ma tylko T-003. Bez tego powiązania karta „kłamać” dostałaby *lay/lain*.

## Decyzja właściciela (6 XII 2026)

Karta ma **pełną odmianę dla każdego znaczenia**. Gdy wszystkie znaczenia odmieniają się tak samo, jest jedna wspólna tabela. Gdy któreś znaczenie wymaga innych form, ma własną, pełną tabelę. Decyzja zastępuje wcześniejszą z tego samego dnia: „jedna tabela według pierwszego znaczenia”.

Obowiązuje zasada z [T-003](./T-003-ai-rozstrzyga-spory.md): najpierw darmowe źródła i reguły, AI tylko tam, gdzie nie ustaliły poprawnej formy **dla danego znaczenia**. Nie ma list słów wieloznacznych.

## Korekta kontraktu (etap 0, 6 XII 2026)

Wcześniejszy szkic mówił, że do podziału znaczeń wystarczy kilka form podstawowych i że kompletna siatka kosztuje jedno małe wywołanie raz na słowo. To było za mocne.

Forma jest ustalona dla znaczenia tylko wtedy, gdy zachodzi jedno z trzech:

1. AI, mając to znaczenie i formę (oraz kandydatów ze źródła), uznało ją za należącą do tego znaczenia.
2. Kwalifikowana reguła złożyła ją wyłącznie z wejść już ustalonych dla tego znaczenia. Odmowa reguły to luka, nie dziedziczenie.
3. AI wygenerowało ją dla tego znaczenia (pełne AI albo rozstrzygnięcie sporu).

Kompletna tabela w źródle znaczy tylko, że źródło ma tabelę lematu. Nie znaczy, że tabela należy do znaczeń karty. Formy podstawowe mogą wcześnie pokazać oczywistą różnicę. Nie oznaczają reszty tabeli jako powiązanej.

„Jedno wywołanie” i „raz na słowo i parę języków” są celem pomiaru, nie gwarancją i nie kryterium akceptacji. Nieudana albo niepełna odpowiedź wraca w ograniczonym ponowieniu, jak dziś. Zapisana pełna wspólna treść nie jest po cichu nadpisywana zmianą źródła ([F-006](../../F-006-odmiany-wszystkich-czesci-mowy/tasks/T-001-odmiany-na-kartach.md)).

## Przykłady i liczba wariantów

| Słowo | Znaczenia i formy |
|---|---|
| en `lie` | „leżeć” *lay, lain* · „kłamać” *lied, lied* |
| en `hang` | „wisieć, wieszać” *hung* · „powiesić człowieka” *hanged* |
| de `hängen` | „wisieć” *hing, gehangen* · „wieszać” *hängte, gehängt* |
| fr `passer` | „przejść” *je suis passé* · „zdać, spędzić” *j'ai passé* (wszystkie czasy złożone) |
| pl `słać` | „wysyłać” *ślę* · „słać łóżko” *ścielę* |
| ru `колено` | „kolano” *колени* · „zakręt, pokolenie” *колена* · „kolanko łodygi” *коленья* |
| de `Band` | „tom” *der Band, Bände* · „wstążka, taśma” *das Band, Bänder* · „więzy” *das Band, Bande* · „zespół muzyczny” *die Band, Bands* |

Wariantów może być więcej niż dwa: `колено` ma trzy liczby mnogie, a `Band` cztery, z różnym rodzajem. Karta ma jednak najwyżej `MAX_MEANINGS = 3` znaczenia ([`services/enrichment.py`](../../../../../../backend/app/services/enrichment.py)), więc na karcie są **najwyżej trzy** tabele. Kontrakt nie zakłada limitu dwóch.

Odmiana zależna od znaczenia dotyczy też rzeczowników (liczba mnoga, rodzaj) i rzadziej przymiotników (en `far`: *farther/further*). Mechanizm jest wspólny dla części mowy. Rzeczowniki i przymiotniki obejmuje on dopiero wtedy, gdy [F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md) włączy ich odmianę.

## Punkt wyjścia w kodzie

- Glosy są ustalane w zapytaniu o znaczenia i blokowane (`_locked_glosses`, `_force_locked_glosses` w [`lsp/enrichment.py`](../../../../../../backend/app/lsp/enrichment.py)). Kolejność znaczeń jest więc stała i można wiązać odmianę z indeksem znaczenia.
- Odmiana startuje po znaczeniach (`_fetch_inflection_after_meanings`) i dostaje wszystkie glosy (`_card_meaning_context`). Działa równolegle z `study finish`, więc nie opóźnia `learnable`.
- Karta ma jedno pole `inflection`. Android czyta z niego odmianę czasownika ([`CardInflection.kt`](../../../../../../android/app/src/main/java/com/vocabulario/app/data/CardInflection.kt)).
- Zakwalifikowane źródła (MorphyNet, PoliMorf, GLAWI, Morph-it, German-nouns) opisują **lemat**, a nie znaczenie. MorphyNet EN zna dla `lie` tylko *lay/lain*. Źródło nie powie więc, która tabela pasuje do którego znaczenia.

## Kontrakt danych

Schemat karty zostaje `vocabulario.card.v1` ([`CARD_SCHEMA_VERSION`](../../../../../../backend/app/lsp/constants.py)). Android nie czyta tego pola i nie zna `inflection_variants`, więc podbicie wersji nic nie daje, a mogłoby odrzucić kartę u klienta sprawdzającego równość. Pole jest dodatkowe. Starszy Android czyta tylko `inflection` i pokazuje odmianę grupy ze znaczeniem 0.

`check` i `provenance` są rodzeństwem wewnątrz obiektu odmiany, tak jak dziś w [`lsp/enrichment.py`](../../../../../../backend/app/lsp/enrichment.py). Pochodzenia nie wkładać do `check`.

```json
"schema_version": "vocabulario.card.v1",
"inflection": {
  "verbs": {},
  "check": {
    "status": "complete",
    "source_mode": "sources",
    "category": "verb",
    "grid_version": 1,
    "missing": [],
    "absent": [],
    "excluded": [],
    "features": {},
    "unresolved": [],
    "quality_guard": "<wersja po T-003 i T-004>",
    "sense_binding": {
      "version": "sense_binding_v1",
      "groups": [[0], [1]],
      "glosses": ["leżeć", "kłamać"],
      "independent_forms_sha256": "<kanoniczny skrót niezależnych form źródła>",
      "source_revisions": {"morphynet-eng": "<rewizja użyta przy wiązaniu>"},
      "grid_version": 1,
      "ruleset_version": "<wersja reguł F-004/T-005>",
      "prompt_version": "<wersja promptu wiązania>",
      "decision": "split"
    }
  },
  "provenance": {
    "<klucz pola z manifestu F-002>": {"source": "ai", "arbitrated": "sense_mismatch", "candidates": ["lay"]}
  },
  "sources": {}
},
"inflection_variants": [
  {
    "meanings": [1],
    "inflection": {
      "verbs": {},
      "check": {
        "status": "complete", "category": "verb", "grid_version": 1,
        "source_mode": "sources", "missing": [], "unresolved": [],
        "absent": [], "excluded": [], "features": {}
      },
      "provenance": {}
    }
  }
]
```

- `inflection` zawsze opisuje grupę zawierającą znaczenie 0 i ma obecny kształt, łącznie z cechami tej grupy (rodzaj, posiłkowy, aspekt).
- `sense_binding.groups[0]` to indeksy tej grupy. Musi zawierać 0. Pozostałe grupy, jeśli są, mają własne pełne tabele w `inflection_variants`.
- `inflection_variants` występuje tylko wtedy, gdy jakaś grupa nie mieści się w `groups[0]`. Każdy element ma posortowane indeksy 0-based i pełną tabelę w kształcie `inflection`, z własnym `check`, `provenance` i cechami. Nie jest różnicą względem tabeli głównej. Nie kopiuje `sense_binding`. Nie przypisuje sobie `sources` form, które dla tej grupy odrzucono.
- Indeks znaczenia występuje dokładnie raz. Suma grup równa się `{0, …, n-1}`, gdzie `n` to liczba zablokowanych glos. Kolejność wariantów jest kolejnością pierwszego indeksu grupy.
- Brak `inflection_variants` przy zgodnym `sense_binding` oznacza jedną grupę: wszystkie znaczenia. `groups` ma wtedy jeden element, np. `[[0, 1, 2]]`.
- Limit dwóch wariantów nie istnieje. Dziś karta ma najwyżej `MAX_MEANINGS = 3` znaczenia, więc najwyżej trzy tabele. To limit produktu, nie limit schematu. Schemat nie koduje trójki.
- `decision`: `accepted` (AI nie zgłosiło różnic; pochodzenie źródła i reguł zostaje), `split` (część znaczeń ma inną tabelę) albo `generated` (pełne AI albo brak tabeli źródła do zachowania).
- Treść, łącznie z wariantami, jest wspólna dla słowa i pary języków ([E-005](../../../../E-005-wspolna-tresc-kart/README.md)).

`quality_guard` dostaje nową wersję. Jeśli T-003 i T-004 wchodzą przed włączeniem źródeł, wystarczy jedna wspólna wersja. Jeśli T-003 wejdzie wcześniej, T-004 podbija wersję jeszcze raz. Zapis bez zgodnego `sense_binding` nie jest `ready`.

## Co wchodzi do sprawdzenia wiążącego

**Niezależna forma źródła** to forma zmapowana z zakwalifikowanego źródła, a nie złożona regułą F-004/T-005. Do sprawdzenia wchodzi cała tabela: formy źródłowe, wynik reguł, uzupełnienia AI oraz jawne braki (`absent`). Same formy źródłowe nie wystarczają: wynik reguły lub AI dla pierwszego znaczenia może nie pasować do innego. Zmiana wejścia reguły usuwa jej zależny wynik, o ile nie został osobno rozstrzygnięty.

Formy podstawowe mogą być w manifeście F-002 jako dane języka i części mowy, bez list słów. Służą tylko do wczesnego wykrycia oczywistej różnicy, np. *lay* przy glosie „kłamać”, zanim pójdzie pełne rozstrzygnięcie. Nie zastępują listy niezależnych form i nie są dowodem, że reszta tabeli należy do znaczenia. Proponowany start, do uściślenia na kluczach manifestu i do sprawdzenia przez `lsp_sync`, nie jest zamkniętą listą tego, co AI ma zobaczyć:

| Język | Czasownik — wczesny filtr | Rzeczownik — wczesny filtr |
|---|---|---|
| en | past simple, past participle | liczba mnoga |
| de | Präteritum (ich), Partizip II, posiłkowy Perfekt | rodzaj, dopełniacz lp., mianownik lm. |
| fr | présent (je), passé simple (il), participe passé, posiłkowy | rodzaj, liczba mnoga |
| es, it, pt-br, pt-pt | presente (1 os. lp.), pretérito / passato remoto (3 os. lp.), participio | rodzaj, liczba mnoga |
| pl | teraźniejszy albo przyszły prosty (1 i 3 os. lp.), przeszły (3 os. lp. m.), rozkazujący (2 os. lp.), aspekt | rodzaj, dopełniacz lp., mianownik lm. |
| ru | jak pl | rodzaj, dopełniacz lp., mianownik lm. |
| pozostałe języki z odmianą | według tego samego kryterium, ustalane w manifeście | |

Przymiotniki: stopień wyższy i najwyższy tam, gdzie siatka je ma. To też tylko filtr.

## Przebieg

### 1. Powiązanie form ze znaczeniami

AI ocenia tylko, czy forma należy do odmiany lematu w danym znaczeniu. Nie ocenia stylu, rzadkości ani zaleceń poradni (zasada z T-003).

- **Pełne AI (źródło wyłączone albo pusto):** prompt odmiany prosi o tabelę grupy ze znaczeniem 0 i, tylko gdy inne znaczenia odmieniają się inaczej, o `variants: [{"meanings": [...], ...pełna tabela...}]`. Dla nieczasowników z wieloma znaczeniami następuje sprawdzenie pełnej tabeli; dla jednego znaczenia rzeczownika rodzaj musi być obecny w odpowiedzi odmiany.
- **Źródło z brakami lub sporami:** AI uzupełnia luki dla znaczenia 0. Następnie osobne sprawdzenie dostaje całą wynikową tabelę, glosy oraz kandydatów ze spornych pól. Jest to dodatkowe wywołanie, ponieważ formy wygenerowane w kroku luk również muszą zostać sprawdzone dla innych znaczeń.
- **Źródło i reguły wypełniły siatkę strukturalnie, bez sporów:** jedno wywołanie `inflection_sense_check` sprawdza całą tabelę. Dla rzeczowników z kategorią rodzaju odpowiedź dodatkowo zawiera rodzaj dla każdego znaczenia; brak wymaganej decyzji nie daje `ready`. Statyczna część promptu jest wspólna dla pary języków i może trafić do cache promptów.
- **Wieloznaczny rzeczownik z rodzajem:** niezależnie od tabeli AI ustala formę słownikową, liczbę mnogą i rodzaj każdego znaczenia. Drugie sprawdzenie nie widzi tych odpowiedzi. Niezgodność rodzajów lub niepełny profil blokuje `ready`. Zgodność dwóch odpowiedzi tego samego modelu nie dowodzi jednak ich poprawności.

Znaczenia tworzą jedną grupę tylko, gdy mają identyczne poprawki form i cechy. Same identyczne klucze odrzuconych pól nie wystarczą: poprawne wartości mogą się różnić.

### 2. Tabela dla każdej grupy

- **Grupa, dla której AI przyjęło całą tabelę:** formy źródła i poprawne wyniki reguł zostają bez zmian.
- **Grupa, która nie może odziedziczyć tabeli:**
  - AI podaje, które pola tabeli nie należą do znaczenia, i właściwą formę albo `null`.
  - Niezmienione, sprawdzone pola pozostają w tabeli; poprawki zapisują pochodzenie `sense_mismatch`. Zależne wyniki reguł są usuwane, jeśli ich wejście się zmieniło.
  - Pozostałe luki czasownika uzupełnia AI dla danej grupy, zachowując znane formy. Brak lub błąd odpowiedzi nie daje `ready`.
- Gdy znaczenie 0 nie pasuje do źródła (karta `lie` z jedynym znaczeniem „kłamać”), `inflection` dostaje tabelę z AI. Forma ze źródła nie trafia na kartę, jeśli żadne znaczenie karty do niej nie pasuje.

Tabelę wariantu generujemy w całości, a nie jako różnicę względem `inflection`. Przy różnicy pominięty klucz zostałby formą innego znaczenia. Jakość jest ważniejsza niż koszt.

### 3. Zapis, ponowne użycie i gotowość

Ponowne użycie `sense_binding` dotyczy przebiegu i ponowień karty, która nie jest jeszcze zapisana jako pełna wspólna treść. Wszystkie poniższe muszą się zgadzać; samo słowo nie wystarcza:

- lemat kanoniczny, część mowy, język nauki;
- zablokowana lista glos, w tej kolejności;
- `independent_forms_sha256` niezależnych form źródła, które weszły do sprawdzenia;
- identyfikatory i rewizje użytych źródeł;
- `grid_version`, `ruleset_version`, `prompt_version`, `sense_binding.version` i `quality_guard`.

Inna glosa, inna forma źródła, nowa rewizja indeksu albo nowa wersja reguł lub promptu liczy wiązanie od nowa. `_restart_inflection` po zmianie lematu lub części mowy też.

Zapisana pełna wspólna treść (`ready`, `lexical_entries`) jest używana po istniejącej tożsamości słowa i pary języków. Zmiana źródła jej nie nadpisuje. Ponowne wzbogacenie tej tożsamości jest osobną, jawną decyzją, nie skutkiem ubocznym T-004.

`has_required_inflection` wymaga, w ścieżce źródłowej i w pełnym AI:

- kompletnego `inflection` (puste `missing` i `unresolved`, brak `source_error` i `ai_error`);
- każdej tabeli w `inflection_variants` sprawdzonej tak samo;
- dokładnego pokrycia indeksów, zgodnego z `sense_binding.groups`;
- `sense_binding` zgodnego z bieżącą tożsamością powyżej.

Pełne AI zapisuje `sense_binding` z odpowiedzi odmiany. Błąd wywołania zostawia kartę na `learnable` z ograniczonymi ponowieniami. Nauka nie czeka. Migracji kart testowych nie robimy (decyzja z 27 XI 2026). Źródła na produkcji są wyłączone.

Inwarianty bez zmian: `learnable` ≠ `ready`; `ready`, `content_is_complete` i `lexical_entries` dopiero po pełnej treści; jedna treść dla pary języków. Zasad nauki nie zmieniamy.

## Koszt

To są cele pomiaru. Nie są obietnicą liczby tokenów ani tego, że pierwsze wzbogacenie zawsze kończy się jednym wywołaniem.

- Pełne AI: czasowniki otrzymują tabelę z wariantami w jednym wywołaniu. Nieczasowniki z wieloma znaczeniami przechodzą osobne sprawdzenie.
- Słowo ze źródła z brakami lub sporami: wywołanie luk oraz osobne sprawdzenie pełnej tabeli.
- Słowo, któremu źródło dało pełną siatkę strukturalną: jedno dodatkowe wywołanie z całą tabelą, nie kilkoma formami podstawowymi.
- Wieloznaczne rzeczowniki z rodzajem: dodatkowe niezależne wywołanie profilu znaczeń, zarówno ze źródłem, jak i w pełnym AI.
- Słowo z różnymi odmianami: poprawki są rozstrzygane razem; dodatkowe luki czasownika uzupełnia się dla właściwej grupy.
- Po `ready` kolejny użytkownik tej samej pary nie płaci ponownie, bo treść jest we wspólnej treści. To istniejący inwariant, nie nowa gwarancja T-004.

**Rozważone i odrzucone:**
- **Pominięcie sprawdzenia, gdy źródło jest kompletne.** Pełna tabela oznacza, że źródło ma tabelę lematu. Częste słowa są często wieloznaczne (`lie`, `hang`, `hängen`). Pominięcie sprawdzenia oznaczałoby świadome zapisanie złej odmiany.
- **Uznanie kilku form podstawowych za dowód całej tabeli.** Reszta niezależnych form mogłaby należeć do innego znaczenia. Filtr zostaje, dowód nie.
- **Pytanie w zapytaniu o znaczenia.** Prompt znaczeń ([`ENRICH_MEANINGS_SYSTEM`](../../../../../../backend/app/ai/prompts/v1.py)) świadomie zabrania odmiany i ma szybko pokazać glosy ([E-002/F-004/T-004](../../../../E-002-szybka-nauka/features/F-004-karty/tasks/T-004-wczesniejsze-znaczenia.md)).
- **Pytanie w `study finish`.** To ścieżka krytyczna dla `learnable`. Ma też awaryjną ścieżkę `generate_examples`, w której odpowiedź by zginęła. Mieszanie zadań w jednym prompcie grozi pogorszeniem przykładów.
- **Źródło rozróżniające znaczenia:** dane Kaikki/Wiktextract dla [Band](https://kaikki.org/dictionary/German/meaning/B/Ba/Band.html) i [колено](https://kaikki.org/dictionary/Russian/meaning/%D0%BA/%D0%BA%D0%BE/%D0%BA%D0%BE%D0%BB%D0%B5%D0%BD%D0%BE.html) zawierają osobne znaczenia i odpowiadające im paradygmaty. [Kaikki podaje](https://kaikki.org/dictionary/index.html) licencje Wiktionary CC-BY-SA i GFDL; warunki wykorzystania, atrybucję oraz wpływ share-alike trzeba zakwalifikować przed integracją (F-003/T-004). Obecnie nie ma takiej integracji. Dane wymagają też oceny mapowania glos L1 na znaczenia oraz braków i wariantów źródła; ich dostępność nie dowodzi pokrycia wszystkich języków.

## Poza zakresem

- Widok w Androidzie: [E-006/F-007/T-002](../../F-007-odmiany-w-androidzie/tasks/T-002-odmiana-wedlug-znaczen.md).
- Odmiana rzeczowników i przymiotników sama w sobie należy do [F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md). T-004 dostarcza mechanizm, który F-006 wykorzystuje.
- Ćwiczenia na odmianę i naprawa zapisanych kart testowych.

## Testy (fałszywy LLM, bez płatnych wywołań)

1. Pełne AI, `lie` z glosami „leżeć”, „kłamać”: `inflection` ma *lay/lain*, a `inflection_variants` ma `meanings: [1]` z *lied/lied*. Jedno wywołanie.
2. Pełne AI, słowo bez różnic: brak `inflection_variants`, `sense_binding` zapisany, prompt i liczba wywołań jak dziś.
3. Ścieżka źródłowa, pełna siatka MorphyNet dla `lie`, karta z jedynym znaczeniem „kłamać”: sprawdzenie wiążące dostaje wszystkie niezależne formy źródła, nie tylko past i participle. Potem jedno rozstrzygnięcie pełnej tabeli. `inflection` ma *lied/lied*, formy uznane za wspólne (*lie/lies/lying*, jeśli AI je przyjmie) bez zmian, pochodzenie `sense_mismatch` na podmienionych polach.
4. Ścieżka źródłowa, pełna siatka, fałszywe AI zwraca `{}`: jedno wywołanie, którego wejście zawiera wszystkie niezależne formy. Formy źródła bez zmian, `decision: accepted`, `ready`. Ponowny przebieg przy zgodnej tożsamości z sekcji 3 nie wywołuje AI. Inne glosy, inna forma źródła, inna rewizja albo inna wersja reguł lub promptu wywołują ponownie.
5. Ścieżka źródłowa z brakami: po uzupełnieniu luk osobne powiązanie dostaje także formy wygenerowane przez AI.
6. Trzy grupy (`колено`, syntetyczna siatka rzeczownika): trzy tabele, pełne pokrycie indeksów, każdy indeks raz.
7. Wariant z innym rodzajem i posiłkowym (`Band`, `passer`): właściwe cechy i formy złożone w tabeli każdego wariantu.
8. `has_required_inflection`: niekompletny wariant, brakujący indeks, powtórzony indeks, znaczenie 0 tylko w wariancie albo brak zgodnego `sense_binding` (także w pełnym AI) daje `False`.
9. pg: karta z wariantami osiąga `ready` i trafia do `lexical_entries`. Drugi użytkownik tej pary dostaje identyczną treść bez wywołań AI. Zmiana rewizji źródła nie nadpisuje tego zapisu.
10. Prompt znaczeń bez zmian, a `learnable` nie czeka na odmianę.
11. Pełna siatka, w której sprawdzono tylko formy podstawowe, a inna niezależna forma źródła nie weszła do wywołania: nie `ready`. To jest regresja szkicu „kilka form wystarczy”.
12. Forma złożona regułą wchodzi do wejścia wiążącego. Gdy AI odrzuci wejście dla grupy, zależna forma nie jest bezwarunkowo dziedziczona.

Uruchomić `python scripts\ci_check.py` z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1`.

## Kryteria akceptacji

1. Każde znaczenie karty ma pełną, sprawdzoną odmianę: wspólną w `inflection` albo własną w `inflection_variants`. Pokrycie indeksów jest kompletne i jednoznaczne.
2. Brak list słów wieloznacznych w kodzie i promptach. Formy podstawowe, jeśli są w manifeście, są tylko wczesnym filtrem. Nie zastępują sprawdzenia niezależnych form źródła.
3. Mierzymy wywołania, nie obiecujemy tokenów. Przy brakach lub sporach po uzupełnieniu następuje sprawdzenie całej tabeli względem znaczeń; kompletna siatka źródłowa też wymaga takiego sprawdzenia. Zgodne, kompletne `sense_binding` nie woła AI ponownie. Niepełna odpowiedź nie jest uznawana za sukces po to, żeby zmieścić się w limicie wywołań.
4. Starszy Android dalej pokazuje `inflection` jako odmianę pierwszego znaczenia.
5. Testy przechodzą. Krótka próbka prawdziwego modelu (limit z T-002) obejmuje `lie`, `hang`, `hängen`, `passer` i `колено`, w ścieżce źródłowej (tam, gdzie źródło obejmuje słowo) i w pełnym AI. Wyniki z wersją kodu i modelu są zapisane w sekcji dowodów.
6. Kontrakt `inflection_variants` jest opisany dla F-007/T-002 i F-006.

## Dowody

Mechanizm wiązania i `inflection_variants` jest w kodzie. Test PostgreSQL z fałszywym LLM potwierdził zapis dwóch wariantów `lie` i ponowne użycie identycznej treści przez drugiego użytkownika bez odczytu źródła i wywołania AI. Zestaw testów odmiany i treści współdzielonej: 304 passed w izolowanej bazie.

Lokalna próba pięciu słów na indeksie źródeł i prawdziwym modelu wykazała, że strukturalna gotowość nie gwarantuje prawidłowości: `passer` z różnymi znaczeniami dostało jedną tabelę z `je suis passé`, a `Band` z trzema znaczeniami jedną tabelę z liczbą mnogą `Bände`. Pola uzupełnione przez AI nie zostały powiązane osobno z pozostałymi znaczeniami. Dodatkowo celowe usunięcie form wariantu `lie` przy zachowaniu metadanych `complete` nadal przeszło `has_required_inflection`. Wyniki wymagają poprawy i powtórzenia prób; nie dowodzą jakości pozostałych form ani wszystkich języków. Pełny raport próby pozostaje lokalnie w `.local`. Widok wariantów zostaje w F-007/T-002.

Po poprawkach testy regresyjne odmiany i treści współdzielonej: 410 passed w izolowanej bazie PostgreSQL. Realne próby `lie` i `passer` w pełnym AI zwróciły osobne tabele z właściwymi formami głównymi i posiłkowymi; to nie jest kontrola wszystkich kombinacji językowych.

Niezależny profil znaczeń nie jest wystarczającym zabezpieczeniem: w ostatniej próbie źródłowej profil i sprawdzenie zgodnie, lecz błędnie przyjęły rodzaj nijaki dla „tomu” i karta dostała `ready`. W innej próbie ich niezgodność zablokowała gotowość. `колено` w jednej próbie źródłowej miało błędne formy liczby mnogiej w wariantach mimo `ready`; w innej model rozdzielił trzy znaczenia poprawnie, co nie gwarantuje powtarzalności. Zatem **T-004 i F-006 pozostają otwarte**, a wyniki wymagają ponownej weryfikacji z wiarygodnymi danymi powiązanymi ze znaczeniami; zgodność odpowiedzi AI nie jest dowodem językowym.

Po ostatniej zmianie kodu pełne `scripts/ci_check.py` w izolowanej bazie przeszło: 1697 testów backendu, 4 testy skryptów, kontrola 17 lokalizacji i synchronizacji 16 języków. Zielone CI nie usuwa opisanych błędów semantycznych.

Przy `clore` [Larousse](https://www.larousse.fr/conjugaison/francais/clore/1635) oznacza imparfait jako nieużywany, natomiast [Usito](https://examen-francais-quebec.usito.usherbrooke.ca/d%C3%A9finitions/clore) podaje `closais` i pozostałe osoby. Sam brak w pierwszym źródle nie uzasadnia oznaczenia formy jako nieistniejącej ani wyjątku w kodzie.

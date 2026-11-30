# Formy składane regułą — analiza T-004 (30 XI 2026)

Wynik [E-006/F-004/T-004](../features/F-004-mapowanie-form/tasks/T-004-analiza-form-skladanych.md). Dokument jest dowodem analizy, nie drugim backlogiem; zakres do wdrożenia jest w [T-005](../features/F-004-mapowanie-form/tasks/T-005-formy-skladane-z-walidacja.md#zakres-zatwierdzony-po-t-004).

## Metoda

- **Indeks:** lokalny pełny indeks T-002 (`qualified.sqlite`), mapper `lookup_mapped_inflection` i wybór wartości jak w `_fetch_checked_inflection`: tylko sloty jednoznaczne dla jednego pola karty i `is_real_form`. Bez stagingu i bez OpenAI.
- **Próbka na język:**
  - 200 częstych czasowników: lista frekwencyjna `wordfreq` przecięta z lematami czasowników w indeksie;
  - 50 rzadkich: losowo, ziarno `20261130`, z rang 20 000–200 000 tej listy;
  - ręczne nieregularne, defektywne i z podwójnym imiesłowem, np. *imprimir*, *freír*, *yacer*, *faillir*, *erlöschen*, *cuocere*;
  - słowa ze smoke testu T-003/B7.
- **Wyjątek JA:** indeks ma tylko **107** lematów czasowników, więc próbka JA to 105 częstych + 3 ręczne i nie ma grupy rzadkiej.
- **Szum próbki EN:** przecięcie z `wordfreq` wpuszcza słowa funkcyjne, które MorphyNet EN ma jako „czasowniki” (*and*, *in*, *it*). W aplikacji te lematy nie trafiają do odmiany czasownika, bo część mowy rozstrzyga wcześniej enrichment. Udziały EN są przez to lekko zaniżone.
- **Skrypty i surowe wyniki:** `.local/e006-f4-t4/`, nieprzeznaczone do repozytorium:
  - `inventory.py`, `aggregate.py` — inwentarz;
  - `classes.py` — klasy;
  - `rules.py` — prototypy reguł, przykłady i odsetki odmów.

## Inwentarz braków — czasowniki

Średnio na czasownik z próbki częstej; „źródło” = pola wypełnione dziś przez mapper.

| Język | Pola karty | Źródło | Brak | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| es | 84 | 45,0 | 39,0 | 24,0 | — | — | 15,0 | ~0 |
| en | 56 | 12,1 | 43,9 | 6,0 | — | — | 36,0 | 1,9 + czasowniki bez paradygmatu |
| pl | 50 | 17,7 | 32,3 | 3,3 | 21,1 | — | 8,0 | ~0 |
| de | 41 | 16,0 | 25,0 | 6,0 | — | 12,0 | 1,9 | 5,0 |
| fr | 48 | 34,5 | 13,5 | 1,0 | — | 12,0 | — | 0,5 |
| it | 41 | 28,0 | 13,0 | — | — | 6,0 | 7,0 | ~0 |
| ja | 14 | 7,0 | 7,0 | — | 1,0 | — | 6,0 | 14 dla czasowników spoza indeksu |

Wyniki zgadzają się ze smoke testem B7, np. es 45/39, fr 35/13, pl 18/32. Próbka rzadka daje podobne udziały, z wyjątkiem DE: `prasens` 89% → 57%, `partizip_ii` 54% → 40%.

**Rzeczowniki i przymiotniki (zakres F-006):**
- Siatki rzeczowników nie mają slotów `construction`.
- Przymiotniki mają po dwa sloty analityczne, `comparative_analytic` i `superlative_analytic`, w es/pl/de/fr/it/en (np. *más*, *bardziej*, *more*). To kandydaci klasy A, ale pola karty dla tych części mowy definiuje dopiero [F-006/T-001](../features/F-006-odmiany-wszystkich-czesci-mowy/tasks/T-001-odmiany-na-kartach.md). Decyzję o regule podejmujemy tam, nie w T-005.
- Formy syntetyczne rzeczowników i przymiotników to klasy „źródło” albo E.

## Klasyfikacja pól czasownika per język

Legenda klas jak w T-004. Udział pól liczony na próbce częstej i rzadkiej.

### es — UniMorph spa (+ segmentacje)

| Pole (czas) | Typ slotu | Źródło częste/rzadkie | Klasa | Przykład z indeksu |
|---|---|---|---|---|
| presente, presente_subjuntivo, imperativo_afirmativo · tú | synthetic | 84% / 83%; 16–20% konfliktów | **D** `es.voseo_filter` | *tener*: *tienes*/*tenés* → *tienes* |
| imperfecto_subjuntivo (6) | synthetic | 0% | **D** `es.map_imperfecto_subjuntivo` | *hacer* → *hiciera* (LGSPEC1) |
| futuro_subjuntivo (6) | synthetic | 0% | **D** `es.map_futuro_subjuntivo` | *ser* → *fuere* |
| preterito_perfecto, pluscuamperfecto, futuro_perfecto, condicional_compuesto (24) | construction | 0% | **A** `es.haber_compound` | *hacer* → *he hecho*, *habría hecho* |
| pozostałe proste, gerundio, participio, imperativo_negativo | synthetic/construction | 99–100% | źródło | — |

**Wyjątki:**
- podwójny participio: *imprimir* (*impreso*/*imprimido*), *freír*, *elegir* (*electo*), *escribir* (archaiczne *escripto*) — odmowa;
- *ser* *eres*/*sos*;
- *ir* imperativo *ve*/*andá*;
- *yacer*: trzy warianty.

### en — MorphyNet eng

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| present_simple, past_simple, ing_form, past_participle | synthetic | 79–98% | źródło; **E** gdy brak paradygmatu | *want*, *run*, *find*, *remember*: w źródle jest tylko `V;NFIN` |
| present/past continuous, present/past perfect, future_will, going_to (36) | construction | 0% | **D** `en.constructions` | *strive* → *is striving*, *has striven*, *will strive* |
| conditionals (6) | construction | 0% | **A** `en.conditional_would`, wymaga decyzji | *smite* → *would smite* |

**Przyczyna D:**
- Reguła `_english_constructions` istnieje od T-002, ale wymaga cech `paradigm`, `allows_*`, `has_person_*` i `has_cell_*`.
- `_fetch_checked_inflection` wywołuje mapper bez cech, więc `slot_applicability` zwraca `None` i reguła nigdy nie działa.
- Nawet `paradigm=inflecting` nic nie zmienia.

**Wyjątki:**
- *be*;
- czasowniki modalne (*can*, *must*): brak `ing`/participle → odmowa;
- *beware*, *ought*: brak formy bazowej.

**Luka źródła (E):** MorphyNet EN nie ma paradygmatu dla części najczęstszych czasowników. Wymaga osobnej decyzji o źródle; poza T-005.

### pl — PoliMorf

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| czas_przeszly on/ona/ono/oni/one | synthetic | 100% gdy mapuje | źródło; **D** `pl.map_praet_agl` dla *móc*, *pomóc* | *mógł* (`nagl`), *mogł* (`agl`) |
| czas_przeszly ja/ty × m/f, my/wy × mv/fv (8) | synthetic | 0% | **B** `pl.past_person` | *mieć* → *miałem*, *miałaś*, *mieliśmy*; *móc* → *mogłem* (z `agl`) |
| tryb_przypuszczajacy (13) | synthetic | 0% | **B** `pl.conditional` | *przyjść* → *przyszedłbym*, *przyszłabyś*, *przyszlibyśmy* |
| czas_przyszly, niedokonane (9) | synthetic | 64% / 52% (dokonane ze źródła) | **A** `pl.future_imperfective` | *rozumieć* → *będę rozumieć* |
| czas_terazniejszy, dokonane | synthetic | brak, bo nie istnieje | **D** `pl.aspect_absent` (pole nieobecne) | *zrobić* → brak czasu teraźniejszego |
| imieslow_przeszly / imieslow_przyszly | synthetic | 0% | **D** `pl.map_pant`, `pl.map_pcon`; nieobecne według aspektu | *zrobić* → *zrobiwszy*; *mieć* → *mając* |
| tryb_rozkazujacy | synthetic | 94% / 92%, 5% konfliktów | źródło; konflikty → AI | *stać*: *stań*/*stój* (dwa leksemy) |

**Wyjątki:**
- czasowniki dwuaspektowe, np. *eksplodować* `imperf.perf`;
- homonimy aspektowe, np. *stać* (imperf/perf);
- *powinien* (brak bezokolicznika i czasu przeszłego).

Wszystkie odmawiają w regułach aspektu.

### de — MorphyNet deu

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| futur_i (6) | construction | 0% | **A** `de.futur_i` | *schwimmen* → *werde schwimmen*, *wird schwimmen* |
| imperativ du | synthetic | 36%, 21% konfliktów | **D** `de.imperativ_du_variant`, forma długa (decyzja 4) | *machen*: *mach*/*mache* → *mache* |
| perfekt, plusquamperfekt (12) | construction | 0% | **C → E** | posiłkowy *haben*/*sein* i Partizip II |
| präteritum, partizip_ii, konjunktiv_ii, część präsens | synthetic | 54–89% częste | **E** (luka źródła) | *gehen*: brak *ging*, *gegangen* |

**Problem jakości źródła:** MorphyNet deu nie ma Präteritum ani Partizip II dla większości czasowników mocnych (*gehen*, *kommen*, *lassen*, *werden*). Zawiera też błędne formy, np. *erlöschen* → *gelöscht* (poprawnie *erloschen*) i *backen* → *gebackt* (standard *gebacken*). Dlatego DE Perfekt nie dostaje reguły.

**Konflikty `-ern`/`-eln`:** *ändere*/*ändre*/*änder* — odmowa.

### fr — MorphyNet fra

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| gerondif (1) | construction | 0% | **A** `fr.gerondif` | *naître* → *en naissant* |
| passé composé, plus-que-parfait (12) | construction | 0% | **C** `fr.compound_aux` z listą *être* | *naître* → *je suis né*; *voir* → *j'ai vu* |
| participe_passe | synthetic | 89% częste | źródło; **E** dla nieregularnych | *faire*, *dire*, *prendre* bez participe passé w źródle |
| pozostałe proste | synthetic | 96–100% | źródło | — |

**Wyjątki:**
- czasowniki z dwoma posiłkowymi: *passer*, *sortir*, *monter*, *descendre*, *rentrer*, *retourner* i ich złożenia, *accourir*, *apparaître*, *convenir*, *demeurer*, *disparaître*, *ressusciter*, *éclore*;
- lematy zwrotne *se …*;
- brak participe passé.

Wszystkie odmawiają.

### it — Morph-it! (UD)

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| loro we wszystkich czasach, imperativo, gerundio | synthetic | 84% (16% konfliktów), gerundio 0% (100% konfliktów) | **D** `it.variant_filter` | *mangian*/*mangiano* → *mangiano*; *saran*/*saranno* → *saranno*; gerundio *mangiando* z [*mangiandolo*, *mangiante*, …] |
| passato_prossimo (6) | construction | 0% | **C → E** | posiłkowy *avere*/*essere* |

**Wyjątki:**
- warianty leksykalne *cocemmo*/*cuocemmo*;
- *essere* imperativo *sei*/*sii*;
- forma w formie z enklityką, której nie ma bez enklityki.

Wszystkie odmawiają.

### ja — UniMorph jpn

| Pole | Typ | Źródło | Klasa | Przykład |
|---|---|---|---|---|
| masu × 6 osób | synthetic | slot jest, ale 0% pól | **D** `ja.masu_persons` | *書く* → *書きます* we wszystkich 6 polach |
| imperative | synthetic | 0% | **B** `ja.imperative` | *ある* → *あれ*, *言う* → *言え*, *食べる* → *食べろ* |
| jisho, te, ta, nai, potential | synthetic | 100% w indeksie | źródło | — |

**Przyczyna D:** `_single_field_slots` celowo odrzuca slot przypięty do 6 pól osobowych. Forma *masu* nie zależy od osoby, więc kopia jest bezpieczna. T-005 ma to potwierdzić na odpowiedziach AI z kart B7.

**Luka źródła (E):** poza 107 czasownikami z indeksu wszystkie 14 pól idzie do AI. Np. *勉強する* nie ma w indeksie. To największa luka JA i wymaga nowego źródła klasy czasownika (np. JMdict/EDRDG) po kwalifikacji F-003/T-004; poza T-005.

## Specyfikacje reguł

**Zasady wspólne dla wszystkich reguł:**
- Wynik to klucze slotów, czyli pola karty `tenses/<czas>/<osoba>`.
- Reguła odmawia, gdy wejście ma konflikt albo go brak.
- Przykłady pochodzą z indeksu (prototyp `rules.py`).
- Odsetek odmów liczony na próbce T-004, w nawiasie liczba czasowników.
- Tablice posiłkowych są zamknięte i krótkie, więc wolno je wpisać na stałe (wyjątek z T-004 pkt 3). Test T-005 porównuje je z paradygmatem posiłkowego w indeksie. Dla *haber* 5/6 form zgodnych; *ha*/*hay* to konflikt źródła, a tablica używa *ha*.

| Id | Wejście | Wynik | Odmowa | Przykłady: regularny · nieregularny · rzadki · odmowa | Odmowy w próbce |
|---|---|---|---|---|---|
| `es.haber_compound` | participio (1 forma) + tablica *haber* (pres/impf/fut/cond) | 24 pola złożone | konflikt lub brak participio | *ver* → *he visto* · *hacer* → *he hecho* · *aquietar* → *habría aquietado* · *imprimir* (*impreso*/*imprimido*) | 4/260 (1,5%) |
| `es.voseo_filter` | 2 kandydaci tú | pole tú | po odfiltrowaniu nie zostaje dokładnie 1 | *imprimir* *imprimes* (−*imprimís*) · *hacer* *hagas* (−*hagás*) · *confluir* *confluye* (−*confluí*) · *ser* *eres*/*sos* | 44/765 slotów |
| `es.map_imperfecto_subjuntivo` | tagi `SBJV;PST;LGSPEC1` (forma *-ra*) | 6 pól | brak albo więcej niż 1 forma | *ver* → *viera* · *ser* → *fuera* · *confluir* → *confluyera* · *concernir* (brak) | 1/260 |
| `es.map_futuro_subjuntivo` | `SBJV;FUT` | 6 pól | jw. | *ver* → *viere* · *hacer* → *hiciere* · *sapear* → *sapeare* · *concernir* | 1/260 |
| `en.constructions` | base, ing, past participle (po 1) + stałe *am/is/are/was/were/has/have/had/will/going to* | 36 pól | *be*, brak wejścia | *correlate* → *is correlating* · *strive* → *has striven* · *reinstate* → *will reinstate* · *can* (brak `ing`) | 50/258, z czego ~40 to szum próbki i modalne |
| `en.conditional_would` | base | 6 pól `conditionals` | jak wyżej | *correlate* → *would correlate* · *smite* → *would smite* · *tripwire* → *would tripwire* · *ought* | jw. |
| `pl.map_praet_agl` | `praet` `nagl` (pole 3. os.) i `agl` (temat 1./2. os.) | czas_przeszly on + wejście dla `pl.past_person` | brak obu | *móc* → *mógł*/*mogł-* · *nieść* → *niósł*/*niosł-* · — · *iść* (brak podziału, więc temat = *szedł*) | — |
| `pl.past_person` | on (albo forma `agl`), ona, oni, one + *-em/-eś*, *-m/-ś*, *-śmy/-ście* | 8 pól | brak którejś formy 3. os. | *mieć* → *miałem*, *miałaś*, *mieliśmy* · *pragnąć* → *pragnąłem* · *szkolić* → *szkoliłyście* · *powinien* (brak) | 8/253 (po `agl`; bez niego dodatkowo 18 alternacji) |
| `pl.conditional` | on/ona/ono/oni/one + *-bym/-byś/-by/-byśmy/-byście* | 13 pól | brak formy 3. os. | *być* → *byłbym*, *bylibyśmy* · *przyjść* → *przyszedłbym* · *moczyć* → *moczyłybyście* · *zawisnąć* (brak) | 8/253 |
| `pl.future_imperfective` | aspekt `imperf` (wszystkie wpisy) + bezokolicznik + tablica *będę…* | 9 pól | aspekt mieszany lub nieznany | *mieć* → *będę mieć* · *chcieć* → *będą chcieć* · *szkolić* → *będziesz szkolić* · *stać* (imperf+perf) | 8/253 |
| `pl.aspect_absent` | aspekt jednoznaczny | **pola nieobecne**: perf → czas_terazniejszy, imieslow_przyszly; imperf → imieslow_przeszly | jw.; źródło ma formę, którą reguła oznaczałaby jako nieobecną | *zrobić* (brak teraźniejszego) · *przyjść* · *wyrobić* · *eksplodować* | 8/253 |
| `pl.map_pant`, `pl.map_pcon` | tagi `pant`, `pcon` | imieslow_przeszly, imieslow_przyszly | 0 albo więcej niż 1 forma | *zrobić* → *zrobiwszy* · *znaleźć* → *znalazłszy* · *moczyć* → *mocząc* · *pomóc* (warianty) | brak zgodny z aspektem |
| `de.futur_i` | lemat = bezokolicznik + tablica *werden* | 6 pól | lematu nie ma jako czasownika w indeksie | *machen* → *werde machen* · *können* → *wird können* · *sticheln* → *werdet sticheln* · *demolieren* (brak bezokolicznika; dopuszczalne wejście z lematu) | 3/256 |
| `de.imperativ_du_variant` | 2 kandydaci *X* i *Xe* | imperativ du = *Xe* (decyzja 4) | inne warianty (*-ern*/*-eln*) | *machen* → *mache* · *haben* → *habe* · *verkneifen* → *verkneife* · *ändern* (3 warianty) | 18/159 |
| `fr.gerondif` | participe présent (1 forma) | gerondif | 0 albo więcej niż 1 forma | *confiner* → *en confinant* · *faire* → *en faisant* · *clore* → *en closant* · *faillir* | 2/256 |
| `fr.compound_aux` | participe passé (1) + przejrzana lista *être* (zamknięta) + tablice *avoir/être* (présent, imparfait) | 12 pól | lista dwóch posiłkowych, lemat *se …*, brak participe | *voir* → *j'ai vu* · *naître* → *je suis né*, *nous sommes nés* · *baffer* → *ils ont baffé* · *passer* | 30/256 (24 to brak participe w źródle) |
| `it.variant_filter` | kandydaci slotu | jeden kandydat | po odrzuceniu apokopy (*-o*, *-no*), enklityk i participio presente w gerundio nie zostaje 1 | *corredano* (−*corredan*) · *essendo* (z 11) · *nacquero* · *cocemmo*/*cuocemmo* | do ponownego pomiaru w T-005 (prototyp nie obsługiwał *-no*) |
| `ja.masu_persons` | slot `catalog_masu` (1) | 6 pól osobowych | brak *masu* | *ある* → *あります* · *する* → *します* · *なる* → *なります* · *問う* | 3/108 |
| `ja.imperative` | jisho + potential: ichidan, gdy potential = rdzeń + *られる*; godan, gdy potential = forma *-e* + *る* | imperative | *する*, *来る*, czasowniki honoryfikatywne, brak potential | *食べる* → *食べろ* · *言う* → *言え* · *ある* → *あれ* · *来る* | 5/108 |

**Szczegóły stałych:**
- **es tú:**
  - wariant *vos* w presente = rdzeń + *-ás/-és/-ís*;
  - w imperativo = rdzeń + *-á/-é/-í*;
  - w subjuntivo = rdzeń bezokolicznika + *-és* (dla *-ar*) albo *-ás* (dla *-er/-ir*), np. *podás*, *aserrés*.
  - Porównanie bez akcentów nie może usuwać tyldy z *ñ*.
- **pl osoby:** ja_m/ty_m = forma `agl` albo on + *-em/-eś*; ja_f/ty_f = ona + *-m/-ś*; my/wy mv = oni + *-śmy/-ście*; my/wy fv = one + *-śmy/-ście*.
- **pl tryb przypuszczający:** on + *bym/byś/by*, ona + …, ono + *by*, oni + *byśmy/byście/by*, one + ….
- **fr *être*:** zgoda imiesłowu w rodzaju męskim (*je suis né*, *nous sommes nés*). Wymaga decyzji właściciela.

## Klasa C — decyzje

| Język | Decyzja | Uzasadnienie |
|---|---|---|
| fr | **Reguła z przejrzaną listą *être*** (`fr.compound_aux`) | Zbiór czasowników z *être* jest zamknięty: ok. 20 rdzeni i ich złożenia. Czasowniki z dwoma posiłkowymi i lematy zwrotne odmawiają. Lista jest stałą tabelą przejrzaną przez właściciela, a nie nowym źródłem. Opcjonalnie T-005 sprawdzi listę z GLAWI, wstępnie wybranym w [kwalifikacji prawnej](./wstepna-kwalifikacja-prawna-2026-11-29.md), jeśli ten zbiór zawiera posiłkowy. |
| it | **Zostaje AI** (`inflection_gaps`) | Czasowniki z *essere* nie tworzą zamkniętej listy: ruch, zmiana stanu, zwrotne, nieosobowe, wiele z dwoma posiłkowymi. Żadne wybrane źródło nie podaje posiłkowego. Po regułach D zostaje 6 pól passato prossimo; osobne pytanie o posiłkowy kosztuje stały narzut promptu i nie zastąpi samego wywołania. |
| de | **Zostaje AI** | Posiłkowy *sein* nie tworzy zamkniętej listy, a Partizip II jest wejściem, którego źródło nie ma albo ma błędne dla czasowników mocnych. Reguła nie może dać pewnego wyniku. |

Wąskie pytanie o posiłkowy (`inflection_aux`) **nie wchodzi do T-005**. Wraca jako osobny task tylko wtedy, gdy weryfikacja F-005 pokaże, że IT/DE są istotnym kosztem.

## Szacunek zysku

**Założenia:**
- Koszt `inflection_gaps` ze smoke testu B7.
- Oszczędność jest pełna tylko wtedy, gdy po regułach nie zostaje żaden brak, bo wtedy wywołanie AI znika.
- Mniejsza liczba pól obniża głównie tokeny wyjścia, a narzut promptu zostaje.

| Język | Pól do AI dziś → po T-005 (częste) | Czasowniki bez wywołania `inflection_gaps` | Szac. oszczędność / kartę czasownika |
|---|---|---|---|
| es | 39 → ~0,5 | ~90% | ~0,012 USD z 0,031 (~40%) |
| pl | 32 → ~0,5 | ~95% | ~0,017 USD z 0,034 (~50%) |
| en | 44 → ~8 (średnio; 0 dla czasowników z paradygmatem) | ~80% | ~0,008 USD z 0,032 (~25%) |
| fr | 13,5 → ~2 | ~85% | ~0,005 USD z 0,021 (~24%) |
| it | 13 → ~6,5 | ~0% (passato prossimo) | ~0,002 USD (~8%) |
| de | 25 → ~17 | ~0% | ~0,002 USD (~7%) |
| ja | 7 → 0 w indeksie; 14 poza nim | tylko 107 czasowników z indeksu | pomijalna |

Szacunek sprawdzi powtórzony smoke test w T-005 (kryterium 6) i porównanie kosztów w weryfikacji F-005.

## Luki poza T-005 — rekomendacje

1. **ja:** źródło klas czasowników (np. JMdict/EDRDG) i koniugacja regułą typu B dla wszystkich czasowników. Wymaga kwalifikacji F-003/T-004. Bez tego JA pozostaje prawie w całości AI.
2. **de:** źródło Präteritum i Partizip II czasowników mocnych, bo MorphyNet deu ma luki i błędy. Wymaga kwalifikacji. Do tego czasu DE Perfekt zostaje przy AI.
3. **en i fr:** czasowniki bez paradygmatu w MorphyNet (*want*, *run*, *find*; FR participe passé *faire*, *dire*, *prendre*). Sprawdzić drugie wybrane źródło albo kwalifikację nowego.
4. **Wdrożenie indeksu na produkcję:** nadal nie ma taska (luka odnotowana przy liście zadań E-006).

## Decyzje właściciela (zatwierdzone 30 XI 2026)

1. es `imperfecto_subjuntivo` = forma *-ra* (*hiciera*), nie *-se*. Obie formy są poprawne, ale *-ra* jest częstsza.
2. en `conditionals` = *would* + base (*would take*). Dziś manifest nie definiuje tego pola, więc definicja trafia do manifestu.
3. pl przyszły niedokonany = *będę* + bezokolicznik (*będę pisać*) dla wszystkich osób. Prompt `paradigm_rules` pl pkt 4 zostaje zmieniony tak samo, żeby AI i reguła były spójne.
4. de imperativ du = **forma długa** (*mache*, *gehe*), gdy źródło ma obie.
   - To zmiana wobec propozycji.
   - Krótka forma bywa błędna przy rdzeniach na *-d/-t* oraz na spółgłoskę + *m/n* (*arbeite*, *atme*, *öffne*).
   - Długa forma jest poprawna zawsze, gdy źródło ma obie.
5. fr reguła *être* (etap 2) działa na jawnej liście słowo po słowie, nie według wzoru. Pochodne *venir* bywają z *avoir*: *prévenir*, *subvenir*, *contrevenir*. Właściciel przegląda listę przed włączeniem. Zgoda imiesłowu w rodzaju męskim.
6. Zakres i kolejność T-005 według [T-005 — zakres](../features/F-004-mapowanie-form/tasks/T-005-formy-skladane-z-walidacja.md#zakres-zatwierdzony-po-t-004).

# E-006/F-005/T-003 · AI rozstrzyga pola, których nie ustaliły źródła

**Status:** `in_progress` — kod i testy z fałszywym LLM są na gałęzi; lokalne CI z PostgreSQL przeszło. `verification_required` dla próbki prawdziwego modelu na włączonym indeksie źródeł. Źródła nadal wyłączone. · **Feature:** [E-006/F-005](../README.md).

## Zasada właściciela (6 XII 2026) — nadrzędna

Darmowe źródło i reguła są pierwszym krokiem. AI wywołujemy **tylko** dla pól, których źródła nie ustaliły **poprawnie dla tej karty**. Są to cztery przypadki:
- forma nie istnieje w źródle;
- źródła są sprzeczne;
- forma ze źródła lub reguły została odrzucona przez walidację;
- forma ze źródła należy do innego znaczenia niż znaczenie karty (rozpoznawanie i warianty: [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md)).

Dla takich pól **ostatecznie decyduje AI**.

- Nie ma list wyjątków dla konkretnych słów, ani ukrywających pola, ani wymuszających formy.
- Opinia poradni (PWN, Larousse itp.) nie jest powodem trwałego ukrycia formy.
- Właściciel nie rozstrzyga pojedynczych słów.
- Jakość jest ważniejsza niż koszt. AI nie generuje od nowa form, które źródło ustaliło, i ich nie poprawia z powodów stylistycznych. Sprawdzenie według [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md) obejmuje całą tabelę, również formy z reguł i luk AI; może odrzucić formę niepasującą do znaczenia lub nieistniejącą, ale nie za rzadkość czy zalecenia stylistyczne.

Zasada zastępuje regułę z [T-002](./T-002-weryfikacja-jakosci-form.md): „konflikt źródeł nie jest wysyłany do AI i pozostaje nierozstrzygnięty”.

**Słowa wieloznaczne (decyzja 6 XII 2026):** każde znaczenie karty ma pełną odmianę; wspólną albo własną, gdy formy się różnią, np. `lie` „leżeć” → `lay/lain`, „kłamać” → `lied`. Realizuje to [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md). W T-003 AI rozstrzyga pola tabeli pierwszego znaczenia karty (`inflection`). T-004 rozszerza ten sam mechanizm na tabele pozostałych znaczeń. Włączenie źródeł na produkcji wymaga obu tasków.

## Cel

Każde wymagane pole odmiany kończy się jednym z dwóch wyników: **forma** (ze źródła, reguły albo AI) lub **brak formy** (`absent`, ze źródła, reguły albo decyzji AI). Stan „nierozstrzygnięty” jest wyłącznie przejściowy: oznacza „wyślij do AI”, a nie wynik zapisany na stałe.

Po skutecznej odpowiedzi AI karta osiąga `ready` i trafia do `lexical_entries`, więc kolejni użytkownicy tej pary języków nie płacą ponownie.

## Problem (stan kodu na gałęzi)

### 1. Pole `unresolved` nigdy nie trafia do AI i blokuje `ready`

- [`has_required_inflection`](../../../../../../backend/app/lsp/enrichment.py) wymaga pustego `unresolved`.
- `_fetch_checked_inflection` i `_retry_full_ai_inflection` pomijają te pola przy budowaniu listy dla AI (`key not in unresolved`).
- Poprzednie odpowiedzi AI też nie są dla nich użyte (`_previous_ai_answers` → `key not in unresolved`).
- `_guard_full_inflection` przywraca z zapisanego `check` powody `person_alias_conflict` i `aspect_conflicts_with_present`. Odpowiedź AI dla tych pól jest więc zawsze odrzucana.

Skutek: karta zostaje na `learnable` i nie trafia do `lexical_entries` ([`_persist_enrichment_result`](../../../../../../backend/app/services/card_jobs.py)). Kolejny użytkownik płaci za pełne wzbogacenie od nowa, a `resume_pending_enrichment` wykonuje do `_MAX_SIDE_RETRIES = 3` ponowień, które nic nie zmienią. Nauka działa, bo `learnable` wystarcza.

### 2. Prompty każą AI pomijać pola, więc AI nie może rozstrzygnąć

Ten mechanizm jest **ogólny**, nie dotyczy tylko list słów, i wcześniejsza wersja tego taska go pomijała. W [`prompts.py`](../../../../../../backend/app/lsp/prompts.py):

- pełny prompt, reguła 7: „If one slot needs different forms for multiple meanings … omit that field”;
- prompt luk, reguły 5–7: „Uncertainty, a disputed form, or a meaning-dependent choice … omit that key”, „If the supplied meanings do not identify one form … omit the affected key”;
- `_meaning_context_block` bez znaczeń: „do not guess a sense”.

Pominięty klucz zostaje `missing`, a ponowienie wysyła ten sam prompt, więc karta może nigdy nie osiągnąć `ready`. Samo usunięcie list słów nie realizuje zasady właściciela.

### 3. Listy słów łatały błędy AI, nie źródeł

`_KNOWN_QUALITY_LEMMAS`, `_known_field_exceptions`, `_POLISH_REFERENCE_FORMS`, `_lemma_quality_guidance` i wyjątek `potrafiwszy` w `_polish_unverified_ai_anterior` powstały po próbkach, w których **AI** podało `je closais`, `я побежу`, `idź` dla `pójść` i `czytawszy` ([T-001](./T-001-sprawdzanie-i-uzupelnianie.md), [T-002](./T-002-weryfikacja-jakosci-form.md)). Wcześniejsza wersja taska błędnie przypisywała `idź` źródłu. Dotyczy to wszystkich pozycji, także `móc`, `pójść`, `победить` i `lie`/`hang`: każda z nich jest listą wyjątków dla konkretnego słowa, więc wszystkie usuwamy.

### 4. Odrzucona odpowiedź AI wraca w pętli

`_polish_unverified_ai_anterior` usuwa imiesłów uprzedni podany przez AI, gdy uznaje czasownik za niedokonany. Pole staje się `missing`, kolejne ponowienie pyta AI o to samo, AI znowu podaje formę i znowu jest ona odrzucona. Podobnie działają walidatory kształtu (`polish_adverbial_form_valid`, odczyt kana).

### 5. Forma ze źródła nie jest powiązana ze znaczeniem karty

Zakwalifikowane źródła opisują **lemat**, nie znaczenie. MorphyNet, PoliMorf, UniMorph i Morph-it to listy form wyciągnięte z Wiktionary lub słowników fleksyjnych, bez informacji o znaczeniu. Brak konfliktu nie dowodzi więc, że forma jest poprawna dla znaczenia karty. Przykład z [T-001](./T-001-sprawdzanie-i-uzupelnianie.md): MorphyNet EN zna dla `lie` tylko `lay/lain`. Karta „kłamać” dostała te formy bez wywołania AI i ze statusem `complete`, choć poprawne jest `lied/lied`. Podobnie `hang` „powiesić” wymaga `hanged`, a nie `hung`.

Obecne zabezpieczenie to lista słów (`_sense_dependent_fields` dla `lie`/`hang`), więc musi zniknąć. Usunięcie go bez zamiennika łamie jednak zasadę właściciela: zostawia formę, której źródło nie ustaliło poprawnie dla tej karty. Wcześniejsza wersja taska uznawała to za akceptowane ryzyko; to było błędne. Zamiennik musi działać dla każdego słowa, bez listy: podział znaczeń z [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md).

Gdy źródło zawiera formy obu znaczeń jednego lematu (dwa paradygmaty pod tym samym hasłem), powstaje zwykły konflikt (`mapped.conflicts`) i wystarcza ścieżka z sekcji B.

## Gdzie dziś powstaje `unresolved` i co się zmienia

Kod w [`backend/app/lsp/enrichment.py`](../../../../../../backend/app/lsp/enrichment.py), chyba że zaznaczono inaczej.

| Powód | Miejsce | Po zmianie |
|---|---|---|
| `larousse_inusite`, `source_disagreement`, `potential_not_useful`, `source_disagreement_or_disuse` | `_known_field_exceptions` (`clore`, `falloir`, `ある`, `potrafić`) | usunięte: źródło, reguła albo AI |
| wyłączenia `móc`, znany brak `победить`, cecha `aspect` dla `победить` | `_known_field_exceptions`, `_record_known_exclusions`, `_record_known_absences` | usunięte: źródło, reguła albo AI |
| forma referencyjna (`pójść`, `potrafić`) | `_POLISH_REFERENCE_FORMS`, `_matches_reference_form` | usunięte |
| podpowiedzi „omit …”/„prefer …” | `_lemma_quality_guidance` w `prompts.py` | usunięte w całości |
| `sense_ambiguous_or_unavailable` | `_sense_dependent_fields` (lista `lie`/`hang`; francuskie czasowniki z dwoma posiłkowymi) | usunięte; zastępuje je ogólny podział znaczeń i odmiana dla każdego znaczenia ([T-004](./T-004-odmiana-dla-kazdego-znaczenia.md)) |
| `source_disagreement` | `mapped.conflicts` (np. es `freír` subj. `frías`/`frias`) | pole idzie do AI z kandydatami ze źródeł |
| `invalid_adverbial_form` | forma źródła lub reguły odrzucona walidacją kształtu (pl) | traktowana jak brak formy ze źródła → AI |
| `aspect_conflicts_with_present` | `_guard_full_inflection` (pl/ru) | pola i aspekt wysłane do AI; brak przywracania z zapisu |
| `person_alias_conflict` | `_normalize_pt_br_person_keys` | pola wysłane do AI; brak przywracania z zapisu |
| `previous_source_conflict` | ścieżka `SourceUnavailableError` | usunięte; awaria źródła daje `source_error` jak dotąd, a w kolejnym przebiegu pole jest zwykłym brakiem |

Zostają reguły gramatyczne, które nie są wyjątkami dla słów, lecz danymi reguły: posiłkowy *être* (`FR_ETRE`) i lista czasowników z dwoma posiłkowymi (`FR_DUAL`). Dla tych drugich reguła T-005 odmawia złożenia formy, więc pola trafiają do AI ze znaczeniami karty. Zostaje też pt-br `regional_variant`, które jest cechą języka, nie słowa.

## Proponowany projekt

### A. Model danych: spór to brak z dodatkowym kontekstem

- Pole, którego źródła nie ustaliły, trafia do `requested` razem z brakami. Dla prompta i audytu zapisujemy powód i kandydatów, np. `disputes: {key: {"reason": "source_disagreement", "candidates": ["frías", "frias"]}}`.
- `check.unresolved` pozostaje w schemacie dla zgodności, ale po przebiegu z odpowiedzią AI jest puste. Gdy AI zawiedzie (błąd, brak klucza, odrzucona forma), pole zostaje **`missing`** i wraca w kolejnym, ograniczonym ponowieniu. Nie jest trwale `unresolved`.
- `has_required_inflection` nadal wymaga pustych `missing` i `unresolved`. Usuwa się z niego cały blok `known_exception`, w tym `móc`, `победить`, `gramota.ru`, `wsjp.pl` i `sense_guard`.

### B. Ścieżka źródłowa (`_fetch_checked_inflection`)

1. Konflikty źródeł, formy odrzucone walidacją i braki trafiają do **tego samego** wywołania `generate_lsp_inflection_gaps`. Spór nie powoduje dodatkowego wywołania. Karta strukturalnie kompletna i bez sporów nie woła tego uzupełnienia, ale nie jest przez to ustalona dla znaczeń karty. Powiązanie każdej niezależnej formy źródła ze znaczeniami dodaje [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md). Kilka form podstawowych nie zastępuje tego powiązania.
2. Prompt luk dostaje kandydatów ze źródeł dla pól spornych, np. „sources disagree: frías | frias”. AI wybiera właściwą formę albo podaje inną, jeśli obie są błędne. Nie dodaje to kosztu, a poprawia jakość decyzji.
3. Odpowiedź AI dla pola spornego ma pochodzenie `{"source": "ai", "arbitrated": "<powód>", "candidates": [...]}`. `null` od AI daje `{"source": "ai", "absent": true, "arbitrated": ...}`, bo to też decyzja AI.
4. Poprzednia odpowiedź AI jest używana ponownie, gdy kandydaci są tacy sami. Przy zmianie danych źródła pole idzie do AI ponownie.
5. Formy źródła lub reguły, które nie są sporne, nie są generowane od nowa ani nadpisywane. Sam brak sporu nie dowodzi, że forma należy do znaczenia karty. To powiązanie, dla każdej niezależnej formy źródła, dodaje [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md).

### C. Ścieżka pełnego AI (`fetch_lsp_inflection` → `_guard_full_inflection`, `_retry_full_ai_inflection`)

- Usunąć filtr `key not in unresolved` przy budowaniu listy dla AI.
- Nie przywracać `person_alias_conflict` ani `aspect_conflicts_with_present` z zapisanego `check`. Te powody wynikają wyłącznie z bieżącej odpowiedzi.
- Dla pl/ru przy konflikcie aspektu ponowienie pyta o pola czasu teraźniejszego i przyszłego oraz o `features.aspect` (`request_aspect`).
- Przy braku źródeł kontrola siatki i pochodzenia działa jak dziś.

### D. Prompty (ogólne, bez list słów)

- **Każdy żądany klucz musi dostać decyzję:** formę albo `null`. `null` oznacza „ta forma nie istnieje dla tego lematu w danym znaczeniu”. Rzadkość, nieporadność czy uwaga poradni nie są powodem do `null`, jeśli forma istnieje w języku.
- **Wieloznaczność:** w T-003 AI wypełnia tabelę pierwszego znaczenia karty, a wszystkie glosy są przekazywane jako kontekst. Bez glos AI odmienia w najczęstszym znaczeniu. Warianty dla pozostałych znaczeń dodaje T-004; polecenia „omit” nie wracają.
- Pozostają: zakaz form innego lematu lub partnera aspektowego, zakaz placeholderów, zachowanie znanych form, dokładne klucze.
- Usunąć `_lemma_quality_guidance`.

### E. Walidacja bez pętli

- **Walidatory kształtu** (`polish_adverbial_form_valid`, odczyt kana, struktura): odrzucona odpowiedź AI daje `missing` i ograniczone ponowienie jak dziś. Zalecane: w tym samym przebiegu jedno natychmiastowe ponowne zapytanie tylko o odrzucone lub pominięte klucze, z informacją o powodzie odrzucenia. Jakość jest ważniejsza niż koszt, a ponowienie co 15 min przy pustym wyniku jest droższe w czasie i tak samo płatne.
- **Reguła aspektu dla imiesłowu uprzedniego (pl)** przestaje odrzucać formę i staje się decyzją:
  - gdy źródło (PoliMorf) podaje wyłącznie `imperf`, pole jest `absent` z pochodzeniem `{"source": "rule", "rule": "pl_imperfective_no_anterior", ...}` i nie trafia do AI;
  - gdy aspektu ze źródła brak (pełne AI), AI podaje `features.aspect`. Dla `imperfective` stosujemy tę samą regułę i `absent`, dla `perfective` lub dwuaspektowych decyduje forma od AI;
  - heurystyka „czas teraźniejszy + `będę …`” nie odrzuca już formy w pętli; najwyżej wskazuje, że trzeba zapytać o aspekt.
- Usunąć wyjątek `potrafiwszy`.

### F. Gotowość i cache

- `_QUALITY_GUARD` dostaje nową wersję, bo zmienia się znaczenie `complete` (bez bloku `known_exception`). Zapisane karty przy ponownym sprawdzeniu przechodzą zwykłe, ograniczone ponowienie. Migracji kart testowych nie robimy (decyzja z 27 XI 2026), a źródła na produkcji są wyłączone, więc dotyczy to tylko danych testowych. Wymóg `sense_binding` i wariantów dodaje T-004.
- Inwarianty bez zmian: `learnable` ≠ `ready`; odmiana nie przyspiesza `ready`; jedna wspólna treść dla pary języków.

## Ryzyka po zmianie

- **Formy źródła sporne stylistycznie** (np. japońskie `あれる` dla egzystencjalnego `ある`, jeśli podaje je źródło) są pokazywane. Wynika to z zasady „opinia nie ukrywa formy”.
- **Sam T-003 nie wiąże form źródła ze znaczeniem.** Bez T-004 karta `lie` „kłamać” w ścieżce źródłowej dostałaby `lay/lain`, bo lista `lie`/`hang` znika. Nie włączać źródeł i nie usuwać tych osłon w wydaniu, które ma tylko T-003. Na produkcji źródła są dziś wyłączone.
- **Decyzja AI nie jest weryfikowana semantycznie.** Ograniczenie z T-002 nadal obowiązuje.

## Poza zakresem

- Ponowne użycie częściowej treści kart `learnable` dla kolejnych użytkowników (dawne pytanie 5). Po tej zmianie większość kart osiąga `ready` i trafia do `lexical_entries`, więc korzyść maleje. Jeśli wróci, potrzebny jest osobny task z analizą identyczności treści w parze języków.
- Odmiana dla każdego znaczenia i powiązanie form źródła ze znaczeniami: [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md) (backend) i [F-007/T-002](../../F-007-odmiany-w-androidzie/tasks/T-002-odmiana-wedlug-znaczen.md) (Android).
- Naprawa zapisanych kart testowych.

## Testy

Poniższe testy w [`test_inflection_check.py`](../../../../../../backend/tests/test_inflection_check.py) zostały odwrócone w miejscu (6 XII 2026). Nie przywracać starej zasady „zostaw nierozstrzygnięte”:
- `test_ambiguous_spanish_source_conflict_stays_unresolved`
- `test_full_and_gap_prompts_include_verified_lemma_exceptions`
- `test_known_french_quality_conflicts_remain_unresolved`
- `test_japanese_aru_potential_stays_unresolved_in_source_and_retries`
- `test_english_ambiguous_context_keeps_sense_fields_hidden`
- `test_english_source_conflict_does_not_get_resolved_by_ai`
- `test_full_ai_and_legacy_cache_enforce_english_sense_guard`
- `test_french_dual_auxiliary_reuses_only_matching_single_sense`
- `test_full_french_dual_auxiliary_blocks_ambiguous_and_legacy_sense`
- `test_full_french_unresolved_only_retry_reuses_result_without_ai`
- `test_unresolved_full_inflection_does_not_create_ready_or_shared_entry` (pg)
- `test_known_absence_conflicting_with_source_stays_unresolved`
- `test_polish_go_source_conflict_stays_unresolved`
- `test_polish_potrafic_hides_disputed_participles_and_compound_future`
- `test_polish_invalid_source_participle_remains_unresolved`

Do przejrzenia: testy pt-br `person_alias_conflict` i aspektu pl/ru w tym samym pliku, testy `móc`/`победить`/`pójść` oraz [`test_shared_content.py`](../../../../../../backend/tests/test_shared_content.py) (`clore`/`closais`).

Nowe testy z fałszywym LLM:
1. Konflikt źródeł → jedno wywołanie luk z kandydatami → `arbitrated`, `complete`, brak `unresolved`.
2. Konflikt + zwykłe braki → nadal **jedno** wywołanie.
3. Ponowienie używa poprzedniej decyzji AI przy tych samych kandydatach (zero wywołań), a przy innych pyta ponownie.
4. `null` od AI dla pola spornego → `absent` z pochodzeniem AI.
5. Forma odrzucona walidacją kształtu → jedno natychmiastowe ponowne zapytanie, potem `missing` bez pętli.
6. Imiesłów uprzedni: źródło `imperf` → `absent` z reguły, bez AI; pełne AI z `imperfective` → `absent`; dwuaspektowy → forma AI.
7. pt-br alias i konflikt aspektu pl/ru w pełnym AI → pola wysłane do AI, odpowiedź przyjęta.
8. Prompty: brak `_lemma_quality_guidance`, brak „omit” dla sporu i wieloznaczności, AI wypełnia tabelę pierwszego znaczenia.
9. pg: karta ze sporem osiąga `ready` i tworzy wpis w `lexical_entries`.

Testy powiązania ze znaczeniem i wariantów są w [T-004](./T-004-odmiana-dla-kazdego-znaczenia.md#testy-fałszywy-llm-bez-płatnych-wywołań).

## Kryteria akceptacji

1. W kodzie nie ma list wyjątków dla konkretnych słów ani podpowiedzi promptu dla konkretnych lematów. Zostają tylko dane reguł gramatycznych (`FR_ETRE`, `FR_DUAL`).
2. Żadne pole nie zostaje trwale `unresolved`. Po skutecznej odpowiedzi AI karta osiąga `ready` i trafia do `lexical_entries`.
3. Pole sporne nie powoduje osobnego wywołania, gdy są inne braki. Poprzednia decyzja AI jest używana ponownie, nie ma pętli ponowień.
4. Formy źródła lub reguły, które nie są sporne, nie są generowane od nowa ani nadpisywane. Pochodzenie odróżnia decyzję AI (`arbitrated`). Brak sporu nie oznacza jeszcze, że forma należy do znaczenia karty; to jest T-004.
5. Testy z listy wyżej przechodzą; `python scripts\ci_check.py` z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1` przechodzi.
6. Dokumentacja F-005, T-002 i dziennik decyzji E-006 są zaktualizowane. Krótka próbka rzeczywistego modelu (limit z T-002) pokazuje `ready` dla `freír`, `passer`, `potrafić` i `clore`. Próbka dla `lie` i `hang` należy do T-004.

## Dowody

Kod arbitrażu jest w [`inflection_arbitration.py`](../../../../../../backend/app/lsp/inflection_arbitration.py) i [`enrichment.py`](../../../../../../backend/app/lsp/enrichment.py). Klucz jest w `.env`. Lokalny PostgreSQL to klaster `vocabulario-pg` na porcie 54780; 6 XII 2026 był wyłączony, po starcie test pg odmiany przeszedł (`REQUIRE_PG_TESTS=1`, 1 passed). Próbka pełnego AI, model `gpt-5.6-terra`, źródła wyłączone: `freír`, `potrafić` i `clore` mają `complete` i `closais` zostaje. `lie` rozdziela `lay/lain` i `lied`, `hang` rozdziela `hung` i `hanged`. Pełne `python scripts\ci_check.py` z `REQUIRE_PG_TESTS=1` przeszło po wyrównaniu testów do kontraktu F-006 (1590 passed). Task nie jest `done`: indeks źródeł nadal wyłączony.

# E-006/F-005/T-003 · AI rozstrzyga pola, których nie ustaliły źródła

**Status:** `todo` — analiza gotowa, implementacja nie rozpoczęta · **Feature:** [E-006/F-005](../README.md).

## Decyzja właściciela (6 XII 2026)

Gdy darmowe źródła nie potrafią ustalić formy (brak danych, sprzeczne źródła, forma odrzucona przez walidację), **ostatecznie decyduje AI**. Nie utrzymujemy decyzji dla poszczególnych słów ani pól ukrytych na stałe z powodu opinii poradni (PWN, Larousse itp.). Właściciel nie będzie rozstrzygał pojedynczych słów.

Zmienia to wcześniejszą zasadę z [T-002](./T-002-weryfikacja-jakosci-form.md): „konflikt źródeł nie jest wysyłany do AI i pozostaje nierozstrzygnięty”.

Przykład, dlaczego opinia poradni nie jest blokadą: [Poradnia PWN, „potrafię”](https://sjp.pwn.pl/poradnia/haslo/%3B11101.html) (M. Bańko, 2010) nie uznaje `potrafiąc` ani `potrafiwszy` za błędne. Traktuje `potrafić` jako czasownik w praktyce dwuaspektowy. Pisze, że `potrafiąc` „razi nieporadnością”, a `potrafiwszy` „nie ma w użyciu”, choć obie formy są systemowo poprawne. WSJP podaje aspekt „dokonany lub niedokonany” oraz oba czasy przyszłe: `potrafię` i `będę potrafił`. To uwagi o stylu i frekwencji, nie o poprawności.

## Problem

Obecnie pole z `unresolved` w `inflection.check` blokuje `ready`:
- [`has_required_inflection`](../../../../../../backend/app/lsp/enrichment.py) wymaga `not check.get("unresolved")`;
- takie pole nigdy nie trafia do zapytania AI (filtry `key not in unresolved` w `_fetch_checked_inflection` i `_retry_full_ai_inflection`).

Skutki:
- karta zostaje na `learnable`. Nauka działa (`STUDYABLE_STATUSES`), formy częściowe są widoczne, a Android nie pokazuje nieskończonego kółka ([`CardSectionWaiting.inflection`](../../../../../../android/app/src/main/java/com/vocabulario/app/data/EnrichmentStatus.kt) kręci się tylko bez żadnej odmiany i maksymalnie 3 min);
- karta **nie trafia do `lexical_entries`** ([`_persist_enrichment_result`](../../../../../../backend/app/services/card_jobs.py)), więc każdy kolejny użytkownik płaci za pełne wygenerowanie od nowa;
- `resume_pending_enrichment` wykonuje do `_MAX_SIDE_RETRIES = 3` zbędnych ponowień co 15 min, które z definicji nic nie zmienią.

## Źródła `unresolved` (stan kodu na gałęzi)

Wszystko w [`backend/app/lsp/enrichment.py`](../../../../../../backend/app/lsp/enrichment.py), chyba że zaznaczono inaczej.

| Powód | Gdzie powstaje | Przykład | Kierunek |
|---|---|---|---|
| `larousse_inusite`, `source_disagreement`, `potential_not_useful`, `source_disagreement_or_disuse` | `_known_field_exceptions` (zapisane na sztywno) | `clore` imparfait, `falloir` gérondif, `ある`/`有る`/`在る` potencjalna, `potrafić` imiesłowy przysłówkowe | usunąć; AI decyduje |
| podpowiedzi „omit …” | `_lemma_quality_guidance` w [`prompts.py`](../../../../../../backend/app/lsp/prompts.py) | te same 4 słowa | usunąć, bo nakazują AI pominięcie pola i wtedy nie da się osiągnąć `complete` |
| referencyjny czas przyszły `potrafić` | `_POLISH_REFERENCE_FORMS["potrafić"]` | wymusza `potrafię` zamiast `będę potrafił` | usunąć (WSJP podaje obie formy) |
| `source_disagreement` | `mapped.conflicts` w `_fetch_checked_inflection` | es `freír` subj. `frías`/`frias` | wysłać do AI |
| `source_disagreement` (forma referencyjna) | źródło lub reguła niezgodne z `_POLISH_REFERENCE_FORMS` | `pójść` → `idź` ze źródła | wysłać do AI; odpowiedź i tak musi przejść `_matches_reference_form` |
| `source_disagreement` (znany brak) | `reference_conflicts` = źródło ma formę dla pola z `known_absent` | `победить` 1 os. lp. czasu przyszłego | do decyzji agenta: znany brak wygrywa czy AI decyduje (patrz pytania) |
| `invalid_adverbial_form` | źródło lub reguła z niepoprawnym imiesłowem (pl) | — | wysłać do AI (walidacja `polish_adverbial_form_valid` dalej obowiązuje) |
| `sense_ambiguous_or_unavailable` | `_sense_dependent_fields` przy ≠ 1 znaczeniu karty | en `lie`/`hang`, fr czasowniki z *avoir/être* (`passer`) | AI odmienia według pierwszego (głównego) znaczenia; `_sense_context` → `[:1]`, ten sam kontekst w prompcie i w kontroli gotowości |
| `aspect_conflicts_with_present` | `_guard_full_inflection` (pl/ru: AI podało dokonany + czas teraźniejszy) | — | ponowienie pyta AI o te pola i o aspekt od nowa |
| `person_alias_conflict` | `_normalize_pt_br_person_keys` | pt-br `você`/`ele` z różnymi formami | ponowienie pyta AI o te pola |
| `previous_source_conflict` | ścieżka `SourceUnavailableError` | — | bez zmian (brak wywołania AI przy awarii źródła); pole wróci do AI przy kolejnym przebiegu |

Ponadto `_polish_unverified_ai_anterior` ma wyjątek dla `potrafiwszy` (dopuszcza formę). Po usunięciu referencyjnego czasu przyszłego trzeba sprawdzić, czy ogólna reguła „niedokonany → brak imiesłowu uprzedniego” nie odrzuca `potrafiwszy` w nieskończoność (forma odrzucona → `missing` → AI poda ją znowu → odrzucona).

## Proponowany projekt

1. **Usunąć ukryte na sztywno pola i podpowiedzi** dla `clore`, `falloir`, `ある`, `potrafić` (enrichment + prompts). Zostają osłony, które nie blokują `ready`: `móc` (wyłączenia z WSJP), `pójść` (forma referencyjna), `победить` (znany brak). Agent ocenia, czy one także są sprzeczne z decyzją; to pytanie dla właściciela.
2. **Ścieżka źródłowa (`_fetch_checked_inflection`):**
   - pola `unresolved` trafiają do `requested`;
   - poprzednia odpowiedź AI dla pola spornego jest używana ponownie (`_previous_ai_answers`), aby nie płacić drugi raz;
   - po przyjęciu formy albo `null`/absent przez AI pole znika z `unresolved`/`unresolved_reasons`, a pochodzenie dostaje np. `{"source": "ai", "arbitrated": "<powód>"}`.
3. **Ścieżka pełnego AI (`_retry_full_ai_inflection`):** pola `unresolved` trafiają do `requested`; w `candidate["check"]` usunąć `unresolved_reasons` dla wysłanych pól. W przeciwnym razie `_guard_full_inflection` przywróci zapisane powody (`person_alias_conflict`, `aspect_conflicts_with_present`) i zablokuje odpowiedź AI.
4. **Gotowość:** `has_required_inflection` nadal wymaga pustego `unresolved`; po zmianie zostaje ono puste po skutecznym rozstrzygnięciu. Warunek pochodzenia w `full_ai` (`source == ai`) zostaje bez zmian.
5. **Ograniczenie kosztów:** spór kosztuje jedno dodatkowe wywołanie `generate_lsp_inflection_gaps` na kartę (lub zero, gdy jest poprzednia odpowiedź). Ponowienia pozostają ograniczone przez `_MAX_SIDE_RETRIES`.

### Wstępna, wycofana próba

Szkic punktów 1–3 był wprowadzony w kodzie i wycofany przed testami na prośbę właściciela, więc gałąź zawiera stan sprzed zmian. Elementy szkicu:
- zbiór `source_conflicts = mapped_conflicts - excluded - known_absent` zamiast `reference_conflicts`;
- funkcja wewnętrzna `settle_disputes()` wywoływana po wczytaniu poprzednich odpowiedzi AI i po odpowiedzi na luki;
- filtrowanie `unresolved_reasons` w `candidate`;
- `_sense_context(...)[:1]` i obcięcie `meaning_context` w `fetch_lsp_inflection` dla słów z polami zależnymi od znaczenia.

## Pytania do zbadania i rozstrzygnięcia przed implementacją

1. `победить`: czy znany brak (Gramota) ma wygrywać ze źródłem, czy AI ma decydować? Analogicznie dla wyłączeń `móc` i formy referencyjnej `pójść`. Według decyzji właściciela nie powinno być listy słów, ale te osłony nie blokują `ready`.
2. Wieloznaczność (`lie` = leżeć/kłamać): czy odmiana według pierwszego znaczenia jest akceptowalna? Alternatywa: osobna odmiana dla każdego znaczenia, co wymaga zmian w F-007/Android i jest większym zakresem.
3. Czy AI może zwrócić `null` (forma nie istnieje) dla pola spornego i czy to kończy spór jako `absent`? Proponowane: tak, to też decyzja AI. Wyjątek: pola referencyjne i zależne od znaczenia, gdzie `null` jest już dziś odrzucany.
4. Co, jeśli AI uparcie zwraca formę odrzucaną przez walidację strukturalną (np. `polish_adverbial_form_valid`, imiesłów uprzedni czasowników niedokonanych)? Obecnie wynik to `missing` aż do wyczerpania ponowień. Do oceny: czy po N próbach oznaczyć pole jako `absent` z pochodzeniem `rule`.
5. Pomysł właściciela na później: gdy kolejny użytkownik doda słowo, którego karta została z lukami (np. po awarii AI), wykorzystać istniejącą treść i dopytać AI tylko o brakujące pola zamiast generować całość. Dziś `find_ready_entry` korzysta wyłącznie z `lexical_entries` (karty `ready`). To osobny zakres; agent ocenia koszt i ryzyko dla zasady identycznej treści dla pary języków.

## Testy do zmiany

W [`test_inflection_check.py`](../../../../../../backend/tests/test_inflection_check.py) obecne testy utrwalają starą zasadę i trzeba je odwrócić lub usunąć:
- `test_ambiguous_spanish_source_conflict_stays_unresolved`
- `test_full_and_gap_prompts_include_verified_lemma_exceptions` (przypadki `clore`, `falloir`, `ある`, `potrafić`)
- `test_known_french_quality_conflicts_remain_unresolved`
- `test_japanese_aru_potential_stays_unresolved_in_source_and_retries`
- `test_english_ambiguous_context_keeps_sense_fields_hidden`
- `test_english_source_conflict_does_not_get_resolved_by_ai`
- `test_full_ai_and_legacy_cache_enforce_english_sense_guard` (część niejednoznaczna)
- `test_french_dual_auxiliary_reuses_only_matching_single_sense` (część niejednoznaczna)
- `test_full_french_dual_auxiliary_blocks_ambiguous_and_legacy_sense`
- `test_full_french_unresolved_only_retry_reuses_result_without_ai`
- `test_unresolved_full_inflection_does_not_create_ready_or_shared_entry` (pg)
- `test_known_absence_conflicting_with_source_stays_unresolved`
- `test_polish_go_source_conflict_stays_unresolved`
- `test_polish_potrafic_hides_disputed_participles_and_compound_future`
- `test_polish_invalid_source_participle_remains_unresolved`

Do sprawdzenia także: testy pt-br `person_alias_conflict` (~l. 845, 873) i aspektu (~l. 1247, 2187) w tym samym pliku oraz [`test_shared_content.py`](../../../../../../backend/tests/test_shared_content.py) (`clore`/`closais`).

## Kryteria akceptacji

1. Żadne pole nie zostaje trwale `unresolved` z powodu listy słów albo konfliktu źródeł. Po skutecznej odpowiedzi AI karta osiąga `ready` i trafia do `lexical_entries`.
2. Pole sporne kosztuje najwyżej jedno wywołanie luk na przebieg; poprzednia odpowiedź AI jest używana ponownie; brak pętli ponowień.
3. Formy ze źródła, które nie są sporne, nie są nadpisywane przez AI. Pochodzenie odróżnia rozstrzygnięcie AI (`arbitrated`).
4. Testy z fałszywym LLM dla: konfliktu źródeł, formy referencyjnej, imiesłowu odrzuconego przez walidację, wieloznaczności, aliasu pt-br, sprzecznego aspektu pl/ru oraz karty pg osiągającej `ready` i wpis współdzielony.
5. `python scripts\ci_check.py` z izolowanym PostgreSQL i `REQUIRE_PG_TESTS=1` przechodzi. Dokumentacja F-005, T-002 i dziennik decyzji E-006 są zaktualizowane.

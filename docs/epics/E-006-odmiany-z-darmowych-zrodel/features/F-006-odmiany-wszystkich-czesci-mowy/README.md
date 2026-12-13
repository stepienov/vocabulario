# E-006/F-006 · Odmiany wszystkich części mowy z siatek

**Status:** `in_progress` — backend używa przebiegu F-005 dla siatek nieczasownikowych i rozpoznaje `num`; próby nadal wykazały błędną odmianę zależną od znaczenia pomimo `ready`. Etykiety POS w Androidzie oraz kontrola każdego języka pozostają otwarte · **Epic:** [E-006](../../README.md).

## Problem i rezultat

Dziś aplikacja obsługuje odmianę czasowników, ale nie zapewnia odmian pozostałych części mowy. Nie wszystkie kategorie z siatek mają też własną kanoniczną część mowy w aplikacji ([`pos_normalize.py`](../../../../../backend/app/services/pos_normalize.py)).

Nowe karty otrzymują odmiany wszystkich części mowy opisanych w siatkach [F-002](../F-002-siatki-odmian/README.md), tam gdzie dana odmiana rzeczywiście dotyczy słowa. Formy powstają z darmowych źródeł i w razie potrzeby są uzupełniane przez AI według [F-005](../F-005-kontrola-i-uzupelnianie/README.md).

## Zakres / poza zakresem

**Zakres:**
- wszystkie części mowy z siatek F-002 dla wszystkich 16 kodów językowych;
- rozpoznawanie i obsługa tych części mowy w backendzie, imporcie i Androidzie;
- zapis odmiany we wspólnej treści; zastąpienie tymczasowego `not_applicable` z F-001 tam, gdzie odmiana jest wymagana;
- pełna gotowość dopiero po wymaganej odmianie; `learnable` pozostaje dostępne po znaczeniach i przykładach.

**Poza zakresem:**
- wyświetlanie tabel odmian, które należy do [F-007](../F-007-odmiany-w-androidzie/README.md);
- formy wykraczające poza siatki F-002 oraz formy łączne przyimka z rodzajnikiem jako osobne karty;
- migracja lub uzupełnianie obecnych kart testowych, zgodnie z [decyzją o resecie](../../README.md#decyzje).

## Task

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-006/T-001 | [Odmiany na kartach](./tasks/T-001-odmiany-na-kartach.md) | `in_progress` — backend; Android i próbka: nie `done` |

## Kryteria akceptacji

1. Dla każdej części mowy i języka z wymaganymi formami przykładowe nowe karty przechodzą kontrolę F-005; słowa bez odmiany i wyjątki nie dostają wymyślonych form.
2. Wszystkie części mowy z siatek są rozpoznawane przez backend, import i Android; nowe teksty interfejsu przechodzą kontrolę wszystkich 17 lokalizacji.
3. Ręczna kontrola próbki każdego języka i objętej części mowy nie wykazuje błędnych form; wynik jest zapisany jako dowód.
4. Gotowe treści są wspólne dla tej samej tożsamości i pary języków. Etap `learnable` nie czeka na odmianę, a pełna gotowość wymaga jej, gdy jest stosowna, oraz pozostałych treści.
5. Istniejące odmiany czasowników nie znikają; tymczasowe `not_applicable` dla rzeczowników i przymiotników nie blokuje ich nowej odmiany.

## Zależności

- Siatki [F-002](../F-002-siatki-odmian/README.md) i kompletny przebieg [F-005](../F-005-kontrola-i-uzupelnianie/README.md), łącznie z kontraktem odmiany według znaczeń [F-005/T-004](../F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md). F-006 go używa, nie wymyśla drugiego.
- Widok na karcie należy do F-007; atrybucja źródeł do F-008 przed wydaniem.

## Otwarte decyzje

- Stopniowanie przysłówków z siatek F-002 jest objęte tym feature'em na równi z innymi częściami mowy; formy wykraczające poza siatki F-002 wymagają osobnej decyzji produktu.
- Szczegółowy sposób rozpoznawania brakujących części mowy i zgodności klientów powstaje w T-001 przed implementacją.

## Dowody ukończenia

Nieukończone. Backend: ścieżka slotów woła F-005, a `normalize_pos_bucket("num"|"numeral"|"liczebnik")` zwraca `num`. Testy fałszywego LLM: rzeczownik es i arabskie `3du_m`/`3du_f` w [`test_inflection_check.py`](../../../../../backend/tests/test_inflection_check.py). Stary kontrakt F-001, w którym rzeczownik i przymiotnik nie wymagały odmiany, jest odwrócony w testach pipeline i współdzielonej treści. Rzeczywiste próby ujawniły także po poprawkach błędne formy `Band` i `колено` mimo `ready`: zob. [F-005/T-004](../F-005-kontrola-i-uzupelnianie/tasks/T-004-odmiana-dla-kazdego-znaczenia.md). Etykiety `pos_num` w 17 lokalizacjach i [LocalizedPos.kt](../../../../../android/app/src/main/java/com/vocabulario/app/ui/card/LocalizedPos.kt) celowo nietknięte — widok należy do wspólnej sesji F-007. Ręczna próbka każdego języka i części mowy: `verification_required`. Źródła produkcji wyłączone.

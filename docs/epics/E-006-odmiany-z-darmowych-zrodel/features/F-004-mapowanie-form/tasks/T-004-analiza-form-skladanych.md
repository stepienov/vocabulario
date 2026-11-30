# E-006/F-004/T-004 · Analiza form składanych regułą

**Status:** `verification_required` — analiza gotowa ([raport](../../../sources/formy-skladane-2026-11-30.md)); kryteria 1–4 spełnione, kryterium 5 czeka na zatwierdzenie zakresu T-005 przez właściciela · **Priorytet:** przed weryfikacją kosztów F-005 · **Feature:** [E-006/F-004](../README.md).

## Cel

Ustalić dla każdego języka z wybranym źródłem, które brakujące pola odmiany backend może utworzyć sam z form w indeksie i ze stałych reguł. Rozstrzygnąć to przed implementacją w [T-005](./T-005-formy-skladane-z-walidacja.md). Celem jest ograniczenie pól wysyłanych do AI przez `inflection_gaps`.

## Punkt wyjścia

- **Smoke test** [T-003/B7](./T-003-indeks-na-stagingu-railway.md#dowody): AI generuje 27–80% pól czasownika, a `inflection_gaps` stanowi 16–54% kosztu karty.
- **Siatki F-002:** sloty w manifestach `backend/app/lsp/<kod>/manifest.yaml` mają `kind: synthetic` albo `kind: construction`.
- **Obecne reguły:** T-002 tworzy regułą tylko angielskie formy złożone z jawnie potwierdzoną stosowalnością oraz japońskie `te`. Nie wybiera posiłkowego dla FR/DE/IT.
- **Braki to nie tylko konstrukcje.** Przykłady:
  - `pisać`: 32 pola od AI, a polska siatka ma mało slotów `construction`. Część braków to formy proste, np. *pisałem* i *pisałbym*, które T-002 celowo pominął.
  - `gehen`: tylko 8 form ze źródła.
  - Diagnostyka mapowania pokazuje konflikty, np. es `imperativo_afirmativo/tú` i it `…/loro`.

## Zakres

1. **Inwentarz braków.** Dla `es`, `en`, `pl`, `de`, `fr`, `it`, `ja` oraz dla `pt-br` i `pt-pt`, jeśli dostaną źródło:
   - przejść czasowniki z lokalnego pełnego indeksu;
   - ustalić, których pól siatki brakuje po mapowaniu T-002;
   - dla rzeczowników i przymiotników zrobić to samo tylko w zakresie, który obejmuje [F-006](../../F-006-odmiany-wszystkich-czesci-mowy/README.md).
   - **Próbka:**
     - co najmniej 200 częstych czasowników na język;
     - co najmniej 50 rzadkich lub nieregularnych, np. czasowniki defektywne, z podwójnym imiesłowem (*imprimido/impreso*), ze zmienionym rdzeniem;
     - słowa ze smoke testu.
2. **Klasyfikacja każdego brakującego pola** do jednej klasy:
   - **A — konstrukcja z pewną regułą.** Stały posiłkowy plus forma ze źródła, np. es *haber* + participio, pt *ter*, en *will/have/would*.
   - **B — forma prosta wyprowadzalna regułą.** Powstaje z poświadczonej formy i stałej końcówki, np. pl *pisał* + *-em* lub *-bym*, pl przyszły złożony *będę pisać/pisał*, ja formy z `te`.
   - **C — konstrukcja zależna od leksemu.**
     - Posiłkowy *avoir/être*, *avere/essere*, *haben/sein*, zgoda imiesłowu we FR, rozdzielne przedrostki w DE.
     - Ustalić, czy posiłkowy da się wziąć z danych: dopuszczonego źródła, cech w indeksie albo listy czasowników z *être*/*essere*/*sein*.
     - Jeśli się nie da, opisać wąskie pytanie do AI o sam posiłkowy, ze zbiorem dozwolonych odpowiedzi.
   - **D — błąd lub luka mapowania.** Forma jest w źródle, ale mapper ją odrzucił: konflikt, nieznany tag, wariant.
     - Ocenić, czy można ją bezpiecznie odzyskać.
     - Przykład: es `vos` kontra `tú` w trybie rozkazującym. Wynik musi być zgodny z wariantem, który wybiera siatka.
   - **E — wymaga AI.** Formy nieregularne bez danych wejściowych, formy zależne od znaczenia, brak źródła dla języka.
3. **Reguły.** Dla klas A–D zapisać każdą regułę jako specyfikację:
   - **identyfikator i wejście:** np. `es.compound_perfect` z wejściem `participio` + paradygmat *haber*;
   - **wynik:** klucze slotów;
   - **warunki odmowy:** brak wejścia, więcej niż jedna forma wejściowa, wariant regionalny, defektywność;
   - **przykłady:** regularny, nieregularny, rzadki i odmowa.
   - **Paradygmaty posiłkowych:**
     - Formy posiłkowych pochodzą ze źródła, a nie z wpisanych na sztywno tabel.
     - Wyjątek: jawna, przejrzana stała tabela z uzasadnieniem w tym tasku. Paradygmaty *haber/have/być* są zamknięte i krótkie.
4. **Źródła danych o posiłkowych.** Każde nowe źródło, np. lista posiłkowych z Wiktionary, przechodzi wstępną kwalifikację na zasadach [F-003/T-004](../../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md), zanim trafi do T-005. Niejasne prawa albo opłaty oznaczają klasę C z pytaniem do AI, a nie integrację źródła.
5. **Szacunek zysku.** Dla każdego języka podać:
   - udział pól A, B, C, D i E w próbce;
   - przewidywaną liczbę pól wysyłanych do AI po T-005 wobec obecnej, przeliczoną na koszt `inflection_gaps` ze smoke testu.
6. **Wynik taska:**
   - dokument w `sources/` z datą, zawierający inwentarz, klasyfikację, reguły i szacunek;
   - zatwierdzony zakres T-005: lista reguł i języków do wdrożenia w pierwszej kolejności.
   - Skrypty pomocnicze i surowe raporty trzymać w `.local/`.

**Poza zakresem:**
- zmiany w kodzie produkcyjnym, które robi T-005;
- nowe źródła bez kwalifikacji;
- języki bez wybranego źródła form: `ar`, `hi`, `ko`, `ru`, `tr`, `vi`, `zh`;
- przegląd jakości form AI, który należy do weryfikacji F-005.

## Kryteria akceptacji

1. Dla każdego języka z wybranym źródłem jest tabela pól siatki czasownika z klasą A–E i przykładem. Pola rzeczowników i przymiotników są opisane w zakresie F-006.
2. Każda reguła A–D ma identyfikator, wejście, wynik, warunki odmowy i co najmniej 4 przykłady: regularny, nieregularny, rzadki i odmowę. Przykłady pochodzą z indeksu albo są ręcznie sprawdzone.
3. Dla klasy C jest decyzja: posiłkowy z danych (podane źródło i jego kwalifikacja) albo wąskie pytanie do AI. Dla każdego języka jest lista znanych wyjątków.
4. Szacunek zysku dla każdego języka powstał na próbce z punktu 1 zakresu, nie na samych słowach ze smoke testu.
5. Zakres T-005 jest wpisany do T-005 i zatwierdzony przez właściciela.

## Zależności

- Indeks i mapper [T-002](./T-002-formy-wszystkich-jezykow.md), dowody [T-003](./T-003-indeks-na-stagingu-railway.md).
- Siatki [F-002](../../F-002-siatki-odmian/README.md); kontrola braków [F-005/T-001](../../F-005-kontrola-i-uzupelnianie/tasks/T-001-sprawdzanie-i-uzupelnianie.md).
- Nie wymaga stagingu ani wywołań OpenAI. Analiza działa na lokalnym pełnym indeksie.

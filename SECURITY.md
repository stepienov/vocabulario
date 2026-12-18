# Bezpieczeństwo

Repozytorium jest publiczne. Podatności i inne błędy istotne dla bezpieczeństwa zgłaszaj **prywatnie**, nigdy jako publiczne issue, komentarz w PR ani dyskusję.

## Jak zgłosić

1. Otwórz [prywatne zgłoszenie podatności](https://github.com/stepienov/vocabulario/security/advisories/new) (zakładka **Security** → **Report a vulnerability**).
2. Opisz, czego dotyczy błąd, jak go odtworzyć i jaki może mieć skutek. Nie dołączaj prawdziwych danych osobowych, haseł, tokenów ani zawartości cudzych kont.
3. Dalsza rozmowa i poprawka toczą się w tym advisory.

Jeśli nie wiesz, czy błąd dotyczy bezpieczeństwa, zgłoś go prywatnie. Publiczne issue zawsze można założyć później.

## Co jest istotne dla bezpieczeństwa

Między innymi: logowanie, tokeny i sesje, zakładanie i usuwanie kont, dostęp do cudzych danych, ujawnienie danych osobowych albo sekretów, publiczna strona (`backend/app/public_web/`), panel administratora (`backend/app/admin_ui/`) oraz obejście limitów kosztów AI.

## Zakres

Obsługujemy tylko bieżącą wersję backendu wdrożoną na `vocabulario.io` i najnowszą wersję aplikacji Android udostępnioną testerom. Starsze buildy nie dostają poprawek; poprawka trafia do następnej wersji.

## Zasady testowania

- Testuj na własnym koncie albo na lokalnym backendzie ([README](README.md#szybki-start-lokalnie)), nie na kontach innych osób.
- Nie przeciążaj produkcji, nie wysyłaj spamu i nie próbuj trwale niszczyć danych.
- Zatrzymaj się, gdy zobaczysz cudze dane, i opisz to w zgłoszeniu bez ich kopiowania.

## Co dzieje się po zgłoszeniu

Opiekun ocenia zgłoszenie w advisory i decyduje o wadze błędu:

- **Błąd możliwy do wykorzystania we wdrożonej wersji:** poprawka powstaje i przechodzi review w tymczasowym prywatnym forku advisory. Advisory jest publikowane dopiero po wdrożeniu poprawionej wersji.
- **Błąd ukryty albo o niskim ryzyku** (niemożliwy do wykorzystania we wdrożonej konfiguracji): poprawka idzie zwykłym PR z neutralnym opisem, a advisory jest zamykane z linkiem do tego PR.

Zwykłe błędy, które nie dotyczą bezpieczeństwa, zgłaszaj jako [GitHub issue z szablonu błędu](https://github.com/stepienov/vocabulario/issues/new?template=bug.yml). Droga błędu w repozytorium jest opisana w [zasady.md](docs/epics/zasady.md#błędy).

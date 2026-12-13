# E-006/F-008 · Atrybucja darmowych źródeł w aplikacji

**Status:** `ready` · **Epic:** [E-006](../../README.md).

## Problem

Źródła i narzędzia mogą wymagać atrybucji, udostępniania danych pochodnych na określonych warunkach lub innych działań. Wstępna analiza dopuszczalności i kosztów odbywa się **przed integracją** w [F-003/T-004](../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md). F-008 realizuje i weryfikuje ustalone obowiązki przed wydaniem; nie jest pierwszym sprawdzeniem praw do już zaimplementowanych źródeł.

## Rezultat

- Aplikacja ma stały ekran „Źródła danych” z nazwami źródeł, licencjami i linkami.
- W backendzie jest rejestr źródeł i ich wersji.
- Wykorzystanie każdego źródła spełnia potwierdzone warunki jego licencji.

## Zakres / poza zakresem

**Zakres:**
- realizacja obowiązków ustalonych dla konkretnych danych, w tym CC BY-SA i ewentualnych dodatkowych warunków;
- ponowna kwalifikacja w F-003/T-004, jeśli zmienia się źródło, wersja lub sposób użycia; istotne niejasności wyjaśnia się przed integracją, konsultacją albo wyłączeniem źródła;
- ekran źródeł w Androidzie (17 lokalizacji);
- ewentualna informacja w dokumentach prawnych;
- informacje o licencjach narzędzi.

**Poza zakresem:**
- zmiany regulaminu niezwiązane ze źródłami.

## Task

| Pełne ID | Rezultat | Status |
|---|---|---|
| E-006/F-008/T-001 | [Licencje i informacje o źródłach](./tasks/T-001-licencje-i-zrodla.md) | `ready` |

## Kryteria akceptacji

1. Każde źródło i narzędzie użyte w [F-004](../F-004-mapowanie-form/README.md) ma wpis w rejestrze: nazwa, licencja, link, wersja danych.
2. Ekran „Źródła danych” jest dostępny w aplikacji. Zrzut ekranu jest dowodem.
3. Rejestr zawiera wynik wstępnej kwalifikacji i dowody spełnienia obowiązków. Jeśli konkretna kwestia wymagała konsultacji, zapisano jej niepoufny wynik; standardowa otwarta licencja nie wymaga automatycznie odrębnej opinii prawnika.
4. Jeśli zmieniają się opublikowane teksty prawne, mają one nowy identyfikator wersji zgodnie z [`legal_docs.py`](../../../../../backend/app/services/legal_docs.py).

## Zależności

- Warunek rozpoczęcia: lista źródeł i obowiązków z [F-003/T-004](../F-003-darmowe-zrodla/tasks/T-004-wstepna-kwalifikacja-prawna.md).
- Warunek wydania: wydanie z danymi ze źródeł nie może się ukazać przed tym featurem.

## Otwarte decyzje

**Wyjaśnienia prawne.** Jeśli analiza konkretnego źródła pozostawia istotną niejasność, właściciel może uzyskać wyjaśnienie lub konsultację przed integracją tego źródła; alternatywą jest jego pominięcie. F-008 nie odracza tej decyzji. Niespełnione ustalone obowiązki blokują wydanie danych.

## Dowody ukończenia

Brak.

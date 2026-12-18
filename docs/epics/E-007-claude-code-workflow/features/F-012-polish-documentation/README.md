# E-007/F-012 · Jeden język dokumentacji: polski

**Status:** `in_progress` · **Epic:** [E-007](../../README.md) · **Decyzja:** D-019 · **Kolejność:** etapy 1–2 przed [F-001](../F-001-repository-foundation/README.md), etap 3 razem z [F-009](../F-009-repository-cleanup/README.md) etap 3

## Problem

Repozytorium nie ma ustalonego języka dokumentacji. Większość dokumentów jest po polsku, ale E-007 został celowo napisany po angielsku, a kilka innych plików również. Nikt dotąd nie badał spójności językowej: audyt z 13 grudnia 2026 sprawdzał treść i zgodność z kodem, nie język. Skutki:

- właściciel czyta i zatwierdza część specyfikacji w języku, którym nie pracuje na co dzień;
- te same pojęcia mają w różnych dokumentach różne nazwy (np. „feature”, „funkcja”, „cecha”; „review”, „przegląd”);
- agent dostaje mieszany kontekst i powiela niespójność w nowych dokumentach, a `CLAUDE.md` z F-001 nie ma ustalonego języka.

## Rezultat

Każdy utrzymywany dokument w repozytorium jest po polsku, z tą samą terminologią. Słownik terminów mówi, co tłumaczymy, a co zostaje w oryginale. Kontrola w `ci_check.py` zatrzymuje nowy dokument w innym języku, a `CLAUDE.md`, skille i subagenci od początku powstają po polsku.

## Stan na 13 grudnia 2026

Inwentaryzacja plików Markdown śledzonych w Git (126 plików, około 13 000 linii). Język oceniony heurystycznie po słowach funkcyjnych, bez bloków kodu, a następnie poprawiony ręcznie: heurystyka zaliczała hiszpańskie teksty prawne do polskich. Wynik każdego pliku do potwierdzenia przy tłumaczeniu.

| Obszar | Po polsku | Po angielsku |
|---|---|---|
| Pliki główne, `docs/README.md`, `docs/setup/`, `docs/testing/`, `docs/archive/`, `scripts/README.md` | 13 plików | — |
| `docs/epics/` poza E-007 (E-001–E-006, `zasady.md`, `migracja.md`, rejestr) | 81 plików, ~9 300 linii | — |
| `docs/epics/E-007-claude-code-workflow/` | — | 16 plików, ~1 240 linii |
| `docs/reference/` poza tekstami prawnymi | 5 plików | — |
| `.github/copilot-instructions.md`, `e2e/README.md` | — | 2 pliki, ~90 linii |
| `docs/reference/dokumenty-prawne/*.{en,es,pl}.md`: wersje językowe tekstów prawnych | poza zakresem | poza zakresem |

Do tłumaczenia jest więc 18 plików (~1 330 linii). 99 plików jest po polsku i wymaga tylko ujednolicenia terminologii. 9 tekstów prawnych (po 3 w języku angielskim, hiszpańskim i polskim) to wersje dla użytkowników, nie dokumentacja projektu, i F-012 ich nie zmienia.

## Zakres

### Co jest po polsku

- Wszystkie utrzymywane dokumenty Markdown: pliki główne (`README.md`, `CONTRIBUTING.md`), `docs/` w całości, README w `scripts/` i `e2e/`.
- Kontekst AI: `CLAUDE.md`, `.claude/rules/`, skille i opisy subagentów z [F-001](../F-001-repository-foundation/README.md), [F-003](../F-003-project-skills/README.md) i [F-004](../F-004-specialised-subagents/README.md), przewodnik z [F-008](../F-008-adoption-and-measurement/README.md) oraz plik instrukcji Copilota.
- Szablony: PR, issue i nagłówki dokumentów epików.
- Nowe i zmieniane komentarze oraz docstringi w kodzie. Istniejących komentarzy angielskich nie tłumaczymy masowo; zmieniamy je przy edycji danego miejsca.
- Opisy commitów i PR-ów: temat po typie i zakresie conventional commits, np. `fix(E-007/F-009): usuń tryb persist_words`, oraz treść opisu PR i komentarze review (także Claude w CI i subagenci).
- Datowane źródła w `sources/` (audyt, baseline, mapa możliwości, referencje): tłumaczenie bez zmiany treści, dat i ustaleń; dopisek, że to tłumaczenie z dnia wykonania.

### Co zostaje w oryginale

- Kod: identyfikatory, nazwy plików i katalogów, klucze konfiguracji, nazwy zmiennych środowiskowych. Także pliki generowane, cytaty ze specyfikacji zewnętrznych oraz komunikaty trafiające do logów i API, jeśli dziś są po angielsku.
- Tokeny formalne: statusy (`draft`, `ready`, `in_progress`, …), prefiksy ID (`E-`, `F-`, `T-`, `D-`), typy conventional commits (`fix`, `docs`, `feat`, …).
- Nazwy własne produktów i usług (Claude Code, GitHub Actions, Railway, Google Play) oraz cytaty z dokumentacji zewnętrznej.
- Wszystkie wersje językowe tekstów prawnych w `docs/reference/dokumenty-prawne/` (`*.en.md`, `*.es.md`, `*.pl.md`): to teksty dla użytkowników, nie dokumentacja projektu; nie tłumaczymy ich ani nie ujednolicamy ich terminologii.
- Historia: dawne commity i opisy PR-ów zostają w języku, w którym powstały.
- Teksty interfejsu aplikacji: mają własną lokalizację (17 plików zasobów).

## Etapy

Każdy etap to jeden mały PR. Tłumaczenie nie zmienia znaczenia: decyzje, kryteria akceptacji, liczby i linki pozostają takie same.

| Etap | Zakres | Rozmiar |
|---|---|---|
| 1 · Zasady i słownik | W [PR #25](https://github.com/stepienov/vocabulario/pull/25), razem z kontrolą języka; 14 dokumentów czekających na etap 2 jest na liście `PENDING_TRANSLATION` w `scripts/check_docs.py`, a kontrola wymaga usunięcia z niej pliku po przetłumaczeniu. Reguła językowa w [zasady.md](../../../zasady.md) i `CONTRIBUTING.md` (dokumenty, komentarze w kodzie, commity i PR-y); słownik terminów w `docs/reference/` (termin polski, oryginał, kiedy zostaje w oryginale). Kontrola w `ci_check.py` zgłaszająca utrzymywany dokument Markdown w innym języku, z listą wyjątków z sekcji „Co zostaje w oryginale”: rozszerza skrypt kontroli dokumentów z F-009 etap 1 (PR 1b), nie tworzy drugiego, więc wchodzi po jego scaleniu; reguła i słownik mogą wejść wcześniej osobnym PR | S |
| 2 · Tłumaczenie E-007 i plików angielskich | Podzielony na trzy PR-y. **2a** w [PR #28](https://github.com/stepienov/vocabulario/pull/28): README epica i F-001–F-005; kotwice przetłumaczonych nagłówków poprawione także w F-008, F-010 i `docs/setup/wydanie-android.md`. **2b** w [PR #29](https://github.com/stepienov/vocabulario/pull/29): F-006–F-011, `e2e/README.md` i `.github/copilot-instructions.md` z dopisaną instrukcją „Komentarze review pisz po polsku”; kotwice nagłówków F-009 i F-010 poprawione w README epica i w audycie; lista `PENDING_TRANSLATION` jest pusta. **2c** w [PR #30](https://github.com/stepienov/vocabulario/pull/30): cztery pliki w `sources/` E-007 (audyt, punkt wyjścia, mapa możliwości, materiały), każdy z dopiskiem o dacie tłumaczenia; etap 2 jest zakończony. Zakres całości: 16 angielskich dokumentów E-007, `e2e/README.md`, `.github/copilot-instructions.md`, w tym wprost dopisana instrukcja „Komentarze review pisz po polsku” (samo tłumaczenie pliku nie zmienia języka odpowiedzi Copilota); po scaleniu otwartych PR-ów etapów 1–2 F-009, żeby uniknąć konfliktów w README F-009 i w audycie | M |
| 3 · Ujednolicenie terminologii | Przegląd 99 dokumentów polskich pod kątem słownika, wykonywany razem z [F-009](../F-009-repository-cleanup/README.md) etap 3 (nagłówki, statusy, szablony), żeby każdy plik był zmieniany raz; zmiany mechaniczne przez `/batch` | M |

## Poza zakresem

- Zmiana języka kodu, identyfikatorów i nazw plików.
- Tłumaczenie tekstów interfejsu i dokumentów prawnych.
- Przepisywanie historii Git ani dawnych opisów PR-ów i commitów.
- Zmiany treści dokumentów przy okazji tłumaczenia. Błąd znaleziony podczas tłumaczenia zapisujemy jako uwagę dla właściwego feature'a, nie poprawiamy po cichu.

## Kryteria akceptacji

1. Kontrola językowa w `ci_check.py` przechodzi na `main`. Ocenia tylko utrzymywane dokumenty (ta sama lista co w kryterium 6 [F-009](../F-009-repository-cleanup/README.md)) i pomija bloki kodu, kod w linii oraz cytaty (`>`). Przypadki testowe: dokument po angielsku i po hiszpańsku jest zgłaszany; teksty prawne z listy wyjątków nie są; polski dokument z dużą ilością kodu, identyfikatorów i angielskich terminów nie jest zgłaszany.
2. Poza wyjątkami z sekcji „Co zostaje w oryginale” żaden utrzymywany dokument nie jest w innym języku niż polski; wynik sprawdzenia jest zapisany w opisie PR etapu 2.
3. Słownik terminów istnieje i jest linkowany z `zasady.md`; ręczna próbka 30 wystąpień kluczowych terminów w różnych epikach używa nazw ze słownika.
4. Przetłumaczone dokumenty zachowują wszystkie linki i kotwice (kontrola linków z F-009 etap 1 przechodzi), a liczba decyzji, kryteriów akceptacji i wierszy tabel w każdym pliku jest taka sama jak przed tłumaczeniem.
5. `CLAUDE.md` z F-001 powstaje po polsku.
6. Reguła D-019 dla komentarzy w kodzie, commitów, PR-ów i review jest zapisana w `CONTRIBUTING.md` i w `CLAUDE.md`, szablon PR z [F-005](../F-005-delivery-workflow/README.md) jest po polsku, a instrukcje review dla Copilota i dla Claude w CI zawierają wprost polecenie pisania komentarzy po polsku. W pierwszym PR po etapie 2 przegląd Copilota jest po polsku; przegląd Claude w CI sprawdzamy w pierwszym PR po wdrożeniu F-005.

## Weryfikacja

Każdy PR zapisuje uruchomione kontrole i ich wynik. Przy etapie 2 recenzja porównuje strukturę każdego pliku przed i po tłumaczeniu (nagłówki, tabele, listy decyzji i kryteriów).

## Decyzje

| Decyzja | Uzasadnienie |
|---|---|
| Po polsku jest wszystko, co czyta człowiek: dokumenty, kontekst AI, komentarze w kodzie, opisy commitów i PR-ów, komentarze review. W oryginale zostaje wszystko, co czyta maszyna lub narzędzie: identyfikatory, tokeny formalne, nazwy produktów (D-019) | Jedna prosta reguła bez przypadków granicznych; właściciel czyta i zatwierdza wszystko w swoim języku, a agentom język nie robi różnicy |
| Decyzję otwieramy ponownie, gdy dołączy drugi stały współtwórca (jak D-018) | Angielski w kodzie jest standardem zespołów międzynarodowych; przy jednym opiekunie nie daje korzyści |

Szablon PR i instrukcja review Claude w CI z [F-005](../F-005-delivery-workflow/README.md) oraz `CLAUDE.md` z [F-001](../F-001-repository-foundation/README.md) stosują tę regułę. Język dokumentów sprawdza automatyczna kontrola z etapu 1. Język commitów i komentarzy w kodzie pilnowany jest konwencją i przeglądem, bez automatycznej kontroli: krótki temat commita czy komentarz nie daje wiarygodnego wykrycia języka; powtarzające się odstępstwa zgłasza steward z [F-010](../F-010-repository-steward/README.md).

## Zależności

- **Start:** reguła i słownik z etapu 1: brak zależności. Kontrola językowa z etapu 1: po scaleniu F-009 etap 1 (PR 1b z kontrolą linków i struktury dokumentów w `ci_check.py`), bo rozszerza ten skrypt.
- **Integracja:** etap 2 po scaleniu PR-ów F-009 etapów 1–2, które zmieniają README F-009 i audyt.
- **Następnie:** [F-001](../F-001-repository-foundation/README.md) pisze `CLAUDE.md` po polsku, po etapach 1–2; etap 3 łączy się z F-009 etap 3.

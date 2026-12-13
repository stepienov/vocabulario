# E-007/F-012 · Jeden język dokumentacji: polski

**Status:** `draft` · **Epic:** [E-007](../../README.md) · **Decyzja:** D-019 · **Kolejność:** etapy 1–2 przed [F-001](../F-001-repository-foundation/README.md), etap 3 razem z [F-009](../F-009-repository-cleanup/README.md) etap 3

## Problem

Repozytorium nie ma ustalonego języka dokumentacji. Większość dokumentów jest po polsku, ale E-007 został celowo napisany po angielsku, a kilka innych plików również. Nikt dotąd nie badał spójności językowej: audyt z 13 grudnia 2026 sprawdzał treść i zgodność z kodem, nie język. Skutki:

- właściciel czyta i zatwierdza część specyfikacji w języku, którym nie pracuje na co dzień;
- te same pojęcia mają w różnych dokumentach różne nazwy (np. „feature”, „funkcja”, „cecha”; „review”, „przegląd”);
- agent dostaje mieszany kontekst i powiela niespójność w nowych dokumentach, a `CLAUDE.md` z F-001 nie ma ustalonego języka.

## Rezultat

Każdy utrzymywany dokument w repozytorium jest po polsku, z tą samą terminologią. Słownik terminów mówi, co tłumaczymy, a co zostaje w oryginale. Kontrola w `ci_check.py` zatrzymuje nowy dokument w innym języku, a `CLAUDE.md`, skille i subagenci od początku powstają po polsku.

## Stan na 13 grudnia 2026

Inwentaryzacja plików Markdown śledzonych w Git (126 plików, około 13 000 linii). Język oceniony heurystycznie po słowach funkcyjnych, bez bloków kodu; wynik każdego pliku do potwierdzenia przy tłumaczeniu.

| Obszar | Po polsku | Po angielsku |
|---|---|---|
| Pliki główne, `docs/README.md`, `docs/setup/`, `docs/testing/`, `docs/archive/`, `scripts/README.md` | 13 plików | — |
| `docs/epics/` poza E-007 (E-001–E-006, `zasady.md`, `migracja.md`, rejestr) | 81 plików, ~9 300 linii | — |
| `docs/epics/E-007-claude-code-workflow/` | — | 16 plików, ~1 240 linii |
| `docs/reference/` | 11 plików | 3 pliki: angielskie wersje dokumentów prawnych (`*.en.md`) |
| `.github/copilot-instructions.md`, `e2e/README.md` | — | 2 pliki, ~90 linii |

Do tłumaczenia jest więc 18 plików (~1 330 linii). Pozostałe 105 plików jest po polsku i wymaga tylko ujednolicenia terminologii.

## Zakres

### Co jest po polsku

- Wszystkie utrzymywane dokumenty Markdown: pliki główne (`README.md`, `CONTRIBUTING.md`), `docs/` w całości, README w `scripts/` i `e2e/`.
- Kontekst AI: `CLAUDE.md`, `.claude/rules/`, skille i opisy subagentów z [F-001](../F-001-repository-foundation/README.md), [F-003](../F-003-project-skills/README.md) i [F-004](../F-004-specialised-subagents/README.md), przewodnik z [F-008](../F-008-adoption-and-measurement/README.md) oraz plik instrukcji Copilota.
- Szablony: PR, issue i nagłówki dokumentów epików.
- Datowane źródła w `sources/` (audyt, baseline, mapa możliwości, referencje): tłumaczenie bez zmiany treści, dat i ustaleń; dopisek, że to tłumaczenie z dnia wykonania.

### Co zostaje w oryginale

- Kod: identyfikatory, nazwy plików i katalogów, klucze konfiguracji, nazwy zmiennych środowiskowych.
- Tokeny formalne: statusy (`draft`, `ready`, `in_progress`, …), prefiksy ID (`E-`, `F-`, `T-`, `D-`), typy conventional commits (`fix`, `docs`, `feat`, …).
- Nazwy własne produktów i usług (Claude Code, GitHub Actions, Railway, Google Play) oraz cytaty z dokumentacji zewnętrznej.
- Angielskie wersje dokumentów prawnych w `docs/reference/dokumenty-prawne/*.en.md`: to celowe wersje językowe dla użytkowników, nie dokumentacja projektu.
- Teksty interfejsu aplikacji: mają własną lokalizację (17 plików zasobów).

## Etapy

Każdy etap to jeden mały PR. Tłumaczenie nie zmienia znaczenia: decyzje, kryteria akceptacji, liczby i linki pozostają takie same.

| Etap | Zakres | Rozmiar |
|---|---|---|
| 1 · Zasady i słownik | Reguła językowa w [zasady.md](../../../zasady.md) i `CONTRIBUTING.md`; słownik terminów w `docs/reference/` (termin polski, oryginał, kiedy zostaje w oryginale); kontrola w `ci_check.py` zgłaszająca utrzymywany dokument Markdown w innym języku, z listą wyjątków z sekcji „Co zostaje w oryginale” | S |
| 2 · Tłumaczenie E-007 i plików angielskich | Wszystkie 16 dokumentów E-007, `e2e/README.md`, `.github/copilot-instructions.md`; po scaleniu otwartych PR-ów etapów 1–2 F-009, żeby uniknąć konfliktów w README F-009 i w audycie | M |
| 3 · Ujednolicenie terminologii | Przegląd 105 dokumentów polskich pod kątem słownika, wykonywany razem z [F-009](../F-009-repository-cleanup/README.md) etap 3 (nagłówki, statusy, szablony), żeby każdy plik był zmieniany raz; zmiany mechaniczne przez `/batch` | M |

## Poza zakresem

- Zmiana języka kodu, identyfikatorów i nazw plików.
- Tłumaczenie tekstów interfejsu i dokumentów prawnych.
- Przepisywanie historii Git ani dawnych opisów PR-ów i commitów.
- Zmiany treści dokumentów przy okazji tłumaczenia. Błąd znaleziony podczas tłumaczenia zapisujemy jako uwagę dla właściwego feature'a, nie poprawiamy po cichu.

## Kryteria akceptacji

1. Kontrola językowa w `ci_check.py` przechodzi na `main`, a dokument Markdown dodany po angielsku w testowym przypadku jest zgłaszany.
2. Poza wyjątkami z sekcji „Co zostaje w oryginale” żaden utrzymywany dokument nie jest w innym języku niż polski; wynik sprawdzenia jest zapisany w opisie PR etapu 2.
3. Słownik terminów istnieje i jest linkowany z `zasady.md`; ręczna próbka 30 wystąpień kluczowych terminów w różnych epikach używa nazw ze słownika.
4. Przetłumaczone dokumenty zachowują wszystkie linki i kotwice (kontrola linków z F-009 etap 1 przechodzi), a liczba decyzji, kryteriów akceptacji i wierszy tabel w każdym pliku jest taka sama jak przed tłumaczeniem.
5. `CLAUDE.md` z F-001 powstaje po polsku.

## Weryfikacja

Każdy PR zapisuje uruchomione kontrole i ich wynik. Przy etapie 2 recenzja porównuje strukturę każdego pliku przed i po tłumaczeniu (nagłówki, tabele, listy decyzji i kryteriów).

## Otwarte decyzje

| Pytanie | Właściciel | Blokuje |
|---|---|---|
| Język nowych komentarzy i docstringów w kodzie (dziś mieszany, z przewagą polskiego w części modułów) | Właściciel produktu | Etap 1 (reguła w `CONTRIBUTING.md`), nie blokuje etapów 2–3 |
| Język opisów commitów i PR-ów poza typem conventional commits | Właściciel produktu | Etap 1 i szablon PR z [F-005](../F-005-delivery-workflow/README.md) |

## Zależności

- **Start:** brak dla etapu 1.
- **Integracja:** etap 2 po scaleniu PR-ów F-009 etapów 1–2, które zmieniają README F-009 i audyt; kontrola językowa korzysta ze skryptu kontroli dokumentów z F-009 etap 1.
- **Następnie:** [F-001](../F-001-repository-foundation/README.md) pisze `CLAUDE.md` po polsku, po etapach 1–2; etap 3 łączy się z F-009 etap 3.

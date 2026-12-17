# E-007/F-011 · Workflowy wieloagentowe

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Część pracy w tym repozytorium jest za szeroka na jedną sesję i zbyt uporządkowana, żeby za każdym razem improwizować. [Audyt repozytorium z 13 grudnia 2026](../../sources/repository-audit-2026-12-13.md) wymagał pięciu równoległych recenzentów i weryfikacji; był orkiestrowany ręcznie i nie da się go powtórzyć identycznie. Prace nad E-006 obejmują 16 języków z tymi samymi kontrolami dla każdego języka. Duże mechaniczne zmiany (np. ujednolicenie nagłówków w 92 dokumentach epików) łatwo psują się, gdy są robione plik po pliku w jednym kontekście.

## Rezultat

Powtarzalne procesy wieloagentowe są zapisane w repozytorium jako workflowy Claude Code, z jasną zasadą, kiedy używać workflow, `/batch`, subagenta albo zwykłej sesji.

## Proponowane workflowy

| Workflow | Rozdzielenie pracy | Wynik | Kto używa |
|---|---|---|---|
| `repo-audit` | Jeden recenzent na obszar (prywatność, ogólna dokumentacja, dokumentacja epików, backend, Android/skrypty/CI), potem weryfikacja każdego ustalenia | Datowany raport audytu w formacie audytu z 13 grudnia | Comiesięczne pogłębione uruchomienie z [F-010](../F-010-repository-steward/README.md) w lokalnej sesji właściciela (ustalenia dotyczące bezpieczeństwa pozostają prywatne); przed zamknięciem epica |
| `language-audit` | Jeden agent na język dla danej części mowy lub siatki, potem krok scalający | Ustalenia dla każdego języka do review w E-006 | Prace nad jakością w E-006 |
| `pr-deep-review` | Jeden recenzent na zmieniony obszar plus pasujące subagenty z [F-004](../F-004-specialised-subagents/README.md), potem krytyczna weryfikacja | Tabela zweryfikowanych ustaleń dla PR | Duże PR-y przed otwarciem, jako alternatywa dla Ultrareview |

## Kiedy czego używać

| Sytuacja | Narzędzie |
|---|---|
| Jedno konkretne pytanie albo review | Subagent |
| Wiele niezależnych, uporządkowanych kontroli z weryfikacją | Workflow |
| Jedna mechaniczna zmiana w wielu plikach, każda jednostka do osobnego review | `/batch` |
| Zwykła praca nad feature'em | Jedna sesja z pętlą z [F-005](../F-005-delivery-workflow/README.md) |

## Zakres

- Trzy powyższe workflowy w `.claude/workflows/`, każdy z krótkim opisem wejścia, wyniku i kosztu.
- Tabela decyzji w przewodniku po sposobie pracy ([F-008](../F-008-adoption-and-measurement/README.md)).

## Poza zakresem

- Workflowy z prawem zapisu na produkcji albo otwierające PR-y bez review przez człowieka.
- Uruchamianie workflowów według harmonogramu (harmonogram należy do F-010).

## Kryteria akceptacji

1. `repo-audit` odtwarza strukturę audytu z 13 grudnia na aktualnym `main` i weryfikuje każde zgłoszone ustalenie.
2. `language-audit` działa dla co najmniej trzech języków i tworzy jeden scalony raport.
3. Każdy workflow zapisuje w wyniku uruchomienia liczbę agentów i wykorzystanie planu; uruchomienie mieści się w limicie uzgodnionym w F-008.
4. Tabela decyzji jest w przewodniku i jest przywołana w `CLAUDE.md`.

## Weryfikacja

Linki do jednego uruchomienia każdego workflow zapisane w tym README.

## Otwarte decyzje

Brak na etapie `draft`. Limit kosztu jednego uruchomienia jest ustalany razem z miarami w F-008.

## Zależności

- **Start:** [F-004](../F-004-specialised-subagents/README.md) (subagenty używane przez workflowy).
- **Integracja:** [F-010](../F-010-repository-steward/README.md) używa `repo-audit` do comiesięcznego pogłębionego uruchomienia.

# E-007/F-008 · Adopcja, dokumentacja i pomiar

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Sama konfiguracja nie zmienia sposobu pracy. Bez krótkiego przewodnika nowe narzędzia idą w zapomnienie, a bez pomiaru nie da się stwierdzić, czy proces pracy pomaga, czy tylko dodaje ceremonii.

## Rezultat

Sposób pracy jest opisany w jednym miejscu, podlinkowanym z README, a jego efekt jest mierzony przez cztery tygodnie i podsumowany spisaną retrospektywą.

## Rezultaty prac

1. **Przewodnik po sposobie pracy** w `docs/reference/agentic-workflow.md` (po polsku, D-019): pętla z [F-005](../F-005-delivery-workflow/README.md), kiedy używać którego skilla i subagenta, jak zarządzać kontekstem i równoległymi sesjami, czego agentom nigdy nie wolno robić i jak rozbudowywać konfigurację.
2. **Sekcja w README** „Jak rozwijany jest ten projekt” z datą rozpoczęcia (13 grudnia 2026) i linkiem do przewodnika.
3. **Pomiar**: miary sukcesu z [epica](../../README.md#miary-sukcesu) zbierane przez cztery tygodnie z opisów PR, historii CI, raportów stewarda i danych OpenTelemetry z Claude Code (sesje, tokeny, koszt, akceptacja narzędzi) eksportowanych do lokalnego kolektora.
   - Przewodnik zapisuje też zasady doboru modelu i poziomu wysiłku, praktyki pracy z kontekstem (`/clear` między taskami, `/compact` ze wskazanym celem, punkty kontrolne i to, czego `/rewind` nie cofa) oraz tabelę decyzji z [F-011](../F-011-multi-agent-workflows/README.md).
   - Po czterech tygodniach miary mogą zostać opublikowane jako prywatny artefakt z dashboardem.
4. **Retrospektywa** w `sources/retrospective-<date>.md`: co zadziałało, co usunięto, koszt i zmiany w konfiguracji.

## Zakres

- Przewodnik, sekcja w README, arkusz pomiarów i retrospektywa.
- Potwierdzenie progów sukcesu, zanim epic przejdzie do `ready`.

## Poza zakresem

- Publikacja przewodnika na zewnątrz.

## Kryteria akceptacji

1. Przewodnik istnieje, jest podlinkowany z README i z `CLAUDE.md` i zgadza się z konfiguracją w repozytorium.
2. Każda miara sukcesu ma zapisany punkt wyjścia i wartość po czterech tygodniach, a źródłem danych o użyciu i koszcie jest OpenTelemetry.
3. Warunek wprowadzenia devcontainera z [F-002](../F-002-guardrails-and-hooks/README.md) jest przejrzany, a wynik zapisany.
4. Retrospektywa wymienia co najmniej jedną zmianę w konfiguracji wprowadzoną na podstawie danych.

## Zależności

- **Start:** przewodnik może powstać razem z [F-001](../F-001-repository-foundation/README.md); pomiar zaczyna się, gdy [F-005](../F-005-delivery-workflow/README.md) jest w użyciu.

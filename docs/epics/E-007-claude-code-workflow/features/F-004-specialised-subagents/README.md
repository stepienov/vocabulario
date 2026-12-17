# E-007/F-004 · Wyspecjalizowane subagenty

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Jedna sesja prowadzi rozpoznanie, implementuje i robi review własnej pracy. Jej kontekst zapełnia się zawartością plików, a recenzent, który dzieli rozumowanie implementującego, ma skłonność do jego potwierdzania. Vocabulario ma ryzyka dziedzinowe, które ogólne review przeoczy: dodatkowe płatne wywołania LLM, zapytania N+1, inwarianty etapów nauki i poprawność językową siatek odmian.

## Rezultat

Wyspecjalizowane subagenty w `.claude/agents/` zajmują się rozpoznaniem i review dziedzinowym z własnym kontekstem, ograniczonymi narzędziami i stałym formatem wyniku. Są commitowane, więc każda sesja i każdy współtwórca dostaje tych samych recenzentów.

## Proponowane subagenty

| Agent | Cel | Narzędzia | Wynik |
|---|---|---|---|
| `llm-cost-reviewer` | Znajduje nowe lub zdublowane wywołania LLM, spekulacyjne wywołania, które nie mogą zwrócić wyniku, brak rozliczania budżetu, ponowienia bez limitu | Read, Grep, Glob | Ustalenia z file:line, szacowanym wpływem na wywołania, wagą |
| `backend-invariants-reviewer` | Sprawdza `learnable` ≠ `ready`, limity importu, wzorce SAVEPOINT i współbieżności, odczyty N+1, ponownie wprowadzone odpytywanie | Read, Grep, Glob | Ustalenia przypisane do kontraktu E-002/E-005, który łamią |
| `lsp-linguist` | Przegląda manifesty LSP i wynik odmian dla języka: kompletność siatki, etykiety, formy, które nie powinny istnieć | Read, Grep, Glob, Bash (tylko skrypty walidacji) | Ustalenia dla każdego języka z przykładami |
| `android-reviewer` | Stan w Compose, migracje Room, synchronizacja offline, kompletność i18n | Read, Grep, Glob | Ustalenia z file:line |
| `docs-steward` | Sprawdza dokumenty epików, feature'ów i tasków względem [zasady.md](../../../zasady.md): ID, statusy w nagłówku i indeksie, dowody, linki | Read, Grep, Glob | Lista naruszeń zasad |

Model dla każdego agenta:

| Agent | Klasa modelu | Powód |
|---|---|---|
| Pomocnicy do wyszukiwania i eksploracji | Najmniejszy | Szerokie czytanie, prosta ocena |
| `llm-cost-reviewer`, `backend-invariants-reviewer`, `android-reviewer`, `docs-steward` | Średni | Review oparte na wzorcach względem spisanych kontraktów |
| `lsp-linguist` | Największy | Ocena językowa w 16 językach |

Model jest ustawiony we frontmatterze każdego agenta i przeglądany w [F-008](../F-008-adoption-and-measurement/README.md) na podstawie zmierzonej jakości i wykorzystania planu.

Zasady dla wszystkich agentów:

- Domyślnie tylko do odczytu. Tylko `lsp-linguist` może uruchamiać istniejące skrypty walidacji.
- Dostają diff i odpowiedni kontrakt, a nie wniosek implementującego.
- Zgłaszają ustalenia; nie edytują plików.

## Zakres

- Pięciu powyższych agentów z opisami wystarczająco dokładnymi do automatycznego delegowania.
- Udokumentowany sposób równoległego uruchamiania właściwych recenzentów przed PR (używany przez [F-005](../F-005-delivery-workflow/README.md)).

## Poza zakresem

- Agenci, którzy samodzielnie piszą kod w tle.
- Zastąpienie ludzkiego review decyzji produktowych.

## Kryteria akceptacji

1. `/agents` wymienia wszystkich pięciu agentów z repozytorium.
2. Na podstawionym testowym diffie, który dodaje zdublowane wywołanie LLM, `llm-cost-reviewer` zgłasza je z plikiem i linią.
3. Na podstawionym testowym diffie, który oznacza kartę jako `ready`, zanim istnieją przykłady, `backend-invariants-reviewer` zgłasza złamany kontrakt.
4. Na manifeście z brakującym przypadkiem dla polskiego rzeczownika `lsp-linguist` zgłasza lukę.
5. Żaden agent nie ma narzędzi Edit ani Write.
6. Każda definicja agenta jawnie ustawia model.

## Weryfikacja

Podstawione diffy są na gałęzi jednorazowej i nie są scalane. Wyniki są zapisane w tym README.

## Zależności

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Wejścia:** kontrakty w [E-002](../../../E-002-szybka-nauka/README.md), [E-005](../../../E-005-wspolna-tresc-kart/README.md) i konwencje siatek w [E-006/F-002](../../../E-006-odmiany-z-darmowych-zrodel/features/F-002-siatki-odmian/README.md).

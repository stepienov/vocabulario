# Słownik terminów dokumentacji

Jedna nazwa na jedno pojęcie w dokumentach, komentarzach w kodzie, opisach commitów i PR-ów oraz w review (decyzja D-019, [E-007/F-012](../epics/E-007-claude-code-workflow/features/F-012-polish-documentation/README.md)). Regułę językową opisują [zasady epików](../epics/zasady.md#język).

Nowe i zmieniane teksty używają nazw ze słownika. Starszych dokumentów nie poprawiamy przy okazji: ujednolica je F-012 etap 3. Brakujący termin dopisujemy w tym samym PR, który go wprowadza.

## Tłumaczymy

| Oryginał | Po polsku | Kiedy zostaje oryginał |
|---|---|---|
| acceptance criteria | kryteria akceptacji, w tabelach i listach skrót „AC” | — |
| audit finding | ustalenie | Stare ID ustaleń (`F-01`, `B-*`) bez zmian |
| branch | gałąź | — |
| card | karta: słowo z treścią zapisane w profilu | — |
| deployment | wdrożenie: uruchomienie wersji w środowisku. Pisanie kodu to „implementacja” | Nazwy z Railway i komend |
| enrichment | wzbogacanie karty | Nazwy plików i funkcji |
| evidence | dowód | — |
| flashcard | fiszka: ćwiczenie z kartą, nie sama karta | — |
| guardrails | zabezpieczenia | — |
| inflection | odmiana | — |
| meaning | znaczenie | — |
| merge | scalenie, scalić | Komenda `git merge` |
| out of scope | poza zakresem | — |
| pack | paczka | — |
| release | wydanie | Wariant budowania `release` |
| retry | ponowienie | Nazwy pól i funkcji |
| review comment | uwaga z review | — |
| rollback | wycofanie zmiany lub wersji | Operacja `ROLLBACK` w bazie |
| screen | ekran | Nazwy klas |
| search | wyszukiwanie: funkcja widoczna dla użytkownika | Zob. „lookup” |
| scope | zakres | Zakres w temacie commita to też „zakres” |

## Zostawiamy w oryginale

Odmieniamy je po polsku, bez kursywy i cudzysłowu.

| Termin | Znaczenie w tym repo |
|---|---|
| epic, feature, task | Poziomy specyfikacji z [zasad epików](../epics/zasady.md): epic, epica, epiki, epików; feature, feature'a, feature'y; task, taska, taski. „Zadanie” oznacza pracę w ogóle, nie dokument `T-NNN` |
| review | Ocena zmian w PR przez człowieka lub agenta. „Przegląd” zostaje dla innych kontroli, np. przeglądu prawnego |
| PR, commit, diff, worktree | Pojęcia Gita i GitHuba |
| job, worker | Praca w tle backendu, wykonujący ją proces; job także w CI |
| lookup | Wewnętrzny proces backendu i API za wyszukiwaniem |
| backlog, build, cache, endpoint, fixture, prompt, runbook, seed, staging, timeout | Ogólne znaczenie techniczne |
| rollout | Stopniowe udostępnianie wersji lub etapów planu |
| smoke test | Krótka próba podstawowych funkcji po wdrożeniu |
| hook, skill, subagent, plugin, workflow | Funkcje Claude Code; workflow także w GitHub Actions. Sposób pracy ludzi to „proces pracy” |
| steward | Cykliczny przegląd repo z [E-007/F-010](../epics/E-007-claude-code-workflow/features/F-010-repository-steward/README.md) |

## Nigdy nie tłumaczymy

- Identyfikatorów, ścieżek, kluczy konfiguracji i komend; zapisujemy je jako kod, np. `learnable`, `AI_MONTHLY_HARD_USD`.
- Statusów (`draft`, `in_progress`, …), ID (`E-`, `F-`, `T-`, `D-`) i typów commitów (`fix`, `docs`, …).
- Nazw produktów: Claude Code, GitHub Actions, Railway, Google Play.

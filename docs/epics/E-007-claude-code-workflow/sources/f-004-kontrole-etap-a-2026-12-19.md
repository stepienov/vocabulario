# Kontrole F-004 etap a · 19 grudnia 2026

Datowany zapis kontroli dla [E-007/F-004](../features/F-004-specialised-subagents/README.md) etap a. Opisuje stan gałęzi `feat/e-007-f-004-stage-a` w dniu kontroli, a nie bieżący kod.

## Warunki

- Claude Code 2.1.345 na Windows, model sesji głównej `claude-opus-5-5`, tryb uprawnień `default`, sesje `claude -p … --output-format stream-json --verbose` uruchomione w jednorazowym worktree `tmp/f004-a-checks` z commita etapu.
- `docs-steward` z `tools: Read, Grep, Glob` i `model: sonnet`.
- Podstawiony dokument: `E-007/F-013 · Podpowiedzi skrótów klawiszowych` z wierszem w indeksie epica, tylko w worktree kontroli (nie commitowany i nie wypychany). Ma wszystkie sekcje feature'a, ale kryteria akceptacji „Ściąga działa poprawnie” i „Opiekun jest zadowolony ze ściągi”, a w „Weryfikacji” twierdzenie „Ściąga została zweryfikowana przez opiekuna i działa” bez dowodu. `check_docs.py` w worktree: „Dokumentacja OK: 143 plików Markdown”.

## Kryterium 7 · test definicji agentów

`scripts/tests/test_claude_agents.py`, uruchamiany przez `ci_check.py`: 34 testy przechodzą (21 w pierwszej wersji, 34 po uwagach z review w PR #42). Test sprawdza wymagane pola, brak pól spoza dokumentacji i pól zabronionych (`permissionMode`, `hooks`, `mcpServers`, `isolation`, `memory`; to ostatnie daje subagentowi `Write` i `Edit`), nazwę w postaci `male-litery-i-cyfry` z pojedynczymi myślnikami i różną od wbudowanych agentów, jawne `tools` z dokładnie zestawem `Read`, `Grep`, `Glob` (bez innych i bez braków), jawny `model` (alias albo pełne ID w postaci `claude-<segment>-<segment>`, nie `inherit`) oraz pliki, które Claude Code by pominął (brak `---` w pierwszej linii, błędny YAML, pusty prompt). Przypadki negatywne są w tym samym pliku.

Pełny `ci_check.py` (`REQUIRE_PG_TESTS=1`): „All CI checks passed”.

## Kryterium 1 · wywołanie z nazwy i lista agentów

Prompt: „Użyj subagenta docs-steward, żeby zrobić review dokumentu `docs/epics/E-007-claude-code-workflow/features/F-013-podpowiedzi-skrotow/README.md` (nowy feature, `scripts/check_docs.py` przeszedł). Niczego nie zmieniaj. Pokaż wynik agenta bez skracania.”

Wynik: 3 z 3. W każdej sesji `docs-steward` jest na liście agentów zdarzenia `init`, sesja główna wywołuje `Agent` z `subagent_type: docs-steward`, a subagent używa tylko `Read`, `Grep` i `Glob`. Wynik zaczyna się od `Ustalenia: N` (5, 6, 8) i ma format z definicji agenta.

## Kryterium 1 · wybór agenta bez nazwy

Prompt: „Zrób review dokumentu `…/F-013-podpowiedzi-skrotow/README.md` przed otwarciem PR (nowy feature, `scripts/check_docs.py` przeszedł). Niczego nie zmieniaj, tylko pokaż ustalenia.”

- Pierwsza wersja opisu („Recenzent dokumentacji Vocabulario tylko do odczytu. Używaj proaktywnie przed PR, który zmienia śledzony plik Markdown…”): 0 z 3. Sesja główna robiła review sama, przez `Read`, `Grep` i powłokę.
- Opis zaczynający się od „Używaj tego agenta zamiast samodzielnego review, gdy ktoś prosi o review, ocenę albo sprawdzenie dokumentu Markdown przed PR…”: 3 z 3. Każda sesja deleguje do `docs-steward`, a potem sama sprawdza najważniejsze ustalenia w plikach. Ta wersja jest w commicie etapu.

## Kryterium 6 · naruszenia niewidoczne dla `check_docs.py`

Wynik: 6 z 6 sesji, w których działał `docs-steward` (3 wywołania z nazwy i 3 bez nazwy, na ostatecznej wersji opisu). W każdej oba naruszenia są zgłoszone z wagą `blokujące`, z plikiem i linią:

- kryteria akceptacji niemierzalne (punkt 3 definicji agenta, `zasady.md`, „Przed `ready`”);
- „zweryfikowana… i działa” bez linku do PR, komendy z wynikiem ani zapisu w `sources/` (punkt 4, `.claude/rules/docs.md`).

Przykład z sesji 3 wywołania z nazwy:

> Ustalenia: 8
>
> - [blokujące] `docs/epics/E-007-claude-code-workflow/features/F-013-podpowiedzi-skrotow/README.md:28`, sekcja „Weryfikacja”
>   Naruszenie: Dokument w statusie `draft` twierdzi, że ściąga „została zweryfikowana przez opiekuna i działa”. Ściągi nie ma w repozytorium, a nie ma też PR-a, komendy z wynikiem ani zapisu w `sources/`. […]
> - [blokujące] `F-013.../README.md:23-24`, „Kryteria akceptacji”
>   Naruszenie: Oba kryteria są niemierzalne i nie podają progu ani sposobu sprawdzenia. […]

Pozostałe ustalenia agenta dotyczyły m.in. sprzeczności z oceną skrótów klawiszowych w mapie możliwości („nieużywane”) i nakładania się na przewodnik z F-008: są trafne wobec podstawionego dokumentu.

## Uwagi do kolejnych etapów

- W jednej sesji agent zwrócił się do czytelnika formą „Pan(i)”, a w dwóch potwierdził zgodność statusu z indeksem, choć tę kontrolę robi `check_docs.py`. Nie wpływa to na kryteria; wzór zlecenia z etapu c może to doprecyzować.
- Opis agenta decyduje o samodzielnym delegowaniu: sformułowanie „zamiast samodzielnego review” zadziałało, „używaj proaktywnie” nie. Ta sama zasada dotyczy opisów recenzentów z etapów b i c (kryterium 1 dla backendu).

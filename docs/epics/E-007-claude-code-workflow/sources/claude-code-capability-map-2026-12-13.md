# Mapa możliwości Claude Code · 13 grudnia 2026

> Tłumaczenie z 18 grudnia 2026 (E-007/F-012, D-019) dokumentu z 13 grudnia 2026; treść, daty i ustalenia bez zmian.

Datowany dowód dla [E-007](../README.md). Każda możliwość Claude Code wymieniona w oficjalnej mapie dokumentacji (https://code.claude.com/docs/en/claude_code_docs_map.md, sprawdzonej 13 grudnia 2026) jest oceniona względem **realnej potrzeby tego projektu**, znalezionej w kodzie, dokumentacji albo [audycie repozytorium](./repository-audit-2026-12-13.md).

**Zasada przyjmowania (decyzja D-015):** możliwość jest przyjmowana tylko wtedy, gdy rozwiązuje nazwany problem w tym repozytorium. Możliwości bez bieżącej potrzeby są zapisane z warunkiem, przy którym stałyby się przydatne, albo z powodem, dla którego ich nie używamy. Używanie funkcji dla niej samej nie jest powodem.

Legenda: **przyjęte** (zaplanowane we wskazanym feature'ze) · **później** (z podanym warunkiem) · **nieużywane** (z podanym powodem).

## Kontekst i pamięć

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| `CLAUDE.md`, `.claude/rules/` z `paths:`, `CLAUDE.local.md` | przyjęte | [F-001](../features/F-001-repository-foundation/README.md) | Agenci zaczynają bez wiedzy o projekcie; fakty zależne od komputera muszą zostać poza Git |
| `AGENTS.md` jako źródło niezależne od narzędzia, importowane przez `CLAUDE.md` przez `@AGENTS.md` | przyjęte | F-001 | Zasady Copilota, Cursora i Claude są dziś zdublowane; jeden wspólny plik usuwa rozjazdy |
| Zasady pamięci automatycznej | przyjęte | F-001 | Bez zasady wiedza o projekcie rozdziela się między pamięć automatyczną i `CLAUDE.md` |
| `/init` | przyjęte | F-001 | Punkt wyjścia dla `CLAUDE.md`, przeglądany względem uporządkowanego repozytorium |
| `/doctor prompt-audit` | przyjęte | [F-010](../features/F-010-repository-steward/README.md) | Wbudowany audyt plików instrukcji; steward go używa zamiast implementować go od nowa |
| Punkty kontrolne i `/rewind`, `/compact`, `/clear`, `/context` | przyjęte | [F-008](../features/F-008-adoption-and-measurement/README.md) | Praktyka pracy opisana w przewodniku, łącznie z tym, czego rewind nie cofa (zmiany z Bash) |
| Style wyjścia | nieużywane | — | Osobista preferencja, nie konfiguracja projektu |

## Kontrola i bezpieczeństwo

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| Reguły uprawnień (`allow` / `ask` / `deny`) | przyjęte | [F-002](../features/F-002-guardrails-and-hooks/README.md) | Twarde zasady (sekrety, produkcja, historia) istnieją dziś tylko jako proza |
| Zasady trybów uprawnień (`plan`, `acceptEdits`, `auto`, `dontAsk`; nigdy `bypassPermissions`) | przyjęte | F-002 | Wybór trybu musi być zapisaną zasadą, a nie zgadywaniem w każdej sesji |
| Hooki: `PreToolUse`, `PostToolUse`, `Stop` | przyjęte | F-002 | Formatowanie, kontrola lokalizacji, blokady sekretów i produkcji, przypomnienie przed ukończeniem |
| Hooki: `SessionStart`, `Notification`, `ConfigChange` | przyjęte | F-002 | Kontekst epica/taska z nazwy gałęzi i ostrzeżenie na `main`; powiadomienie systemowe, gdy agent czeka; zapis zmian ustawień |
| Pozostałe zdarzenia hooków (35 łącznie) | nieużywane | — | Nie rozwiązują żadnego bieżącego problemu |
| Sandbox | później | F-002 | Niedostępny na natywnym Windows; do ponownej oceny razem z devcontainerem |
| Devcontainer | później | F-002 | Potrzebny, gdy `/batch` albo workflowy działają bez nadzoru na tym komputerze, i dla zgodności z CI (PostgreSQL, JDK 17) |
| Ustawienia zarządzane i zarządzane z serwera | nieużywane | — | Funkcja dla organizacji; projekt z jednym opiekunem |

## Rozszerzalność

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| Skille | przyjęte | [F-003](../features/F-003-project-skills/README.md) | Powtarzalne procedury są tłumaczone od nowa w każdej sesji, łącznie z ręcznym pisaniem specyfikacji i zgłoszeń błędów |
| Subagenty | przyjęte | [F-004](../features/F-004-specialised-subagents/README.md) | Review dziedzinowe (koszt LLM, inwarianty, siatki LSP, Android, dokumentacja) |
| Model dla każdego subagenta | przyjęte | F-004 | Wyszukiwanie na małym modelu, review na średnim, architektura na największym; chroni limity planu |
| MCP (serwer projektu, `.mcp.json`) | później | [F-006](../features/F-006-project-mcp-server/README.md) | Manifesty LSP i dane odmian są dziś czytane z surowych plików, ale potrzeba nie jest jeszcze zmierzona, a kod odmian nie jest scalony; odłożone z warunkiem wznowienia (D-016) |
| Pluginy analizy kodu (LSP) dla Pythona i Kotlina | przyjęte | F-001 | Około 39 000 linii w każdym języku i pliki po 2000–3000 linii; wyszukiwanie definicji i odwołań jest dokładniejsze niż wyszukiwanie tekstu. Oficjalne pluginy: `pyright-lsp` i `kotlin-lsp` |
| Pluginy i marketplace'y | później | — | Przydatne, gdy drugie repozytorium użyje tych samych skilli i agentów; jedno repozytorium obsługuje `.claude/` |
| Ewaluacje pluginów | później | — | Razem z pluginem; do tego czasu skille i agenci są testowani na podstawionych gałęziach (F-004, F-010) |
| Zespoły agentów | nieużywane | — | Funkcja eksperymentalna; subagenty i workflowy pokrywają potrzebę |
| Linia statusu, skróty klawiszowe | nieużywane | — | Osobista konfiguracja poza repozytorium |

## Workflowy

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| Tryb plan | przyjęte | [F-005](../features/F-005-delivery-workflow/README.md) | Zasada „najpierw specyfikacja” z [zasady.md](../../zasady.md) |
| Worktree | przyjęte | F-005 | Równoległe sesje nie mogą dzielić jednej kopii roboczej |
| `/goal` | przyjęte | F-005 | Definicję ukończenia taska sprawdza osobny model oceniający: kontrole przechodzą, dowody zapisane, status spójny |
| Dynamiczne workflowy (zapisane w `.claude/workflows/`) | przyjęte | [F-011](../features/F-011-multi-agent-workflows/README.md) | Audyt z 13 grudnia był rozdzieleniem pracy na pięciu agentów z weryfikacją; audyt E-006 obejmuje 16 języków |
| `/batch` | przyjęte | [F-009](../features/F-009-repository-cleanup/README.md) | Mechaniczne zmiany w wielu plikach: ujednolicenie nagłówków epików (92 pliki), zastąpienie zdublowanych funkcji pomocniczych |
| Tryb bez interakcji (`-p`) | przyjęte | F-005, F-010 | Review w CI i uruchomienia stewarda według harmonogramu |
| Agent SDK | później | [F-007](../features/F-007-agent-sdk-tooling/README.md) | Audyt jakości odmian bez interakcji jako narzędzie deweloperskie; workflow `language-audit` pokrywa potrzebę interaktywnie, dopóki nie jest potrzebne uruchomienie bez interakcji (D-016) |
| `/loop` | nieużywane | — | Związany z sesją; cykliczne uruchomienia należą do CI (F-010) |
| Sesje w tle, wiadomości między sesjami | nieużywane | — | Nie ma równoległych, długotrwałych sesji wymagających koordynacji |

## Review i jakość

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| `/code-review` | przyjęte | F-005 | Każdy PR z kodem |
| `/security-review` | przyjęte | F-005 | PR-y dotykające uwierzytelniania, kont, usuwania kont lub `public_web` (duża, wrażliwa na bezpieczeństwo część backendu) |
| `/simplify` | przyjęte | F-005 | Po implementacji, przed review |
| Ultrareview (`/code-review ultra`) | przyjęte | F-005 | Zarezerwowane dla największych PR-ów (F-009 etap 4, integracja E-006); ograniczona liczba darmowych uruchomień |
| `/ship`, `/steward` | przyjęte | F-005 | Pilnowanie PR przez 30-minutowy job Androida w CI, konflikty i komentarze z review |
| GitHub Actions, `@claude` w issues i PR-ach | przyjęte | F-005, F-010 | Review PR w CI; issue stewarda można przekazać agentowi jednym komentarzem |
| Aplikacja Code Review dla GitHub, PR Steward, Claude Approvals | nieużywane | — | Plany Team i Enterprise; pokryte przez GitHub Actions i `/steward` |

## Chmura, interfejsy i operacje

| Możliwość | Decyzja | Feature | Potrzeba lub powód |
|---|---|---|---|
| Monitoring przez OpenTelemetry | przyjęte | F-008 | Miary sukcesu wymagają prawdziwych danych o sesjach, tokenach, koszcie i akceptacji narzędzi; eksport do lokalnego kolektora |
| Zasady doboru modelu i poziomu wysiłku, tryb fast | przyjęte | F-004, F-008 | Świadome korzystanie z limitów planu |
| Sprawdzanie w przeglądarce stron renderowanych na serwerze | przyjęte | F-005 | Strony prawne, proces usuwania konta i panel administracyjny trzeba zobaczyć, a nie tylko przetestować |
| Artefakty | później | F-008 | Dashboard miar sukcesu po czterech tygodniach danych |
| Kanały | później | — | Zdarzenia CI do sesji; dziś pokrywa to `/steward` |
| Zadania harmonogramu w chmurze (`/schedule`) | nieużywane | — | Research preview powiązany z kontem osobistym i niewidoczny w repozytorium; F-010 używa GitHub Actions |
| Remote Control, aplikacja mobilna, aplikacja desktopowa, rozszerzenia IDE | nieużywane | — | Osobiste środowiska pracy; tylko wzmianka w przewodniku |
| Computer use | nieużywane | — | Przepływy interfejsu Androida pokrywa Maestro |
| Amazon Bedrock, Google Cloud, Microsoft Foundry, ZDR, HIPAA | nieużywane | — | Nie dotyczą tego projektu |

# Oficjalne materiały Claude Code · 13 grudnia 2026

> Tłumaczenie z 18 grudnia 2026 (E-007/F-012, D-019) dokumentu z 13 grudnia 2026; treść, daty i linki bez zmian.

Oficjalna dokumentacja użyta przy projektowaniu [E-007](../README.md). Linki sprawdzono 13 grudnia 2026; dokumentacja często się zmienia, więc przed implementacją feature'a trzeba ją sprawdzić ponownie.

| Temat | Link | Główne zalecenie zastosowane w E-007 |
|---|---|---|
| Dobre praktyki | https://code.claude.com/docs/en/best-practices | Daj Claude to, czego nie wywnioskuje sam, daj mu kontrolę, którą może uruchomić, egzekwuj twarde zasady konfiguracją, aktywnie zarządzaj kontekstem |
| CLAUDE.md i pamięć | https://code.claude.com/docs/en/memory | `CLAUDE.md` krótki i ograniczony do tego, czego nie widać w kodzie; osobiste preferencje w `CLAUDE.local.md` |
| Ustawienia | https://code.claude.com/docs/en/settings | Wspólny `.claude/settings.json` w Git, osobisty `.claude/settings.local.json` ignorowany |
| Uprawnienia | https://code.claude.com/docs/en/permissions | Reguły `allow` / `ask` / `deny`; wczytaną konfigurację sprawdza `/status` |
| Hooki | https://code.claude.com/docs/en/hooks-guide | Deterministyczne działania (formatowanie, walidacja, blokada) zamiast instrukcji będących tylko wskazówkami |
| Skille | https://code.claude.com/docs/en/skills | Jeden `SKILL.md` na powtarzalną procedurę; długie materiały referencyjne w plikach pomocniczych |
| Subagenty | https://code.claude.com/docs/en/sub-agents | Agenci projektu w `.claude/agents/`, commitowani i współdzieleni; wąskie narzędzia i kontekst |
| Typowe workflowy i tryb plan | https://code.claude.com/docs/en/common-workflows | Plan przed edycją; review planu przed zmianami |
| Worktree | https://code.claude.com/docs/en/worktrees | Jeden worktree na równoległą sesję; ignorowanie `.claude/worktrees/` |
| MCP | https://code.claude.com/docs/en/mcp | Serwer podłączamy, gdy dane są wielokrotnie kopiowane do czatu; każdemu serwerowi ufamy jawnie |
| GitHub Actions | https://code.claude.com/docs/en/github-actions | Workflow o wąskim zakresie, minimalne uprawnienia, poświadczenie w sekretach, ograniczona liczba tur |
| Tryb bez interakcji | https://code.claude.com/docs/en/headless | `claude -p` dla skryptów i CI |
| Wbudowane komendy | https://code.claude.com/docs/en/commands | `/clear`, `/compact`, `/model`, `/context`, `/usage` do sterowania sesją |
| Mapa dokumentacji | https://code.claude.com/docs/en/claude_code_docs_map.md | Indeks wszystkich tematów |

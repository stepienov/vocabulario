# Official Claude Code references · 13 December 2026

Official documentation used to design [E-007](../README.md). Links were checked on 13 December 2026; the documentation changes often, so re-check before implementing a feature.

| Topic | Link | Key recommendation applied in E-007 |
|---|---|---|
| Best practices | https://code.claude.com/docs/en/best-practices | Give Claude what it cannot infer, give it a check it can run, enforce hard rules with configuration, manage context actively |
| CLAUDE.md and memory | https://code.claude.com/docs/en/memory | Keep `CLAUDE.md` short and limited to what the code does not show; personal preferences in `CLAUDE.local.md` |
| Settings | https://code.claude.com/docs/en/settings | Shared `.claude/settings.json` in Git, personal `.claude/settings.local.json` ignored |
| Permissions | https://code.claude.com/docs/en/permissions | `allow` / `ask` / `deny` rules; verify loaded configuration with `/status` |
| Hooks | https://code.claude.com/docs/en/hooks-guide | Deterministic actions (format, validate, block) instead of advisory instructions |
| Skills | https://code.claude.com/docs/en/skills | One `SKILL.md` per recurring procedure; long reference material in supporting files |
| Subagents | https://code.claude.com/docs/en/sub-agents | Project agents in `.claude/agents/`, committed and shared; focused tools and context |
| Common workflows and plan mode | https://code.claude.com/docs/en/common-workflows | Plan before editing; review the plan before changes |
| Worktrees | https://code.claude.com/docs/en/worktrees | One worktree per parallel session; ignore `.claude/worktrees/` |
| MCP | https://code.claude.com/docs/en/mcp | Connect a server when data is repeatedly copied into chat; trust each server explicitly |
| GitHub Actions | https://code.claude.com/docs/en/github-actions | Scoped workflow, minimal permissions, credential in secrets, capped turns |
| Headless mode | https://code.claude.com/docs/en/headless | `claude -p` for scripts and CI |
| Built-in commands | https://code.claude.com/docs/en/commands | `/clear`, `/compact`, `/model`, `/context`, `/usage` for session control |
| Documentation map | https://code.claude.com/docs/en/claude_code_docs_map.md | Index of all topics |

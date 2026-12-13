# Claude Code capability map · 13 December 2026

Dated evidence for [E-007](../README.md). Every Claude Code capability listed in the official documentation map (https://code.claude.com/docs/en/claude_code_docs_map.md, checked 13 December 2026) is assessed against a **real need of this project**, found in the code, the documentation or the [repository audit](./repository-audit-2026-12-13.md).

**Adoption rule (decision D-015):** a capability is adopted only when it solves a named problem in this repository. Capabilities without a current need are recorded with the condition under which they would become useful, or with the reason they are not used. Using a feature for its own sake is not a reason.

Legend: **adopted** (planned in the named feature) · **later** (condition stated) · **not used** (reason stated).

## Context and memory

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| `CLAUDE.md`, `.claude/rules/` with `paths:`, `CLAUDE.local.md` | adopted | [F-001](../features/F-001-repository-foundation/README.md) | Agents start without project knowledge; machine-specific facts must stay out of Git |
| `AGENTS.md` as the tool-neutral source, imported by `CLAUDE.md` with `@AGENTS.md` | adopted | F-001 | Copilot, Cursor and Claude rules are duplicated today; one shared file removes the drift |
| Auto memory policy | adopted | F-001 | Without a rule, project knowledge splits between auto memory and `CLAUDE.md` |
| `/init` | adopted | F-001 | Starting point for `CLAUDE.md`, reviewed against the cleaned repository |
| `/doctor prompt-audit` | adopted | [F-010](../features/F-010-repository-steward/README.md) | Built-in audit of instruction files; the steward uses it instead of re-implementing it |
| Checkpoints and `/rewind`, `/compact`, `/clear`, `/context` | adopted | [F-008](../features/F-008-adoption-and-measurement/README.md) | Working practice, documented in the guide, including what rewind does not revert (Bash changes) |
| Output styles | not used | — | Personal preference, not project configuration |

## Control and safety

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| Permission rules (`allow` / `ask` / `deny`) | adopted | [F-002](../features/F-002-guardrails-and-hooks/README.md) | Hard rules (secrets, production, history) exist only as prose today |
| Permission mode policy (`plan`, `acceptEdits`, `auto`, `dontAsk`; never `bypassPermissions`) | adopted | F-002 | Mode choice must be a stated rule, not a per-session guess |
| Hooks: `PreToolUse`, `PostToolUse`, `Stop` | adopted | F-002 | Formatting, locale check, secret and production blocks, completion reminder |
| Hooks: `SessionStart`, `Notification`, `ConfigChange` | adopted | F-002 | Epic/task context from the branch name and a warning on `main`; desktop notification when the agent waits; record of settings changes |
| Other hook events (35 in total) | not used | — | No current problem they solve |
| Sandboxing | later | F-002 | Not available on native Windows; revisited together with a devcontainer |
| Devcontainer | later | F-002 | Needed when `/batch` or workflows run unattended on this machine, and for CI parity (PostgreSQL, JDK 17) |
| Managed and server-managed settings | not used | — | Organisation feature; single-maintainer project |

## Extensibility

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| Skills | adopted | [F-003](../features/F-003-project-skills/README.md) | Recurring procedures are re-explained in every session, including writing specifications and bug reports by hand |
| Subagents | adopted | [F-004](../features/F-004-specialised-subagents/README.md) | Domain review (LLM cost, invariants, LSP grids, Android, docs) |
| Model per subagent | adopted | F-004 | Search on a small model, review on a mid model, architecture on the largest; protects plan limits |
| MCP (project server, `.mcp.json`) | later | [F-006](../features/F-006-project-mcp-server/README.md) | LSP manifests and inflection data are read from raw files today, but the need is not yet measured and the inflection code is not merged; parked with a trigger (D-016) |
| Code intelligence (LSP) plugins for Python and Kotlin | adopted | F-001 | About 39,000 lines in each language and files of 2,000–3,000 lines; definition and reference lookup is more precise than text search. Official plugins: `pyright-lsp` and `kotlin-lsp` |
| Plugins and marketplaces | later | — | Useful when a second repository reuses the same skills and agents; one repository is served by `.claude/` |
| Plugin evals | later | — | Together with a plugin; until then skills and agents are tested with seeded branches (F-004, F-010) |
| Agent teams | not used | — | Experimental; subagents and workflows cover the need |
| Status line, keybindings | not used | — | Personal configuration outside the repository |

## Workflows

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| Plan mode | adopted | [F-005](../features/F-005-delivery-workflow/README.md) | Specification-first rule in [zasady.md](../../zasady.md) |
| Worktrees | adopted | F-005 | Parallel sessions must not share a working tree |
| `/goal` | adopted | F-005 | Task definition of done checked by a separate evaluator: checks pass, evidence recorded, status consistent |
| Dynamic workflows (saved in `.claude/workflows/`) | adopted | [F-011](../features/F-011-multi-agent-workflows/README.md) | The 13 December audit was a five-agent fan-out with verification; the E-006 audit covers 16 languages |
| `/batch` | adopted | [F-009](../features/F-009-repository-cleanup/README.md) | Mechanical changes across many files: epic header normalisation (92 files), duplicated helper replacement |
| Headless mode (`-p`) | adopted | F-005, F-010 | CI review and scheduled steward runs |
| Agent SDK | later | [F-007](../features/F-007-agent-sdk-tooling/README.md) | Headless inflection quality audit as a developer tool; the `language-audit` workflow covers the need interactively until a headless run is required (D-016) |
| `/loop` | not used | — | Session-bound; recurring runs belong in CI (F-010) |
| Background sessions, cross-session messaging | not used | — | No parallel long-running sessions that need coordination |

## Review and quality

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| `/code-review` | adopted | F-005 | Every code PR |
| `/security-review` | adopted | F-005 | PRs touching authentication, accounts, account deletion or `public_web` (a large, security-sensitive part of the backend) |
| `/simplify` | adopted | F-005 | After implementation, before review |
| Ultrareview (`/code-review ultra`) | adopted | F-005 | Reserved for the largest PRs (F-009 stage 4, E-006 integration); limited free runs |
| `/ship`, `/steward` | adopted | F-005 | Watching a PR through a 30-minute Android CI job, conflicts and review comments |
| GitHub Actions, `@claude` in issues and PRs | adopted | F-005, F-010 | PR review in CI; steward issues can be handed to an agent with one comment |
| Code Review GitHub app, PR Steward, Claude Approvals | not used | — | Team and Enterprise plans; covered by GitHub Actions and `/steward` |

## Cloud, surfaces and operations

| Capability | Decision | Feature | Need or reason |
|---|---|---|---|
| OpenTelemetry monitoring | adopted | F-008 | Success measures need real session, token, cost and tool-acceptance data; exported to a local collector |
| Model and effort policy, fast mode | adopted | F-004, F-008 | Deliberate use of plan limits |
| Browser verification of server-rendered pages | adopted | F-005 | Legal pages, account deletion flow and admin panel must be seen, not only tested |
| Artifacts | later | F-008 | Dashboard of the success measures after four weeks of data |
| Channels | later | — | CI events into a session; `/steward` covers it today |
| Cloud scheduled tasks (`/schedule`) | not used | — | Research preview tied to a personal account and not visible in the repository; F-010 uses GitHub Actions |
| Remote Control, mobile, desktop app, IDE extensions | not used | — | Personal working surfaces; mentioned in the guide only |
| Computer use | not used | — | Android UI flows are covered by Maestro |
| Amazon Bedrock, Google Cloud, Microsoft Foundry, ZDR, HIPAA | not used | — | Not relevant to this project |

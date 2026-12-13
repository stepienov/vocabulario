# E-007/F-001 · Repository foundation: context and settings

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

A new agent session starts without knowing the project: commands, invariants, the documentation rules or where things live. The knowledge exists, but it is split between Copilot instructions in Git, local Cursor rules and the maintainer's memory. Every session is briefed again by hand.

## Outcome

Any Claude Code session opened in the repository knows, without a briefing, how to build, test and verify the project, which invariants it must not break and how documentation is organised. Other assistants read the same source of truth.

## Proposed design

| Artefact | In Git | Content |
|---|---|---|
| `AGENTS.md` (root) | Yes | Tool-neutral source of truth: project summary, commands, invariants, repository map, documentation rules. Read by Copilot, Cursor and other assistants |
| `CLAUDE.md` (root) | Yes | Imports `@AGENTS.md`, then adds only Claude-specific content: skills, agents, hooks, permission mode policy, auto memory policy. If the shared content is kept in `AGENTS.md`, the items below live there; otherwise in `CLAUDE.md`: one-paragraph project summary; exact commands (`python scripts/ci_check.py`, Android Gradle checks from [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); product invariants (`learnable` ≠ `ready`, import limits, no voice/STT, 17 locales); repository map; pointer to [zasady.md](../../../zasady.md) for epics; "what not to do" list. Target: under 150 lines. |
| `.claude/rules/backend.md` | Yes | Scoped to `backend/**`: async SQLAlchemy and SAVEPOINT patterns, LLM call budget, PostgreSQL test contract, Railway deploys only `backend/` |
| `.claude/rules/android.md` | Yes | Scoped to `android/**`: Compose and Room conventions, i18n in all locales, Android changes do not deploy on Railway |
| `.claude/rules/docs.md` | Yes | Scoped to `docs/**`: stable IDs, statuses, evidence, relative links |
| `.claude/settings.json` | Yes | Shared permissions and hooks (contents defined in [F-002](../F-002-guardrails-and-hooks/README.md)). Unlike `CLAUDE.md`, project settings are not inherited from parent directories: they are read only from the session's starting directory. The supported entry point is therefore the repository root or a worktree root, which is a full checkout with the same file |
| `CLAUDE.local.md`, `.claude/settings.local.json` | No (ignored) | Machine-specific facts: local PostgreSQL port and data directory, `adb` path, emulator name |
| `backend/.claude/settings.json`, `android/.claude/settings.json` | Yes | Fail-closed backstop for sessions started in a subdirectory: deny `Read`, `Grep`, `Glob`, `Edit`, `Write`, `Bash` and `PowerShell`, so such a session can neither read secrets (`backend/.env`, signing files under `android/`) nor change anything. `CLAUDE.md`, which still loads from the parent directory, tells the agent to ask for a restart at the root. Self-contained by design, because subdirectory settings do not layer on the root file |
| `.gitignore` | Yes | Add `CLAUDE.local.md`, `.claude/settings.local.json`, `.claude/worktrees/` |
| Bug rules in [zasady.md](../../../zasady.md) (new section on defects) | Yes | Small defects live in GitHub Issues, larger ones become a task or feature in the owning epic; a fix needs a reproducing test. Tool-neutral, so every assistant follows the same path ([F-003](../F-003-project-skills/README.md) `report-bug`) |
| Work-tracking rules in `AGENTS.md` | Yes | Where each kind of work lives (D-018), the PR title convention (conventional commit with the task ID, or `Fixes #N` for a bug) and the labels `bug`, `accepted`, `steward`, so every assistant follows the same flow ([F-005](../F-005-delivery-workflow/README.md#work-tracking-decision-d-018)) |
| `SECURITY.md` and GitHub private vulnerability reporting | Yes (file); private vulnerability reporting enabled on 13 December 2026 | The repository is public: security-relevant defects are reported privately, never as public issues ([F-003](../F-003-project-skills/README.md#bug-reports)) |
| `.github/ISSUE_TEMPLATE/bug.yml` | Yes | Bug template: steps to reproduce, expected and actual behaviour, environment, app version, evidence without personal data |
| `.github/copilot-instructions.md` | Yes | Reduced to a pointer to `AGENTS.md` plus Copilot-specific review style, so rules are not duplicated |
| Auto memory policy (section in `CLAUDE.md`) | Yes | Project facts that every contributor needs go to `AGENTS.md`/`CLAUDE.md` through a reviewed change; auto memory holds only personal working notes. A fact found in auto memory that matters to everyone is moved into the shared files |
| Code intelligence plugins | Yes (project plugin settings) | The official `pyright-lsp` (Python) and `kotlin-lsp` (Kotlin) plugins, so agents use definition and reference lookup instead of text search in large files. The language server binaries are installed per machine; the Windows installation of `kotlin-lsp` is checked before `ready` |
| Local `.cursor/rules/*.mdc` | No | Machine-specific content moves to `CLAUDE.local.md`; generic content moves to `CLAUDE.md`; the outdated Railway path is fixed |

## Scope

- Writing `AGENTS.md`, `CLAUDE.md` and the scoped rules from existing, verified content, starting from `/init` output and reviewing it against the cleaned repository.
- The auto memory policy and the code intelligence plugins.
- Separating shared from machine-specific content.
- Updating `.gitignore` and the Copilot instructions.

## Out of scope

- Hooks and permission rules themselves ([F-002](../F-002-guardrails-and-hooks/README.md)).
- Rewriting product documentation; `CLAUDE.md` links to it instead of copying it.

## Acceptance criteria

1. A fresh session asked "how do I verify a backend change?" answers with `python scripts/ci_check.py` and the PostgreSQL test requirement, without opening other files first.
2. A fresh session asked to add a UI string mentions all locales and the CI check.
3. `CLAUDE.md` is under 150 lines and contains no secrets, personal paths or ports.
4. No rule appears with different wording in `AGENTS.md`, `CLAUDE.md` and `.github/copilot-instructions.md`; shared rules exist only in `AGENTS.md`.
5. Asked to find all callers of a backend function, a session uses the code intelligence plugin rather than text search.
6. `git status` shows `CLAUDE.local.md` and `.claude/settings.local.json` as ignored.
7. `/memory` in Claude Code lists the root `CLAUDE.md`; scoped rules load when files in their path are touched.
8. A session started in `backend/` or `android/` cannot read files (tested with `backend/.env` and a file under `android/keystore/`), edit files or run shell commands, and the agent asks for a restart at the repository root.
9. When [F-009](../F-009-repository-cleanup/README.md) is `done`, `AGENTS.md`, `CLAUDE.md` and the scoped rules are re-reviewed against the repository and corrected in one PR.

## Verification

Checks 1, 2, 5 and 7, and the agent's answer in check 8, test model behaviour, which is not deterministic: each passes only in 3 of 3 fresh sessions. The prompts and answers are recorded in this README, so the checks can be repeated after a model change. Checks 3, 4 and 6 by `wc -l`, a diff review and `git check-ignore -v`. Check 8 also by the denied read and edit in the transcript, from both directories. Check 9 by the link to the re-review PR.

## Dependencies

- **Start:** [E-007/F-009](../F-009-repository-cleanup/README.md) stages 0–2 (defects, deterministic checks, general documentation), as decided in D-005. Stages 3–5 change epic documents, dead code and structure, which `CLAUDE.md` links to rather than describes; criterion 9 closes the remaining gap.
- **Followed by:** F-002 to F-005 build on this context.

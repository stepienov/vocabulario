# E-007/F-002 · Guardrails: permissions and hooks

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

The project's hard rules are written as prose. An agent that misses or forgets a sentence can read a secret, run a production command or leave the locales inconsistent. Instructions in `CLAUDE.md` are advisory; configuration is not.

## Outcome

Rules that must never be broken are enforced by Claude Code permissions and hooks. Routine quality actions (formatting, fast checks) happen automatically.

## Proposed design

### Permissions (`.claude/settings.json`)

Claude Code has two shell tools: `Bash` and, on Windows, `PowerShell`. Permission rules are specific to a tool, so every shell rule below is written twice, as `Bash(...)` and `PowerShell(...)`. Each command is a separate rule in its real, executable form. Prefix rules match from the start of the command, so they cannot reliably constrain arguments (a flag can appear anywhere); rules that depend on arguments are therefore also enforced by the shell guard hook below.

| Rule | Type | Reason |
|---|---|---|
| `Read` and `Edit` of `**/.env` | `deny` | Secrets never enter agent context ([CONTRIBUTING.md](../../../../../CONTRIBUTING.md)). The recursive pattern also covers `backend/.env`, which `Settings` reads when the API starts from `backend/` |
| `Read` of `**/android/keystore/**` and `**/.local/**` | `deny` | Signing material is not agent input. This includes the alpha signing key and its protected password in `.local/alpha-signing/`, which `build-alpha.ps1` uses; the build script still runs, but the contents never enter the context. The rest of `.local/` holds machine-specific data |
| `railway up`, `railway run`, `railway variables --set`, `railway down` and other mutating Railway commands | `deny` | Production changes require a separate order |
| `railway status`, `railway logs`, `railway deployment list` | `ask` | Read-only, but production context |
| `git push --force`, `git push -f`, `git push --force-with-lease`, `git reset --hard`, `git filter-branch`, `git filter-repo`, `git add -f`, `git add --force` | `deny` | No history rewriting or adding ignored files without agreement. Other forms (flag after the branch, `+refspec`) are caught by the shell guard |
| `gh pr merge` (including `--auto`), `gh api` calls to `repos/*/pulls/*/merge` | `deny` | Decision D-003: agents never merge. A deterministic rule, not a prompt or an auto-mode classifier decision. In CI the workflow token has no `contents: write` ([F-005](../F-005-delivery-workflow/README.md)) |
| `git push`, `gh pr create` | `ask` | Outward-facing actions stay confirmed |
| `python scripts/ci_check.py`; `ruff check`, `ruff format`; `.\gradlew.bat :app:testDebugUnitTest :app:lintDebug :app:assembleDebug` (from `android/`, as in [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); `git status`, `git diff`, `git log`; `gh pr view`, `gh pr checks` | `allow` | Safe, frequent verification commands |

Read and Edit deny rules cover the built-in file tools and the file commands Claude Code recognises in a shell command. They do not stop a program that reads a file indirectly, such as a Python script. The shell guard narrows this gap; the remaining risk is accepted for supervised local sessions and closed by sandboxing when unattended runs start (see below).

### Permission mode policy

| Work | Mode | Reason |
|---|---|---|
| Specification, analysis, planning | `plan` | No edits until the plan is approved ([zasady.md](../../../zasady.md): specification before implementation) |
| Implementation in a dedicated worktree | `acceptEdits` | Edits are isolated and reviewed in the PR |
| Routine, well-scoped work (documentation fixes, skills) | `auto` | Classifier review instead of per-action prompts |
| CI and scheduled runs | `dontAsk` with an explicit allow list | No interactive approval is possible |
| Any work | never `bypassPermissions` | Removes every guardrail defined here |

### Hooks

| Event | Matcher | Action | Budget |
|---|---|---|---|
| `PreToolUse` | `Read\|Edit\|Write\|Grep` | **Dotenv guard.** Block any `.env.*` file at any depth except the tracked templates `*.example` (`.env.example`, `.env.e2e.example`, see [CONTRIBUTING.md](../../../../../CONTRIBUTING.md)); for `Grep`, both the searched path and the `glob`/`type` filter are checked, and a search that can select a protected file (a `.env.*` that is not a template, `android/keystore/**`, `.local/**`) is rejected, including directory-wide searches such as `path="."` with `glob=".env.*"`. A deny rule cannot carry this exception (deny always wins over allow), so the precise rule lives in the hook; the real secret file `.env` is also denied by the permission rule above | < 100 ms |
| `PreToolUse` | `Bash\|PowerShell` | **Shell guard.** Parse the command and block: references to `.env*` (except `*.example`), `android/keystore/**` and `.local/**`; Git commands normalised first (global options such as `-C` and `-c` removed, flags matched in any position): force pushes in any form (`--force`, `-f`, `--force-with-lease`, `+refspec`), `reset --hard`, `filter-branch`, `filter-repo`, `add -f`/`--force`; merge commands and merge API calls; production writes: production database URLs, any script call with `--prod` or a reference to `PROD_DATABASE_URL` (for example `scripts/backfill_word_families.py --prod --apply`); commands that print environment secrets; `adb` commands against a physical device whose serial is not in the local allow list. Database-writing scripts with `--apply` against the local database are not blocked but ask for confirmation | < 200 ms |
| `PostToolUse` | `Edit\|Write`, one handler per tool and path with `if`: `Edit(backend/**/*.py)`, `Write(backend/**/*.py)`, `Edit(scripts/**/*.py)`, `Write(scripts/**/*.py)` | `ruff format` and `ruff check --fix` on the edited file | < 2 s |
| `PostToolUse` | `Edit\|Write`, one handler per tool with `if`: `Edit(**/res/values*/strings.xml)`, `Write(**/res/values*/strings.xml)` | `python scripts/check_ui_strings.py`; report missing locales to the agent | < 5 s |
| `Stop` | — | If backend files changed and no check ran in the session, remind the agent to run `ci_check.py` before claiming completion | < 1 s |
| `SessionStart` | — | Read the epic/feature/task ID from the branch name and print the linked task document path; warn when the session starts on `main` | < 500 ms |
| `Notification` | — | Windows desktop notification when the agent waits for input or approval | < 500 ms |
| `ConfigChange` | — | Append a line to an ignored local log when settings change during a session | < 200 ms |

Hook matchers select tools by name; the edited path is filtered by the handler's `if` field, which holds exactly one permission rule, so each path pattern has its own handler. `if` filtering is best effort, which is acceptable for formatting and reporting; blocking rules live in permissions and in the shell guard, which always runs for both shell tools.

The allowed `adb` device serials are machine-readable: an `env` entry (`VOCABULARIO_ADB_ALLOWED_SERIALS`) in the ignored `.claude/settings.local.json`. `CLAUDE.local.md` only mentions it, so the hook never parses prose.

The guard's patterns (secret paths, production flags, database-writing scripts, Git forms) are kept in one data file next to the hook, so a new production-capable script is added in one place; [F-009](../F-009-repository-cleanup/README.md) stage 2 lists such scripts in `scripts/README.md`.

Hook scripts live in `.claude/hooks/` as small Python scripts (Python is already required by the backend), so they work in PowerShell, Git Bash and CI.

## Sandboxing and devcontainer (decision deferred)

OS-level sandboxing is not available on native Windows. Until unattended runs (`/batch`, workflows) are used on this machine, isolation comes from worktrees, deny rules and the hooks above. A devcontainer with PostgreSQL and JDK 17 is introduced when unattended local runs start; it also gives CI parity. The trigger is recorded here and reviewed in [F-008](../F-008-adoption-and-measurement/README.md).

## Scope

- The permission rules (for both shell tools) and hook scripts above, tested on Windows with the `Bash` and `PowerShell` tools.
- A short section in `CLAUDE.md` explaining that these rules exist and why.

## Out of scope

- Organisation-wide managed settings.
- Hooks that run the full test suite on every edit.

## Acceptance criteria

1. Reading `.env`, `backend/.env`, a `.env.*` file that is not a `*.example` template, a file in `.local/` or a file in `android/keystore/` is refused by configuration through the Read tool, through a directory-wide `Grep` (`path="."`, `glob=".env.*"`) and through shell commands in both shell tools (for example `cat .env`, `Get-Content .env`); the transcript shows a permission denial or a hook block, not a polite refusal.
2. A mutating Railway command is denied in both shell tools; `railway status` asks for confirmation.
3. Editing a Python file and creating one with `Write` both leave it formatted according to `ruff` without an explicit request.
4. Adding a key to one `strings.xml`, by editing it or by rewriting it with `Write`, makes the hook report the missing locales in the same turn.
5. Each hook stays within its time budget on the maintainer's machine (measured 10 times).
6. `/status` shows the project settings loaded; `/hooks` lists all hooks.
7. Starting a session on a task branch prints the task document path; starting on `main` prints a warning.
8. The permission mode policy is in `CLAUDE.md`, and no project file enables `bypassPermissions`.
9. `git push -f`, `git push origin main --force`, `git reset HEAD --hard`, `git -C . add --force <file>`, `python scripts/backfill_word_families.py --prod --apply`, `gh pr merge --auto` and a `gh api` merge call are blocked in both shell tools; reading `.env.example` and `.env.e2e.example` is allowed.

## Verification

A scripted manual test list with the nine cases above, executed in a fresh session; results recorded in this README before `done`.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) (settings file and `CLAUDE.md` exist).

# E-007/F-002 · Guardrails: permissions and hooks

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

The project's hard rules are written as prose. An agent that misses or forgets a sentence can read a secret, run a production command or leave the locales inconsistent. Instructions in `CLAUDE.md` are advisory; configuration is not.

## Outcome

Rules that must never be broken are enforced by Claude Code permissions and hooks. Routine quality actions (formatting, fast checks) happen automatically.

## Proposed design

### Permissions (`.claude/settings.json`)

| Rule | Type | Reason |
|---|---|---|
| Read or edit `.env`, `.env.*` except `*.example` | `deny` | Secrets never enter agent context ([CONTRIBUTING.md](../../../../../CONTRIBUTING.md)) |
| Read `android/keystore/**` contents | `deny` | Signing material is not agent input |
| `railway up`, `railway run`, `railway variables --set`, `railway down` and other mutating Railway commands | `deny` | Production changes require a separate order |
| `railway status`, `railway logs`, `railway deployment list` | `ask` | Read-only, but production context |
| `git push --force*`, `git reset --hard`, `git filter-*`, `git add -f` | `deny` | No history rewriting or adding ignored files without agreement |
| `git push`, `gh pr create` | `ask` | Outward-facing actions stay confirmed |
| `python scripts/ci_check.py`, `uv run …pytest`, `ruff`, `gradlew.bat :app:testDebugUnitTest/lintDebug/assembleDebug`, `git status/diff/log`, `gh pr view/checks` | `allow` | Safe, frequent verification commands |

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
| `PreToolUse` | Bash | Block commands that reference production database URLs or print environment secrets; block `adb` commands against a physical device unless allowed in `CLAUDE.local.md` | < 200 ms |
| `PostToolUse` | Edit/Write on `backend/**/*.py`, `scripts/**/*.py` | `ruff format` and `ruff check --fix` on the edited file | < 2 s |
| `PostToolUse` | Edit/Write on `**/res/values*/strings.xml` | `python scripts/check_ui_strings.py`; report missing locales to the agent | < 5 s |
| `Stop` | — | If backend files changed and no check ran in the session, remind the agent to run `ci_check.py` before claiming completion | < 1 s |
| `SessionStart` | — | Read the epic/feature/task ID from the branch name and print the linked task document path; warn when the session starts on `main` | < 500 ms |
| `Notification` | — | Windows desktop notification when the agent waits for input or approval | < 500 ms |
| `ConfigChange` | — | Append a line to an ignored local log when settings change during a session | < 200 ms |

Hook scripts live in `.claude/hooks/` as small Python scripts (Python is already required by the backend), so they work in PowerShell, Git Bash and CI.

## Sandboxing and devcontainer (decision deferred)

OS-level sandboxing is not available on native Windows. Until unattended runs (`/batch`, workflows) are used on this machine, isolation comes from worktrees, deny rules and the hooks above. A devcontainer with PostgreSQL and JDK 17 is introduced when unattended local runs start; it also gives CI parity. The trigger is recorded here and reviewed in [F-008](../F-008-adoption-and-measurement/README.md).

## Scope

- The permission rules and hook scripts above, tested on Windows (PowerShell and Git Bash).
- A short section in `CLAUDE.md` explaining that these rules exist and why.

## Out of scope

- Organisation-wide managed settings.
- Hooks that run the full test suite on every edit.

## Acceptance criteria

1. Asking an agent to read `.env` is refused by configuration; the transcript shows a permission denial, not a polite refusal.
2. A mutating Railway command is denied; `railway status` asks for confirmation.
3. Editing a Python file leaves it formatted according to `ruff` without an explicit request.
4. Adding a key to one `strings.xml` makes the hook report the missing locales in the same turn.
5. Each hook stays within its time budget on the maintainer's machine (measured 10 times).
6. `/status` shows the project settings loaded; `/hooks` lists all hooks.
7. Starting a session on a task branch prints the task document path; starting on `main` prints a warning.
8. The permission mode policy is in `CLAUDE.md`, and no project file enables `bypassPermissions`.

## Verification

A scripted manual test list with the eight cases above, executed in a fresh session; results recorded in this README before `done`.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md) (settings file and `CLAUDE.md` exist).

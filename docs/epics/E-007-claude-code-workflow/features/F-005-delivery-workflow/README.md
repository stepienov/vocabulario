# E-007/F-005 · Delivery workflow and CI review

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

There is no agreed sequence from task to merged PR when working with agents. Plans are not recorded, checks are run when remembered, parallel work collides in one working tree and the PR does not show how the change was verified.

## Outcome

Every change follows the same loop, and the PR carries the evidence.

## The loop

| Step | How | Evidence |
|---|---|---|
| 1 · Plan | Start in plan mode. Read the task document (or the bug issue for a small defect) and the code; propose the approach, affected files and checks. The owner approves or corrects the plan. | Plan summary added to the task document or the PR description |
| 2 · Isolate | Implement in a dedicated branch, using a worktree (`claude --worktree <name>`) when another session is active | Branch name follows the existing convention (`feat/`, `fix/`, `docs/` + epic ID) |
| 3 · Implement | Small commits; skills from [F-003](../F-003-project-skills/README.md); context reset (`/clear`) between unrelated tasks | Commits with `Co-Authored-By` trailer for the agent |
| 4 · Verify | Run `ci_check.py` and the Android checks that apply; a failing test first when fixing a bug; check server-rendered pages in a browser when `public_web` or `admin_ui` changes; a `/goal` condition states the task's definition of done | Command, result and environment in the PR; screenshots for page changes |
| 5 · Review | `/simplify`, then the review matrix below; fix or justify each finding | Findings table in the PR: fixed / not applicable with reason |
| 6 · PR | Open the PR with the template (or `/ship`); CI runs; Claude review in GitHub Actions comments on the diff; `/steward` watches CI, conflicts and comments | PR template filled in; CI green |
| 7 · Merge | Human decision only | — |

## Definition of done with `/goal`

Each task session sets a `/goal` condition derived from the task's acceptance criteria, at minimum: required checks pass, evidence is recorded in the task document, and the status in the document matches the parent index. A separate evaluator model checks the condition after each turn, so "done" is not self-declared.

## Review matrix

| Change touches | Review |
|---|---|
| Any code | `/code-review` and the matching [F-004](../F-004-specialised-subagents/README.md) subagents |
| Authentication, accounts, account deletion, `public_web`, `admin_ui` | additionally `/security-review` |
| LLM calls or prompts | additionally `llm-cost-reviewer` |
| LSP manifests or inflection | additionally `lsp-linguist` |
| Very large or cross-cutting PRs (for example F-009 stage 4, E-006 integration) | additionally Ultrareview or the `pr-deep-review` workflow ([F-011](../F-011-multi-agent-workflows/README.md)) |
| Guardrail configuration: `.claude/settings.json`, `.claude/hooks/`, `.github/workflows/` | CI review: these files enforce the rules in [F-002](../F-002-guardrails-and-hooks/README.md) and are treated as code |
| Documentation only, including skill and agent definitions | `docs-steward`; no CI review |

## CI review

- Install the Claude GitHub App and add a workflow that reviews PRs touching `backend/`, `android/`, `scripts/`, `.claude/settings.json`, `.claude/hooks/` or `.github/workflows/`.
- Documentation-only PRs get no CI review by design. They are covered by `docs-steward` before the PR, by the deterministic checks from [F-009](../F-009-repository-cleanup/README.md) stage 1 on every PR, and by the weekly steward ([F-010](../F-010-repository-steward/README.md)).
- The workflow reads `CLAUDE.md`, has read-only repository permissions plus PR comments, and runs with capped turns and a timeout.
- **Fork PRs:** the automatic review runs only for PRs whose head branch is in this repository (`github.event.pull_request.head.repo.full_name == github.repository`). GitHub does not pass secrets to `pull_request` runs from forks, and `pull_request_target` is not used, because it would expose the credential to a run that could execute PR-owned code, hooks or settings. A fork PR is reviewed by the owner in a local session, from a trusted checkout.
- The credential is stored in repository secrets and shared with [F-010](../F-010-repository-steward/README.md) (decision D-008): a Claude subscription OAuth token (`CLAUDE_CODE_OAUTH_TOKEN`, generated with `claude setup-token`, passed as `claude_code_oauth_token`). Runs have capped turns and a timeout.
- Claude review replaces Copilot review (decision D-007); the Copilot instructions file is reduced to a pointer.
- `@claude` mentions in issues and PRs are enabled for questions, analysis and review comments, with the same read-only permissions. The workflow runs only when the commenter is the repository owner: on a public repository anyone can open an issue, and an open trigger would spend the credential. Implementation from an issue (pushing a branch and opening a PR) is out of scope for the first version and happens in local sessions; a separate workflow with its own permissions (branch push only, never `main`, no merge, capped turns, owner-only trigger) is the trigger-based follow-up.

## Work tracking (decision D-018)

Each kind of work has one source of truth; nothing is tracked twice by hand.

| Work | Source of truth | Status lives in |
|---|---|---|
| Epics, features, tasks | `docs/epics/` | The document header and the parent index ([zasady.md](../../../zasady.md)) |
| Bugs | GitHub Issues from the bug template | The issue; closed by the PR with `Fixes #N` |
| Steward reports | GitHub Issues with the `steward` label | The issue ([F-010](../F-010-repository-steward/README.md)) |
| Work in progress | Pull requests | The PR and its CI |

A **GitHub Projects board** is a view over issues and PRs, filled by the board's built-in workflows rather than by hand:

| Column | Contents | Moved by |
|---|---|---|
| Backlog | New bug issues | Auto-add on issue creation |
| Accepted | Bugs accepted for fixing (`accepted` label; not `ready`, which keeps its meaning from [zasady.md](../../../zasady.md)) | The owner (the acceptance decision) |
| In progress | Issues with a linked PR | PR linked to the issue |
| In review | Open PRs | Auto-add on PR creation |
| Done | Closed issues, merged PRs | Issue closed, PR merged |

Tasks from `docs/epics/` do not get board cards: the epic registry and feature indexes are their board, and a task appears on the board through its PR. PR titles keep the conventional-commit style used so far, `type(scope): summary`. A PR that delivers one task ends the title with its full ID, for example `feat(lsp): map Polish noun forms (E-006/F-005/T-002)`, and names it under "Linked task" in the PR template; an epic- or feature-level PR uses the ID as the scope, as in `docs(E-007): …`; a bug fix links its issue with `Fixes #N`. The board therefore shows all current work while plan status stays only in the repository.

## PR template

`.github/pull_request_template.md` with sections: linked task (full ID), plan summary, checks run with results, review findings and their resolution, risks and rollback, and whether a deploy is involved (backend only).

## Scope

- The documented loop in `CLAUDE.md` (short) and in the way-of-working guide ([F-008](../F-008-adoption-and-measurement/README.md)).
- PR template, GitHub Actions review workflow, `.gitignore` entry for worktrees.
- The GitHub Projects board with its built-in workflows, the labels `bug`, `accepted` and `steward`, and the PR title convention.

## Out of scope

- Automatic merging or auto-approval.
- One tracking issue per task. With a single maintainer it would duplicate the status kept in the documents. Trigger to revisit: a second regular contributor; that change also requires updating the statuses in [zasady.md](../../../zasady.md).
- Running agents against production.

## Acceptance criteria

1. One complete E-006 task is delivered through all seven steps, and its PR contains every evidence item.
2. The CI review posts comments on a test PR, does not run for documentation-only PRs, and is skipped (not failed) for a PR from a fork.
3. Two sessions can work in parallel worktrees without touching each other's files.
4. The review workflow has no write permission to contents and cannot merge; an `@claude` comment from a non-owner account does not start a run.
5. A PR touching account deletion shows a `/security-review` result in its findings table.
6. A task session ends only after its `/goal` evaluator confirms the definition of done.
7. On the board, a new bug issue appears in Backlog, moves to In progress when a PR links it and to Done when the PR is merged, without a manual move except Accepted.

## Verification

Links to the pilot PR and the test PR recorded in this README.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md), [E-007/F-002](../F-002-guardrails-and-hooks/README.md).
- **Integration:** [E-007/F-003](../F-003-project-skills/README.md), [E-007/F-004](../F-004-specialised-subagents/README.md).
- **Decisions:** D-007 and D-008 in the [epic](../../README.md#decisions).

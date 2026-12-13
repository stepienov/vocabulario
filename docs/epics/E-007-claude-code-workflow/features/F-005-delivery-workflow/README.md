# E-007/F-005 · Delivery workflow and CI review

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

There is no agreed sequence from task to merged PR when working with agents. Plans are not recorded, checks are run when remembered, parallel work collides in one working tree and the PR does not show how the change was verified.

## Outcome

Every change follows the same loop, and the PR carries the evidence.

## The loop

| Step | How | Evidence |
|---|---|---|
| 1 · Plan | Start in plan mode. Read the task document and the code; propose the approach, affected files and checks. The owner approves or corrects the plan. | Plan summary added to the task document or the PR description |
| 2 · Isolate | Implement in a dedicated branch, using a worktree (`claude --worktree <name>`) when another session is active | Branch name follows the existing convention (`feat/`, `fix/`, `docs/` + epic ID) |
| 3 · Implement | Small commits; skills from [F-003](../F-003-project-skills/README.md); context reset (`/clear`) between unrelated tasks | Commits with `Co-Authored-By` trailer for the agent |
| 4 · Verify | Run `ci_check.py` and the Android checks that apply; a failing test first when fixing a bug | Command, result and environment in the PR |
| 5 · Review | Run the relevant [F-004](../F-004-specialised-subagents/README.md) subagents and the local `/code-review`; fix or justify each finding | Findings table in the PR: fixed / not applicable with reason |
| 6 · PR | Open the PR with the template; CI runs; Claude review in GitHub Actions comments on the diff | PR template filled in; CI green |
| 7 · Merge | Human decision only | — |

## CI review

- Install the Claude GitHub App and add a workflow that reviews PRs touching `backend/`, `android/` or `scripts/`.
- The workflow reads `CLAUDE.md`, has read-only repository permissions plus PR comments, and runs with capped turns and a timeout.
- The credential is stored in repository secrets; which credential and what budget is decision **Q-002** in the [epic](../../README.md#decisions).
- Whether Copilot review stays is decision **Q-001**.

## PR template

`.github/pull_request_template.md` with sections: linked task (full ID), plan summary, checks run with results, review findings and their resolution, risks and rollback, and whether a deploy is involved (backend only).

## Scope

- The documented loop in `CLAUDE.md` (short) and in the way-of-working guide ([F-008](../F-008-adoption-and-measurement/README.md)).
- PR template, GitHub Actions review workflow, `.gitignore` entry for worktrees.

## Out of scope

- Automatic merging or auto-approval.
- Running agents against production.

## Acceptance criteria

1. One complete E-006 task is delivered through all seven steps, and its PR contains every evidence item.
2. The CI review posts comments on a test PR and does not run for documentation-only PRs.
3. Two sessions can work in parallel worktrees without touching each other's files.
4. The review workflow has no write permission to contents and cannot merge.

## Verification

Links to the pilot PR and the test PR recorded in this README.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md), [E-007/F-002](../F-002-guardrails-and-hooks/README.md).
- **Integration:** [E-007/F-003](../F-003-project-skills/README.md), [E-007/F-004](../F-004-specialised-subagents/README.md).
- **Blocked by:** decisions Q-001 and Q-002.

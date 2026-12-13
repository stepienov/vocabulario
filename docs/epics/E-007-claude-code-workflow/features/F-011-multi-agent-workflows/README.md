# E-007/F-011 · Multi-agent workflows

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Some work in this repository is too wide for one session and too structured to improvise each time. The [repository audit of 13 December 2026](../../sources/repository-audit-2026-12-13.md) needed five parallel reviewers and a verification pass; it was orchestrated by hand and cannot be repeated identically. E-006 work spans 16 languages with the same checks per language. Large mechanical changes (for example normalising headers across 92 epic documents) are error-prone when done file by file in one context.

## Outcome

Repeatable multi-agent processes are saved in the repository as Claude Code workflows, with a clear rule for when to use a workflow, `/batch`, a subagent or a normal session.

## Proposed workflows

| Workflow | Fan-out | Output | Used by |
|---|---|---|---|
| `repo-audit` | One reviewer per area (privacy, general docs, epic docs, backend, Android/scripts/CI), then verification of each finding | Dated audit report in the format of the 13 December audit | [F-010](../F-010-repository-steward/README.md) monthly deep run in a local owner session (security findings stay private); before closing an epic |
| `language-audit` | One agent per language for a given part of speech or grid, then a consolidation step | Per-language findings for E-006 review | E-006 quality work |
| `pr-deep-review` | One reviewer per changed area plus the matching [F-004](../F-004-specialised-subagents/README.md) subagents, then adversarial verification | Verified findings table for the PR | Large PRs before opening, as an alternative to Ultrareview |

## When to use what

| Situation | Tool |
|---|---|
| One focused question or review | Subagent |
| Many independent, structured checks with verification | Workflow |
| One mechanical change applied to many files, each unit independently reviewable | `/batch` |
| Normal feature work | One session with the [F-005](../F-005-delivery-workflow/README.md) loop |

## Scope

- The three workflows above in `.claude/workflows/`, each with a short description of inputs, outputs and cost.
- The decision table in the way-of-working guide ([F-008](../F-008-adoption-and-measurement/README.md)).

## Out of scope

- Workflows with write access to production or that open PRs without human review.
- Running workflows on a schedule (scheduling is F-010).

## Acceptance criteria

1. `repo-audit` reproduces the structure of the 13 December audit on the current `main` and verifies every reported finding.
2. `language-audit` runs for at least three languages and produces one consolidated report.
3. Each workflow records its agent count and plan usage in the run output; a run stays within the cap agreed in F-008.
4. The decision table is in the guide and is referenced from `CLAUDE.md`.

## Verification

Links to one run of each workflow recorded in this README.

## Open decisions

None at `draft`. The cost cap per run is set together with the measures in F-008.

## Dependencies

- **Start:** [F-004](../F-004-specialised-subagents/README.md) (subagents reused by the workflows).
- **Integration:** [F-010](../F-010-repository-steward/README.md) uses `repo-audit` for its monthly deep run.

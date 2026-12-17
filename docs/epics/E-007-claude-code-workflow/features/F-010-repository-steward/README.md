# E-007/F-010 · Repository steward: recurring clarity and context review

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

The [audit of 13 December 2026](../../sources/repository-audit-2026-12-13.md) showed how a repository drifts when nobody watches for it: documentation written before implementation and never updated, code left by withdrawn features, duplicated helpers, stale agent instructions. A one-off cleanup ([F-009](../F-009-repository-cleanup/README.md)) fixes today's state, but the same forces continue with every change. Agent-assisted development makes this worse: agents produce text and code quickly, and every stale fact in the repository becomes wrong context for the next agent.

## Outcome

A dedicated **repository steward** subagent reviews the repository on a regular schedule and after large changes. It looks for drift that deterministic checks cannot see, reports it with evidence, and proposes fixes as small PRs for human review. The AI context of the project (`CLAUDE.md`, rules, skills, agents, documentation) stays accurate, concise and consistent with the code.

## Two layers

| Layer | What it catches | Runs | Owner |
|---|---|---|---|
| Deterministic checks | Broken links and anchors, epic header/status/index mismatches, `.env.example` vs `Settings`, `ruff`, string and locale checks, document size limits | Every PR in CI | [F-009](../F-009-repository-cleanup/README.md) stage 1 |
| Steward subagent | Semantic drift: documents that describe code incorrectly, dead or unreachable code, duplicated logic, contradictions between documents, outdated "today" statements, leftovers of withdrawn features, private information, bloated or contradictory AI context | Scheduled and on demand | This feature |

The steward never repeats what a deterministic check already enforces. When it finds the same kind of problem twice, it proposes a deterministic check for it.

## Steward responsibilities

1. **Truth of documentation.** Sample file paths, functions, endpoints, settings and commands referenced in `docs/`, `README.md`, `CONTRIBUTING.md` and agent instructions, and verify them against the code. Prioritise documents changed since the last run and documents linked from `CLAUDE.md`.
2. **AI context health.** Check `CLAUDE.md` and `.claude/rules/` for size, contradictions, duplicated rules, instructions that no longer match the code, and rules that should be hooks. Check that skills and agents still reference existing scripts and paths.
3. **Dead code and leftovers.** Find unreferenced modules, functions, settings, dependencies, screens and scripts; leftovers of features marked `cancelled`; generated files without a header.
4. **Duplication and inconsistency.** Find logic implemented in several places (for example backend vs Android sets), contradictory values across documents (hostnames, counts, limits), and two ways of doing the same task.
5. **Documentation rules.** Status semantics from [zasady.md](../../../zasady.md) that need judgement (for example `done` without evidence), sources acting as a second backlog, documents that outgrew their purpose.
6. **Work-tracking consistency.** A task `in_progress` with no commits on its branch and no PR activity for 14 days (stale work; a task without a PR is normal during F-005 steps 2–5), a merged PR whose task is not updated, a PR without a task ID (title or "Linked task") or `Fixes #N`, a bug issue without a label or stale in Accepted ([F-005](../F-005-delivery-workflow/README.md#śledzenie-pracy-decyzja-d-018)).
7. **Privacy.** Personal data, machine-specific paths, production identifiers or budgets entering public files.

## Proposed design

- **Agent definition:** `.claude/agents/repo-steward.md`. Read-only tools (Read, Grep, Glob, and Bash limited to read-only Git commands and the existing check scripts). No Edit or Write; fixes are made in a separate, normal session.
- **Inputs per run:** the diff since the last run, the list of documents linked from `CLAUDE.md`, the previous findings and the accepted exceptions, so known findings are not repeated.
- **State between runs:** a GitHub Actions runner starts empty, so state lives only in places that persist. The last steward issue (found through `gh` by its `steward` label) records the baseline commit SHA and the findings of that run. Accepted exceptions live in a committed file, `.claude/steward/exceptions.md`, so accepting one is a reviewed change. Each run restores both before it starts. Actions artifacts and cache are not used as the store, because they expire.
- **Output:** a dated Markdown report with findings (severity, location, evidence, proposed action), the exceptions applied, and proposed new deterministic checks. The report is the body of a new GitHub issue with the `steward` label, which also carries the baseline commit SHA for the next run; the previous steward issue is linked.
- **Confidential findings:** security and privacy findings (a possible vulnerability, a leaked secret or personal data) never appear in the public issue or in the public Actions log. The scheduled run does not print its transcript; the public report states only how many findings were withheld and that the owner should run `/repo-review` locally. The owner reviews them in a local session and files real ones as a private advisory ([F-003](../F-003-project-skills/README.md#zgłoszenia-błędów)).
- **Cadence:**
  - weekly scheduled run;
  - on demand through a skill (`/repo-review`) before a release or after a large merge;
  - the relevant parts run as part of the pre-PR review in [F-005](../F-005-delivery-workflow/README.md) for PRs that touch documentation or agent configuration.
- **Scheduling mechanism (decision D-014):** a GitHub Actions workflow on a weekly cron plus `workflow_dispatch`, running Claude Code headless with read-only repository permissions and permission to open an issue. The configuration is versioned in the repository and its logs are auditable. Cloud scheduled tasks are not used: they are a research preview tied to a personal account and not visible in the repository.
- **Instruction audit:** each run includes `/doctor prompt-audit` for `AGENTS.md`, `CLAUDE.md`, rules and skills.
- **Deep run:** once a month the owner runs the `repo-audit` workflow from [F-011](../F-011-multi-agent-workflows/README.md) in a local session instead of the weekly sample. It includes the defect review that found audit finding 1.2, so its findings reach the owner first; only a sanitised summary goes into a public steward issue.
- **Proposed work:** the steward may propose new tasks or bug issues in its report. It does not create them: documents are written with the specification skills from [F-003](../F-003-project-skills/README.md) only when the maintainer accepts a proposal, so the backlog does not grow by itself.
- **Follow-up:** the maintainer triages the issue; accepted findings are fixed in small PRs that follow the normal delivery loop. The steward does not open PRs that change code by itself in the first version.
- **Guardrails:** no production access, no secrets, no merging. Weekly run on a mid-size model with about 30 turns and a 20-minute timeout; the monthly deep run on the largest model. The credential is shared with F-005 (decision D-008).

## Relationship to other features

- [F-004](../F-004-specialised-subagents/README.md) `docs-steward` checks a single PR's documents against the rules. The repository steward reviews the whole repository over time. The two share the documentation rules; they are not merged, because their inputs and cadence differ.
- [F-008](../F-008-adoption-and-measurement/README.md) uses steward reports as one of the measures: findings per run should fall after F-009 and stay low.

## Scope

- The steward agent, the `/repo-review` skill, the scheduled run, the report format and the triage procedure.
- A first baseline run after F-009 is `done`.

## Out of scope

- Autonomous code changes or PRs from the scheduled run.
- Security penetration testing and dependency vulnerability scanning (covered by GitHub tooling, not by this agent).

## Acceptance criteria

1. The steward runs on a schedule without a human starting it and produces a report and an issue.
2. On a seeded branch containing a stale document reference, an unreferenced function, a duplicated constant and a contradictory hostname, the steward reports all four with locations.
3. A finding accepted as an exception in `.claude/steward/exceptions.md` is not reported again in the next scheduled run, which starts on a fresh runner.
4. A run stays within the agreed turn and cost cap and has no write access to repository contents.
5. On a seeded branch containing a fake secret, the scheduled run withholds the finding: the public issue shows only the count, and the Actions log does not contain the finding.
6. After four weekly runs, at least one recurring finding type has been turned into a deterministic check.

## Verification

Seeded-branch tests for criteria 2 and 5; links to the first four reports and issues; cost per run recorded in this README.

## Decisions

| ID | Decision |
|---|---|
| D-014 | GitHub Actions weekly cron (Monday morning) plus manual dispatch and a run after each epic is closed; caps as listed under guardrails; monthly deep run with `repo-audit` in a local owner session, because it may surface security findings |

## Dependencies

- **Start:** [F-009](../F-009-repository-cleanup/README.md) stage 1 (deterministic checks) and [F-001](../F-001-repository-foundation/README.md) (`CLAUDE.md` to check).
- **Integration:** [F-004](../F-004-specialised-subagents/README.md) (agent conventions), [F-005](../F-005-delivery-workflow/README.md) (CI credential, decision D-008), [F-011](../F-011-multi-agent-workflows/README.md) (`repo-audit` workflow).

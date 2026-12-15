# E-007 · Professional agentic workflow with Claude Code

**Status:** `draft` · **Priority:** next, ahead of further E-006 implementation · **Owner:** product owner and sole maintainer · **Start date:** 13 December 2026

> This epic is still in English. Under decision D-019 the repository documentation is Polish; the epic is translated in [F-012](./features/F-012-polish-documentation/README.md) stage 2. The epic → feature → task rules in [zasady.md](../zasady.md) apply.

## Problem

Until 13 December 2026 AI-assisted work on Vocabulario was **steered by hand**. The maintainer worked in VS Code and directed models and agents prompt by prompt: GitHub Copilot (58 co-authored commits on `main`), Cursor Agent (8 commits) and ad-hoc chat sessions. Useful AI context exists, such as [`.github/copilot-instructions.md`](../../../.github/copilot-instructions.md) in Git and two local, untracked `.cursor/rules/*.mdc` files, but it is scattered, tool-specific and advisory only.

Consequences visible in the repository today:

- **Rules live in people's heads or in prose.** "Production changes need a separate order", "never read `.env`", "every `strings.xml` key exists in 17 locales", "Android changes do not deploy on Railway" are written down, but nothing enforces them while an agent works.
- **Repeated procedures are re-explained every session.** Starting the local API for the emulator, adding a UI string to 17 locales, creating or closing a task according to [zasady.md](../zasady.md) and building the APK are retyped or pasted into prompts.
- **Verification depends on remembering to ask.** [`scripts/ci_check.py`](../../../scripts/ci_check.py) and the Android Gradle checks exist, but an agent is not systematically required to run them and show evidence before saying "done".
- **Review is a single pass.** Copilot review on the PR is the only automated reviewer. Domain risks such as extra LLM calls, N+1 queries, LSP grid correctness and the `learnable` ≠ `ready` invariant need specialised attention.
- **One session does everything sequentially.** Research, planning, implementation and review all share one context, which fills up and drifts on large epics such as E-006.
- **The history does not show how the work was done.** Commits show the result, not the plan, the checks run or the review findings.

## Outcome

From 13 December 2026 Vocabulario is developed with **Claude Code as the primary agentic environment**, configured in the repository according to the current official Claude Code practices ([references](./sources/references-2026-12-13.md)):

1. **Context as code.** A concise, shared `CLAUDE.md`, path-scoped rules and personal overrides kept out of Git replace scattered, tool-specific instructions.
2. **Guardrails that cannot be forgotten.** Permissions and hooks enforce the non-negotiable rules deterministically instead of relying on prose.
3. **Procedures as skills.** Recurring multi-step procedures become versioned, invocable skills.
4. **Specialised subagents.** Research and domain review run in focused subagents with their own context and tool limits.
5. **A defined delivery loop.** Every change follows plan → isolated implementation → verification with evidence → multi-angle review → PR with traceable authorship.
6. **Integration and orchestration.** Saved multi-agent workflows handle wide, structured work; a project MCP server for LSP manifests and inflection sources and Claude Agent SDK tooling are designed and parked until a measured need triggers them (D-016).
7. **Documented and measurable.** The way of working is described in the repository and its effect is measured.
8. **A clean, truthful baseline that stays clean.** The repository is cleaned of drift, dead code and contradictions before the context is written, and a recurring steward review keeps code, documentation and AI context accurate.

## Audience

- **The maintainer**, who stops re-explaining the project and steering every step by hand.
- **Future contributors and reviewers**, who get the same rules, tools and checks from the repository on day one.
- **Product quality**, protected by enforced invariants and specialised review.

## Success measures

Thresholds are proposed here and confirmed in [E-007/F-008](./features/F-008-adoption-and-measurement/README.md) before the epic moves to `ready`.

| Measure | Baseline (13 Dec 2026) | Target |
|---|---|---|
| Non-negotiable rules enforced by permissions or hooks, not prose only | 0 | All rules listed in [F-002](./features/F-002-guardrails-and-hooks/README.md) |
| Recurring procedures available as skills | 0 | At least 5 ([F-003](./features/F-003-project-skills/README.md)) |
| New epics, features and tasks drafted by a specification skill and accepted after owner review | 0 (all written by hand) | Every new specification after F-003 is `done`; the share needing major rework is measured in F-008 |
| PRs whose description records the plan, the checks run and their result | Not tracked | 100% of PRs opened after F-005 is `done` |
| PRs reviewed by at least one project subagent before opening | 0 | 100% of code PRs after F-004 is `done` |
| CI failures on first push caused by checks that could have run locally | Not tracked | Measured for 4 weeks, then a reduction target is set |
| Audit findings open (see [audit](./sources/repository-audit-2026-12-13.md)) | All sections 1–4 | 0 open without a recorded reason (F-009) |
| Steward findings per weekly run | No steward | Falling after F-009, then stable at a low level agreed in F-008 (F-010) |
| Tool-specific instruction files with duplicated rules | 3 (Copilot in Git, 2 × Cursor local only) | 1 source of truth, other tools point to it |
| Maintained Markdown documents not in Polish, apart from the exceptions in F-012 | 18 (16 in E-007, 2 others) | 0 (F-012) |

## Scope

- Repository configuration for Claude Code: `CLAUDE.md`, `.claude/rules/`, `.claude/settings.json`, `.claude/skills/`, `.claude/agents/` and hooks; MCP configuration when F-006 is resumed.
- Migration of existing Copilot and Cursor instructions to one source of truth.
- The delivery workflow: planning, worktrees, verification, local and CI review, PR conventions.
- A project MCP server exposing read-only project knowledge and an evaluation of the Claude Agent SDK, both designed and `parked` until their triggers are met (D-016).
- A cleanup of the repository and documentation based on the [audit of 13 December 2026](./sources/repository-audit-2026-12-13.md), including the defects it found.
- A recurring steward review of repository clarity and AI context.
- Saved multi-agent workflows for wide, structured work.
- Every Claude Code capability assessed against a real project need, as recorded in the [capability map](./sources/claude-code-capability-map-2026-12-13.md).
- Documentation of the way of working and measurement of its effect.
- One documentation language, Polish, with a shared glossary and a check that keeps it (D-019, [F-012](./features/F-012-polish-documentation/README.md)).

## Out of scope

- New application behaviour. Product epics keep their own scope. The cleanup in [F-009](./features/F-009-repository-cleanup/README.md) removes dead code and fixes only the defects listed in the audit.
- Replacing OpenAI as the runtime LLM provider of the backend. Any change of the production provider requires a separate cost and product decision.
- Agents with write access to production (Railway, production database, Google Play Console). Production operations keep requiring a separate order, as stated in [CONTRIBUTING.md](../../../CONTRIBUTING.md).
- Committing secrets, machine-specific paths or personal settings.
- Automatic merging. Agents may open PRs; merging stays a human decision.

## Features

| Full ID | Feature | Status |
|---|---|---|
| E-007/F-001 | [Repository foundation: context and settings](./features/F-001-repository-foundation/README.md) | `draft` |
| E-007/F-002 | [Guardrails: permissions and hooks](./features/F-002-guardrails-and-hooks/README.md) | `draft` |
| E-007/F-003 | [Project skills](./features/F-003-project-skills/README.md) | `draft` |
| E-007/F-004 | [Specialised subagents](./features/F-004-specialised-subagents/README.md) | `draft` |
| E-007/F-005 | [Delivery workflow and CI review](./features/F-005-delivery-workflow/README.md) | `draft` |
| E-007/F-006 | [Project MCP server](./features/F-006-project-mcp-server/README.md) | `parked` |
| E-007/F-007 | [Claude Agent SDK developer tooling](./features/F-007-agent-sdk-tooling/README.md) | `parked` |
| E-007/F-008 | [Adoption, documentation and measurement](./features/F-008-adoption-and-measurement/README.md) | `draft` |
| E-007/F-009 | [Repository and documentation cleanup](./features/F-009-repository-cleanup/README.md) | `in_progress` |
| E-007/F-010 | [Repository steward: recurring clarity and context review](./features/F-010-repository-steward/README.md) | `draft` |
| E-007/F-011 | [Multi-agent workflows](./features/F-011-multi-agent-workflows/README.md) | `draft` |
| E-007/F-012 | [Jeden język dokumentacji: polski](./features/F-012-polish-documentation/README.md) | `in_progress` |

Feature numbers do not express order (see [zasady.md](../zasady.md)); the order is the rollout plan below.

## Rollout plan

The epic is introduced in stages. Each stage is usable on its own and is proven on real work before the next one starts.

| Stage | Features | Proof of value |
|---|---|---|
| 0 · Clean baseline | F-009 stages 0–2, F-012 stages 1–2 | The audit defects are fixed, CI runs the new deterministic checks, the general documentation matches the code and every maintained document is in Polish. F-009 stages 3–5 and F-012 stage 3 continue in parallel with stages 1–2 (D-005, D-019) |
| 1 · Foundation | F-001, F-002 | A fresh Claude Code session knows the project commands and invariants without a briefing, and a blocked action (for example reading `.env`) is refused by configuration |
| 2 · Procedures and review | F-003, F-004 | The next E-006 task uses at least two skills and a subagent review before the PR |
| 3 · Delivery loop | F-005 | The next E-006 task is delivered end to end with the workflow: plan, worktree, checks with evidence, review, PR |
| 4 · Continuous hygiene and orchestration | F-010, F-011 | The steward runs on a schedule and its findings are triaged; the `repo-audit` workflow reproduces the 13 December audit |
| 5 · Integration (parked) | F-006, F-007 | Starts only when the trigger recorded in each feature is met (D-016). Then: an agent answers an LSP or inflection question through the MCP server instead of reading files, and the Agent SDK evaluation has a written decision |
| 6 · Measurement | F-008 | Four weeks of data and a short retrospective in `sources/` |

E-006 work continues as the **pilot workload**: its tasks are used to prove each stage instead of creating artificial examples.

## Dependencies

- **Start:** none. The epic changes tooling and documentation; F-009 also removes dead code and fixes the defects listed in the audit.
- **Integration:** must keep [`scripts/ci_check.py`](../../../scripts/ci_check.py) and [`.github/workflows/ci.yml`](../../../.github/workflows/ci.yml) as the single source of verification commands. Skills and hooks call them; they do not invent parallel checks.
- **Constraints from other epics:** the invariants protected by [E-002](../E-002-szybka-nauka/README.md) (learning stages, import limits, no polling loops) and [E-005](../E-005-wspolna-tresc-kart/README.md) (shared card content) are inputs to `CLAUDE.md`, the guardrails and the review subagents.

## Decisions

Approved:

- **D-001** Claude Code is the primary agentic environment from 13 December 2026. Other assistants may still be used, but they read the same source of truth ([F-001](./features/F-001-repository-foundation/README.md)).
- **D-002** Rules that must never be broken are enforced by permissions or hooks. `CLAUDE.md` explains; configuration enforces.
- **D-003** Agents never get write access to production and never merge PRs.
- **D-004** E-006 is the pilot workload for the rollout.
- **D-005** F-009 stages 0–2 (defects, deterministic checks, general documentation) are done before `CLAUDE.md` is written, so the context describes a truthful baseline. F-009 stages 3–5 continue in parallel with rollout stages 1–2, and `CLAUDE.md` is re-reviewed when F-009 is `done` ([F-001](./features/F-001-repository-foundation/README.md)).
- **D-006** Repository clarity and AI context are reviewed continuously by a steward subagent (F-010), not only once.
- **D-007** Claude review in CI replaces Copilot review; the Copilot instructions file points to the shared source of truth ([F-005](./features/F-005-delivery-workflow/README.md)).
- **D-008** One CI credential serves PR review and the steward: a Claude subscription OAuth token (`CLAUDE_CODE_OAUTH_TOKEN`), which the GitHub Actions documentation supports on Pro, Max, Ultra, Team and Enterprise plans (this repository uses Max). The token is tied to the subscription of the person who generated it; that fits a repository with one maintainer. With more maintainers, or a secret shared across repositories, it is replaced by an API key with a monthly cap. Every run has capped turns and a timeout.
- **D-009** The project MCP server serves only repository data and has no database access. Import jobs and other database content can contain user data, so any database tool needs its own decision with an explicit data boundary ([F-006](./features/F-006-project-mcp-server/README.md)).
- **D-010** Agent SDK tooling is written in Python and reuses backend modules ([F-007](./features/F-007-agent-sdk-tooling/README.md)).
- **D-011** Concrete budgets and supplier pricing are removed from public documents; mechanisms and variable names stay ([F-009](./features/F-009-repository-cleanup/README.md#decisions)).
- **D-012** Unreachable Android screens are deleted ([F-009](./features/F-009-repository-cleanup/README.md#decisions)).
- **D-013** The ephemeral `persist_words = false` mode is removed ([F-009](./features/F-009-repository-cleanup/README.md#decisions)).
- **D-014** The steward runs as a GitHub Actions weekly cron plus manual dispatch, with a monthly deep run in a local owner session. Security and privacy findings never appear in public issues or logs ([F-010](./features/F-010-repository-steward/README.md#decisions)).
- **D-015** A Claude Code capability is adopted only when it solves a named problem in this repository; the [capability map](./sources/claude-code-capability-map-2026-12-13.md) records every adopted, deferred and rejected capability with its reason.
- **D-016** F-006 and F-007 are `parked` under D-015: the need is not yet proven for a single maintainer, and F-006 depends on unmerged E-006 code. Each feature records its trigger to resume; the designs are kept.
- **D-017** Claude writes specifications (epics, features, tasks) and bug reports through the skills in [F-003](./features/F-003-project-skills/README.md); only the owner sets `ready`. Small defects live in GitHub Issues, larger ones become a task or feature in the owning epic. Security-relevant defects are reported privately through GitHub security advisories, never as public issues; an exploitable one is fixed in the advisory's private fork and published with the deploy.
- **D-018** One source of truth per kind of work: specifications and their status in `docs/epics/`, bugs and steward reports in GitHub Issues, work in progress in PRs. A GitHub Projects board is an automatically filled view over issues and PRs, not a second status register; PR titles keep the conventional-commit style and carry the task ID; accepted bugs use the `accepted` label, so `ready` keeps one meaning ([F-005](./features/F-005-delivery-workflow/README.md#work-tracking-decision-d-018)). Revisited when a second regular contributor joins.
- **D-019** Everything a person reads is in Polish: maintained Markdown documents, AI context (`CLAUDE.md`, rules, skills, subagents), templates, new and changed code comments and docstrings, commit and PR descriptions and review comments. Everything a machine or tool reads stays as it is: identifiers, formal tokens (statuses, IDs, commit types), product names; the language versions of the legal texts are out of scope. This replaces the earlier choice of English for E-007; a glossary fixes the terms. Revisited when a second regular contributor joins ([F-012](./features/F-012-polish-documentation/README.md)).
- **D-020** Testerzy dostają wyłącznie podpisaną alfę z `build-alpha.ps1`. Skrypt buildu debug dla testerów (`build-apk.ps1`) jest usunięty, a build debug służy tylko do pracy lokalnej. Skill `tester-apk` z [F-003](./features/F-003-project-skills/README.md) używa tej ścieżki ([F-009](./features/F-009-repository-cleanup/README.md#decisions)).

Former questions Q-001 to Q-004 are resolved by D-007 to D-010. No question blocks the start of the rollout. The following decisions are deliberately deferred, each with an owner and the work it blocks:

| Deferred decision | Owner | Blocks |
|---|---|---|
| Success thresholds | [F-008](./features/F-008-adoption-and-measurement/README.md) | The epic moving to `ready` |
| Cost cap per workflow run | [F-008](./features/F-008-adoption-and-measurement/README.md), with [F-011](./features/F-011-multi-agent-workflows/README.md) | F-011 moving to `ready` |
| Sandboxing and devcontainer | [F-002](./features/F-002-guardrails-and-hooks/README.md) | The first unattended local run (`/batch`, workflows) |
| Resuming F-006 and F-007 | Trigger in each feature (D-016) | Rollout stage 5 |

## Risks

| Risk | Mitigation |
|---|---|
| `CLAUDE.md` grows into a second documentation set and wastes context on every session | Hard size budget and a review rule in F-001; detail goes to skills and scoped rules |
| Hooks slow down every edit or block legitimate work | Fast hooks only on edit; full checks on stop or on demand; measured in F-008 |
| Over-permissive settings let an agent run destructive commands | Deny list for production, force-push and secrets in F-002; reviewed before `ready` |
| Prompt injection through MCP servers or fetched content | Project MCP server (when resumed) is read-only and serves only repository data (D-009); third-party servers need explicit approval |
| Duplicated rules drift between Claude, Copilot and Cursor | One source of truth; other files only point to it (F-001) |
| Cost of CI review on every PR | Decision D-008; review limited to code and guardrail configuration PRs; capped turns and timeout |
| Cleanup conflicts with E-006 work in progress | F-009 stages are small PRs; stage 4 is coordinated with the open E-006 PR |
| The steward produces noise that nobody triages | Accepted exceptions are carried forward; recurring findings become deterministic checks; cadence fixed by D-014 |

## Closing criteria

The epic is `done` when every feature is `done` or explicitly excluded with a reason, the success measures have recorded values, and a retrospective with evidence is stored in [`sources/`](./sources/).

## Sources

- [Baseline of AI-assisted work on 13 December 2026](./sources/baseline-2026-12-13.md)
- [Official Claude Code references used for this epic](./sources/references-2026-12-13.md)
- [Repository audit of 13 December 2026](./sources/repository-audit-2026-12-13.md)
- [Claude Code capability map of 13 December 2026](./sources/claude-code-capability-map-2026-12-13.md)

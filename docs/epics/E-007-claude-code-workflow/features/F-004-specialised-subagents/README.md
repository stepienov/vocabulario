# E-007/F-004 · Specialised subagents

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

One session researches, implements and reviews its own work. Its context fills with file dumps, and a reviewer that shares the implementer's reasoning tends to confirm it. Vocabulario has domain risks that a generic review misses: extra paid LLM calls, N+1 queries, the learning-stage invariants and linguistic correctness of inflection grids.

## Outcome

Focused subagents in `.claude/agents/` handle research and domain review with their own context, limited tools and a fixed output format. They are committed, so every session and contributor gets the same reviewers.

## Proposed subagents

| Agent | Purpose | Tools | Output |
|---|---|---|---|
| `llm-cost-reviewer` | Finds new or duplicated LLM calls, speculative calls that cannot return a result, missing budget accounting, retries without limits | Read, Grep, Glob | Findings with file:line, estimated call impact, severity |
| `backend-invariants-reviewer` | Checks `learnable` ≠ `ready`, import limits, SAVEPOINT and concurrency patterns, N+1 reads, reintroduced polling | Read, Grep, Glob | Findings mapped to the E-002/E-005 contract they break |
| `lsp-linguist` | Reviews LSP manifests and inflection output for a language: grid completeness, labels, forms that should not exist | Read, Grep, Glob, Bash (validation scripts only) | Per-language findings with examples |
| `android-reviewer` | Compose state, Room migrations, offline sync, i18n completeness | Read, Grep, Glob | Findings with file:line |
| `docs-steward` | Checks epic/feature/task documents against [zasady.md](../../../zasady.md): IDs, statuses in header and index, evidence, links | Read, Grep, Glob | List of rule violations |

Model per agent:

| Agent | Model class | Reason |
|---|---|---|
| Search and exploration helpers | Smallest | Wide reads, simple judgement |
| `llm-cost-reviewer`, `backend-invariants-reviewer`, `android-reviewer`, `docs-steward` | Mid | Pattern-based review against written contracts |
| `lsp-linguist` | Largest | Linguistic judgement across 16 languages |

The model is set in each agent's frontmatter and reviewed in [F-008](../F-008-adoption-and-measurement/README.md) against measured quality and plan usage.

Rules for all agents:

- Read-only by default. Only `lsp-linguist` may run the existing validation scripts.
- They receive the diff and the relevant contract, not the implementer's conclusion.
- They report findings; they do not edit files.

## Scope

- The five agents above, with descriptions precise enough for automatic delegation.
- A documented way to run the relevant reviewers in parallel before a PR (used by [F-005](../F-005-delivery-workflow/README.md)).

## Out of scope

- Agents that write code autonomously in the background.
- Replacing human review of product decisions.

## Acceptance criteria

1. `/agents` lists all five agents from the repository.
2. On a seeded test diff that adds a duplicate LLM call, `llm-cost-reviewer` reports it with file and line.
3. On a seeded test diff that marks a card `ready` before examples exist, `backend-invariants-reviewer` reports the broken contract.
4. On a manifest with a missing case for a Polish noun, `lsp-linguist` reports the gap.
5. No agent has Edit or Write tools.
6. Every agent definition sets its model explicitly.

## Verification

The seeded diffs live in a throwaway branch and are not merged. Results are recorded in this README.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Inputs:** contracts in [E-002](../../../E-002-szybka-nauka/README.md), [E-005](../../../E-005-wspolna-tresc-kart/README.md) and grid conventions in [E-006/F-002](../../../E-006-odmiany-z-darmowych-zrodel/features/F-002-siatki-odmian/README.md).

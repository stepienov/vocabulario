# E-007/F-007 · Claude Agent SDK developer tooling

**Status:** `parked` · **Epic:** [E-007](../../README.md)

> **Parked (decision D-016).** Under D-015 a separate SDK tool is not yet needed: the `language-audit` workflow in [F-011](../F-011-multi-agent-workflows/README.md) covers the primary use case interactively. **Trigger to resume:** F-006 is resumed, and the inflection audit must run headless (for example in CI) or repeatedly in a way the workflow does not cover. The design below is kept.

## Problem

Some quality work is repetitive, long-running and well defined: auditing inflection output for many lemmas and 16 languages, checking that LSP manifests match the grid conventions, or triaging a batch of content reports. Doing it interactively costs maintainer time and context; doing it with ad-hoc scripts loses the reasoning an agent can add.

## Outcome

A small developer tool built on the Claude Agent SDK runs a defined audit as a headless agent, uses the project MCP server and subagents, and writes a reviewable report. A written decision records whether the SDK is worth keeping for further tooling.

## Candidate use cases

| Use case | Input | Output | Fit |
|---|---|---|---|
| Inflection quality audit (primary candidate) | Sample of lemmas per language and part of speech | Report of missing, extra or suspicious forms with source, for E-006 review | High: matches E-006 audit work and the planned AI arbitration |
| LSP manifest consistency check | All manifests | Differences from the grid conventions | Medium: partly covered by existing scripts |
| Content report triage | Exported synthetic reports | Proposed category and action per report | Low until beta has real volume |

## Design constraints

- Developer tool only. It is not part of the production backend and does not change the runtime LLM provider (OpenAI).
- Runs locally or in CI on demand; never on a schedule against production data.
- Uses the read-only [project MCP server](../F-006-project-mcp-server/README.md) and the [subagents](../F-004-specialised-subagents/README.md) where they fit.
- Output is a Markdown report in an ignored results folder; findings worth keeping are copied by a human into the relevant epic's `sources/`.
- Cost per run is logged and capped.

## Scope

- One working tool for the primary candidate.
- A decision note: keep, extend or drop the SDK for further tooling, with cost and quality evidence.

## Out of scope

- Production use, user data, automatic edits of manifests or card content.

## Acceptance criteria

1. The tool audits a fixed synthetic sample for at least three languages and produces a report a human can act on.
2. A run stays within the agreed cost cap and logs its cost.
3. The decision note is stored in this epic's `sources/` with the run evidence.

## Dependencies

- **Start:** [E-007/F-006](../F-006-project-mcp-server/README.md) (at least the LSP tools).
- **Decisions:** D-010 (Python, reuses backend modules) and D-016 (parked with the trigger above).

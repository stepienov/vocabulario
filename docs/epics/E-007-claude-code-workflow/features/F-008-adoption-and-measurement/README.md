# E-007/F-008 · Adoption, documentation and measurement

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Configuration alone does not change how work is done. Without a short guide the new tools are forgotten, and without measurement there is no way to tell whether the workflow helps or only adds ceremony.

## Outcome

The way of working is documented in one place, linked from the README, and its effect is measured over four weeks with a written retrospective.

## Deliverables

1. **Way-of-working guide** in `docs/reference/agentic-workflow.md` (Polish, D-019): the loop from [F-005](../F-005-delivery-workflow/README.md), when to use which skill and subagent, how to manage context and parallel sessions, what agents are never allowed to do, and how to extend the setup.
2. **README section** "How this project is developed" with the start date (13 December 2026) and a link to the guide.
3. **Measurement**: the success measures from the [epic](../../README.md#success-measures) collected from PR descriptions, CI history, steward reports and Claude Code OpenTelemetry data (sessions, tokens, cost, tool acceptance) exported to a local collector, for four weeks.
   - The guide also records the model and effort policy, context practices (`/clear` between tasks, `/compact` with a focus, checkpoints and what `/rewind` does not revert) and the decision table from [F-011](../F-011-multi-agent-workflows/README.md).
   - After four weeks the measures may be published as a private dashboard artifact.
4. **Retrospective** in `sources/retrospective-<date>.md`: what worked, what was removed, cost, and changes to the setup.

## Scope

- The guide, the README section, the measurement sheet and the retrospective.
- Confirming the success thresholds before the epic moves to `ready`.

## Out of scope

- External publication of the guide.

## Acceptance criteria

1. The guide exists, is linked from the README and from `CLAUDE.md`, and matches the configuration in the repository.
2. Every success measure has a recorded baseline and a four-week value, with OpenTelemetry as the source for usage and cost.
3. The devcontainer trigger from [F-002](../F-002-guardrails-and-hooks/README.md) is reviewed and its outcome recorded.
4. The retrospective lists at least one change made to the setup because of the data.

## Dependencies

- **Start:** the guide can start with [F-001](../F-001-repository-foundation/README.md); measurement starts when [F-005](../F-005-delivery-workflow/README.md) is in use.

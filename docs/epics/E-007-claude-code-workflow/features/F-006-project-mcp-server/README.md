# E-007/F-006 · Project MCP server

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Agents answer project-specific questions by reading large YAML manifests, source registries and scripts, or by asking the maintainer to paste data. Typical questions during E-006: "which cases does the Polish noun grid require?", "which free source covers Italian adjectives and under which licence?", "what does the inflection index return for this lemma?", "why did this import job fail locally?". Reading raw files for each question wastes context and invites mistakes.

## Outcome

A small, read-only MCP server in the repository exposes project knowledge as typed tools. Agents call a tool and get a precise answer instead of reading files.

## Proposed tools

| Tool | Returns | Source |
|---|---|---|
| `lsp_manifest(lang)` | Parts of speech, tenses, cases, numbers and genders declared for a language | `backend/app/lsp/<lang>/manifest.yaml` through the existing loader |
| `inflection_grid(lang, pos)` | Required fields of the grid for a part of speech | LSP models and E-006 grid conventions |
| `inflection_sources(lang)` | Free sources, coverage and licence notes | Inflection source registry delivered by E-006 and its source catalogue |
| `inflection_lookup(lang, lemma, pos)` | Forms found in the local inflection index, with source | Local inflection index delivered by E-006 |
| `import_job(id)` | Status, items and events of an import job | **Local development database only**, read-only role |

Design rules:

- Python, reusing backend modules (`app.lsp` and the inflection modules delivered by E-006) so there is no second implementation of the rules.
- Read-only. No tool writes files or data.
- Database tools connect only to the local development database with a read-only role; the production URL is never accepted (enforced in code and by [F-002](../F-002-guardrails-and-hooks/README.md)).
- Registered in a committed `.mcp.json` at project scope; configuration without secrets.

## Scope

- The server, its registration and tests for each tool.
- A short usage section in `CLAUDE.md`.

## Out of scope

- Any connection to production.
- Exposing user data. Local data used in tests is synthetic.

## Acceptance criteria

1. `/mcp` shows the server connected in a fresh session.
2. Asked "which cases does the Polish noun grid require?", the agent calls `lsp_manifest` or `inflection_grid` instead of reading the YAML.
3. Each tool has a unit test with synthetic data; `ci_check.py` runs them.
4. A production-looking database URL is rejected with a clear error.
5. The server starts in under 3 seconds on the maintainer's machine.

## Verification

Tests in CI, plus a recorded session for criteria 1 and 2.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Inputs:** [E-006/F-004](../../../E-006-odmiany-z-darmowych-zrodel/features/F-004-darmowe-zrodla/README.md) and [E-006/F-005](../../../E-006-odmiany-z-darmowych-zrodel/features/F-005-mapowanie-form/README.md) for the inflection index and sources. The inflection tools start once that code is merged; the LSP tools can start now.
- **Decision:** D-009: the database tool connects only to the local development database through a dedicated read-only role.

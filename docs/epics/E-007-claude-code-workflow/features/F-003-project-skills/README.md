# E-007/F-003 · Project skills

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Several multi-step procedures are repeated in almost every work session and explained again each time. When a step is forgotten, the result looks finished but is not: the emulator cannot reach the API, a locale is missing, or a task document breaks the numbering rules.

## Outcome

Recurring procedures are versioned skills in `.claude/skills/`. They are invoked by name or picked up automatically when the task matches, and they reuse the existing scripts instead of duplicating logic.

## Proposed skills

| Skill | Trigger | Steps | Reuses |
|---|---|---|---|
| `local-api` | "start the API", "I want to test on the emulator" | Start local PostgreSQL; start the API without stale code; set emulator port forwarding; confirm `/health` from the device side; report what is running and how to stop it | The single backend launcher from [F-009](../F-009-repository-cleanup/README.md) stage 5 (in `scripts/`, using `uv`), values from `CLAUDE.local.md` |
| `new-task` | Creating an epic, feature or task | Find the next free ID; create the folder and file from the template in [zasady.md](../../../zasady.md); add the row to the parent index; set `draft` | [zasady.md](../../../zasady.md) |
| `close-task` | Finishing a task | Run the required checks; record results, build version and environment as evidence; update status in the document and the parent index together; refuse `done` when a required check was skipped | `scripts/ci_check.py`, Gradle checks |
| `ui-string` | Adding or changing a UI text | Add the key to every locale; translate or mark per the existing i18n tooling; run the string check | `scripts/i18n_*.py`, `scripts/check_ui_strings.py` |
| `tester-apk` | Building the tester APK | Run the one tester build chosen in F-009 stage 2; verify package, version and signature with the verifier that matches that build; keep only `dist/Vocabulario.apk` | The tester build path and its verifier from [F-009](../F-009-repository-cleanup/README.md) stage 2. Today there are two paths: `build-apk.ps1` (debug keystore) and `build-alpha.ps1` (separately signed alpha); `scripts/check_alpha_apk.py` verifies only the alpha package and certificate |
| `lsp-language` | Working on a language manifest or inflection grid | Load the manifest rules, validation script and E-006 grid conventions; run LSP sync and validation | `backend/app/lsp/`, `scripts/lsp_sync.py`, E-006 validation scripts once merged |

Each skill has a concise `SKILL.md` (purpose, when to use, steps, definition of done) and keeps long reference material in supporting files next to it.

## Scope

- The six skills above, starting with `local-api`, `new-task` and `close-task`.
- Removing the procedures from prompts and local notes once a skill covers them.

## Out of scope

- New scripts with new behaviour. A skill that needs missing automation records the gap as a separate task.

## Acceptance criteria

1. Each skill appears in the `/` menu and runs end to end on the maintainer's machine.
2. `local-api` ends with a request from the emulator visible in the API log, not just `/health` on the host.
3. `new-task` produces a document that passes a review against [zasady.md](../../../zasady.md) (ID, status, parent index row, relative links).
4. `close-task` refuses to mark `done` when a required check failed or was skipped, and says which one.
5. No skill contains secrets or machine-specific values; those come from `CLAUDE.local.md`.

## Verification

Each skill is used at least once on real E-006 work; the session outcome is recorded in this README.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Integration:** [E-007/F-002](../F-002-guardrails-and-hooks/README.md) permissions must allow the commands the skills run.
- **Inputs:** [E-007/F-009](../F-009-repository-cleanup/README.md) stage 2 (one tester APK path) for `tester-apk` and stage 5 (one backend launcher) for `local-api`.

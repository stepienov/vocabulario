# E-007/F-003 · Project skills

**Status:** `draft` · **Epic:** [E-007](../../README.md)

## Problem

Several multi-step procedures are repeated in almost every work session and explained again each time. When a step is forgotten, the result looks finished but is not: the emulator cannot reach the API, a locale is missing, or a task document breaks the numbering rules.

Writing specifications is the largest of these procedures. [zasady.md](../../../zasady.md) requires a lot before `ready`: value, scope, flows, UX, technical contracts with the current state of the code, decisions, dependencies, measurable acceptance criteria and verification. Today the maintainer writes epics, features and tasks by hand, although most of the content comes from reading the code and existing documents. Bugs have no defined path at all: there are no issues, and a single defect does not justify an epic or a feature.

## Outcome

Recurring procedures are versioned skills in `.claude/skills/`. They are invoked by name or picked up automatically when the task matches, and they reuse the existing scripts instead of duplicating logic.

## Proposed skills

| Skill | Trigger | Steps | Reuses |
|---|---|---|---|
| `local-api` | "start the API", "I want to test on the emulator" | Start local PostgreSQL; start the API without stale code; set emulator port forwarding; confirm `/health` from the device side; report what is running and how to stop it | The single backend launcher from [F-009](../F-009-repository-cleanup/README.md) stage 5 (in `scripts/`, using `uv`), values from `CLAUDE.local.md` |
| `new-epic`, `new-feature`, `new-task` | "I want …", a one-sentence idea, a steward finding or a bug that outgrew an issue | See [Specification skills](#specification-skills) | [zasady.md](../../../zasady.md), `docs-steward` from [F-004](../F-004-specialised-subagents/README.md) |
| `report-bug` | "this does not work", a crash, a wrong result | See [Bug reports](#bug-reports) | GitHub Issues, bug issue template from [F-001](../F-001-repository-foundation/README.md) |
| `close-task` | Finishing a task | Run the required checks; record results, build version and environment as evidence; update status in the document and the parent index together; refuse `done` when a required check was skipped | `scripts/ci_check.py`, Gradle checks |
| `ui-string` | Adding or changing a UI text | Add the key to every locale; translate or mark per the existing i18n tooling; run the string check | `scripts/i18n_*.py`, `scripts/check_ui_strings.py` |
| `tester-apk` | Building the tester APK | Run the one tester build chosen in F-009 stage 2; verify package, version and signature with the verifier that matches that build; keep only `dist/Vocabulario.apk` | The tester build path and its verifier from [F-009](../F-009-repository-cleanup/README.md) stage 2. Today there are two paths: `build-apk.ps1` (debug keystore) and `build-alpha.ps1` (separately signed alpha); `scripts/check_alpha_apk.py` verifies only the alpha package and certificate |
| `lsp-language` | Working on a language manifest or inflection grid | Load the manifest rules, validation script and E-006 grid conventions; run LSP sync and validation | `backend/app/lsp/`, `scripts/lsp_sync.py`, E-006 validation scripts once merged |

Each skill has a concise `SKILL.md` (purpose, when to use, steps, definition of done) and keeps long reference material in supporting files next to it.

## Specification skills

The three skills share one procedure file and differ only in the level and the template. From a short description they produce a complete document, not a skeleton:

1. **Research.** In plan mode, read the code, the parent epic or feature, related epics and their decisions. Record the current state of the code, integration points and dependencies with full IDs.
2. **Ask only owner questions.** Product behaviour, costs and commitments are the owner's decisions ([zasady.md](../../../zasady.md)); the skill asks about them as short multiple-choice questions. Technical choices are proposed by the skill, not asked.
3. **Write.** After the owner answers, leave plan mode (switch to `acceptEdits`), because plan mode does not edit files. Find the next free ID, create the folder and file from the template, fill in every section required by [zasady.md](../../../zasady.md) (or mark it "not applicable" with a reason), add the row to the parent index and set `draft`. Unresolved questions are listed with an owner and the blocked task.
4. **Review.** Run `docs-steward` on the new document and fix its findings.
5. **Hand over.** Open a PR with the document. The owner reviews and sets `ready` (decision D-017); the skill never sets `ready` on its own specification.

`new-epic` also proposes the feature split; each feature is then written with `new-feature` in the same or a later session.

## Bug reports

**Security first.** The repository is public. A security-relevant defect (authentication, accounts and account deletion, data exposure, secrets, `public_web`, `admin_ui`) is never filed as a public issue: `report-bug` routes it to a private GitHub security advisory (private vulnerability reporting, [F-001](../F-001-repository-foundation/README.md)). A neutral PR description does not hide the diff or the regression test, so the fix path depends on severity, decided by the owner in the advisory:

| Severity | Fix path |
|---|---|
| Exploitable in a deployed version | The fix is developed and reviewed in the advisory's temporary private fork. The owner merges and deploys it, then publishes the advisory; nothing about the defect is public before the patched version runs |
| Latent or low risk (not exploitable in the deployed configuration, as audit finding 1.2 was after the Railway check) | A normal PR with a neutral description; the advisory is closed with a link |

For other defects, `report-bug` turns a description into a GitHub issue from the bug template: steps to reproduce, expected and actual behaviour, environment and app version, and evidence (log excerpt with personal data removed, screenshot). Before filing, it searches the code and existing issues, and adds the suspected location and any duplicate.

| Bug size | Path |
|---|---|
| A defect with a clear, local fix | The issue is the specification. The fix follows the delivery loop in [F-005](../F-005-delivery-workflow/README.md): `fix/` branch, a failing test that reproduces it, the fix, PR linked with `Fixes #N`. The fix is made in a local Claude Code session; `@claude` in CI stays read-only ([F-005](../F-005-delivery-workflow/README.md#ci-review)) |
| A defect that changes behaviour, needs a product decision or spans several areas | The skill proposes a task or feature in the owning epic and writes it with `new-task` or `new-feature`; the issue links to it |

Bugs found during work on a task are fixed within that task when they are in its scope; otherwise they get an issue instead of growing the task.

## Scope

- The skills above, starting with the specification skills, `report-bug`, `close-task` and `local-api`.
- Removing the procedures from prompts and local notes once a skill covers them.

## Out of scope

- New scripts with new behaviour. A skill that needs missing automation records the gap as a separate task.

## Acceptance criteria

1. Each skill appears in the `/` menu and runs end to end on the maintainer's machine.
2. `local-api` ends with a request from the emulator visible in the API log, not just `/health` on the host.
3. From a one-sentence description, `new-feature` produces a document that passes `docs-steward` against [zasady.md](../../../zasady.md) (ID, status, parent index row, relative links, every required section filled or marked not applicable), and every question it asked was an owner decision. Tested on two real requests.
4. No specification skill sets `ready`; the PR leaves the status at `draft`.
5. `report-bug` files an issue from the template with reproduction steps and a suspected code location; a seeded duplicate is detected; a seeded security defect goes to a private advisory, not a public issue, and the skill proposes the fix path for its severity.
6. `close-task` refuses to mark `done` when a required check failed or was skipped, and says which one.
7. No skill contains secrets or machine-specific values; those come from `CLAUDE.local.md`.

## Verification

Each skill is used at least once on real E-006 work; the session outcome is recorded in this README.

## Dependencies

- **Start:** [E-007/F-001](../F-001-repository-foundation/README.md).
- **Integration:** [E-007/F-002](../F-002-guardrails-and-hooks/README.md) permissions must allow the commands the skills run.
- **Inputs:** [E-007/F-009](../F-009-repository-cleanup/README.md) stage 2 (one tester APK path) for `tester-apk` and stage 5 (one backend launcher) for `local-api`.

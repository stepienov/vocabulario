# E-007/F-009 · Repository and documentation cleanup

**Status:** `in_progress` · **Epic:** [E-007](../../README.md) · **Order:** stages 0–2 before [F-001](../F-001-repository-foundation/README.md); stages 3–5 in parallel with rollout stages 1–2 (decision D-005)

## Problem

The [repository audit of 13 December 2026](../../sources/repository-audit-2026-12-13.md) found no secrets and a sound structure, but significant content drift: documentation that contradicts the code, code left behind by withdrawn features, duplicated helpers and scripts, and a few real defects. An agent working in this repository reads the outdated description or the dead code and treats it as current. Writing `CLAUDE.md` on top of this state would document the confusion.

## Outcome

The repository tells the truth: documentation matches the code, dead code and unused settings are gone, there is one way to do each routine task, and deterministic checks in CI stop the most common kinds of drift from returning. `CLAUDE.md` ([F-001](../F-001-repository-foundation/README.md)) is then written against a clean baseline.

## Stages

Each stage is one small PR. Stage numbers express order; behaviour changes are limited to the defects listed in stage 0.

| Stage | Scope | Audit sections | Size |
|---|---|---|---|
| 0 · Urgent fixes | Fixed in [PR #19](https://github.com/stepienov/vocabulario/pull/19) (merged 13 December 2026): import `api_error` in `sync.py`, fail-closed environment defaults, configuration removed from `/health`. The `persist_words` mode (D-013) and the personal reference in the E-001 README are removed in [PR #21](https://github.com/stepienov/vocabulario/pull/21), which completes stage 0. The E2E follow-up (clear error when `/dev/e2e-seed` returns 404 without `ENVIRONMENT`) is fixed in [PR #20](https://github.com/stepienov/vocabulario/pull/20), merged 13 December 2026 | 1.1–1.3, 1.7, 2 | S |
| 1 · Quality checks | Split into two PRs. **1a** in [PR #22](https://github.com/stepienov/vocabulario/pull/22): explicit `ruff` configuration (FastAPI-aware, version pinned), safe auto-fixes and manual fixes, `ruff` over `backend/` and `scripts/` in `ci_check.py`; CI without `master`, with a concurrency group and a `changes` job that skips the Android job only for a known diff without Android inputs. **1b** w [PR #24](https://github.com/stepienov/vocabulario/pull/24): `scripts/check_docs.py` w `ci_check.py` sprawdza linki i kotwice we wszystkich śledzonych plikach Markdown oraz status w nagłówku każdego epica, feature'a i taska, jego wpis w indeksie rodzica i zgodność obu; test `backend/tests/test_env_example.py` pilnuje, by `.env.example` opisywał każde pole `Settings` i nie miał kluczy spoza listy wyjątków. Poprawione 11 zepsutych linków (3 do usuniętego `TokenRefresher.kt` teraz prowadzą do wersji pliku w historii, 8 kotwic do przemianowanej sekcji polityki konta; jej treść zostaje do etapu 3). `.env.example` uzupełniony o 25 brakujących ustawień, bez 4 nieczytanych kluczy (`SENTRY_DSN`, `FEATURE_*`) i z poprawną ścieżką do `docs/setup/railway-cli.md`. Deferred `ruff` rules: see [Deliberately kept or deferred](#deliberately-kept-or-deferred) | 1.6, 3 | S |
| 2 · General documentation | Podzielony na dwa PR-y. **2a** w [PR #26](https://github.com/stepienov/vocabulario/pull/26): `docs/setup/konfiguracja-wdrozenia.md` jako jedyna lista zmiennych, pilnowana testem `backend/tests/test_deployment_docs.py`; jeden adres produkcji `vocabulario.io`; jedna ścieżka APK dla testerów (D-020); komendy CI tylko w `CONTRIBUTING.md`; uzupełnione indeksy; neutralne opisy telefonu, projektu Google Cloud i adresu LAN. **2b** w [PR #27](https://github.com/stepienov/vocabulario/pull/27): `docs/reference/wzbogacanie-karty-schemat.md` jest samym kontraktem porównanym z kodem, a pomiary, decyzje i rejestr zmian są w `sources/` epica E-002; kwoty budżetów i ceny dostawców usunięte z E-001 (D-011). Zakres całości: One complete deploy-variable table referenced from README and runbooks; one production hostname; one tester APK path; full CI command list in one place; complete `docs/README.md` and `scripts/README.md`; split `wzbogacanie-karty-schemat.md` into contract and dated evidence; neutral wording for device, cloud identifiers and LAN IP | 1.5, 2, 3 | S–M |
| 3 · Epic documentation | Correct statuses (`cancelled` for withdrawn work; specification-only tasks reclassified or given evidence); fix links and the account policy section; remove outdated "code state" sections and line-number links; one header format and templates in `docs/epics/`; one banner for `sources/`; one verification pass that closes E-002; archive or condense the largest working logs; replace the Cursor-only canvas | 3 | M |
| 4 · Dead code and dependencies | Remove dead backend features, prompts, settings, `redis`, `alembic` and the second migration entry point; remove or explicitly park unreachable Android screens; one lemma article set with a backend ↔ Android parity test; consolidate text helpers; remove `CardResponse.persisted` (always `true` since stage 0, D-013) together with `card.persisted` in Android | 1.4, 4 | M |
| 5 · Structure | One backend launcher in `scripts/` using `uv`; move or retire root build scripts; fix `i18n_export_gaps.py` output path and `.gitignore`; rename the misnamed test script; "generated" header on `TenseUiLabels.kt`; document the single-replica assumption and the migration rule | 4 | S–M |

Stages 3 and 4 use `/batch` for mechanical changes across many files (epic header normalisation, replacement of duplicated helpers), so each unit is a reviewable change.

Splitting the largest files (`learning.py`, `llm.py`, `HomeScreen.kt`, `HomeViewModel.kt`, `LearningRepository.kt`) is **not** part of this feature. It is effort L and needs its own task once the cleanup is done.

## Scope

- The six stages above, each as a separate PR with its own checks.
- Updating every document affected by a change in the same PR.

## Out of scope

- New product behaviour. Stage 0 fixes defects; it does not change features.
- Production operations. Any configuration change on Railway is requested separately.
- Rewriting Git history.

## Acceptance criteria

1. Every finding in sections 1–4 of the audit is either fixed or recorded as deliberately kept, with a reason, in this README.
2. `python scripts/ci_check.py` runs `ruff`, the Markdown link check, the epic structure check and the `.env.example` check, and CI runs them on every PR.
3. A deployment that follows the documentation passes `/health/ready` on a staging configuration.
4. A request to development routes returns 404 when `ENVIRONMENT` is unset.
5. The backend ↔ Android article parity test exists and passes.
6. No maintained document states a hostname, file, function or setting that does not exist (checked by the link check plus a manual sample of 30 references). Maintained documents are the root documents, `docs/setup/`, `docs/reference/`, `docs/testing/` and the epic, feature and task READMEs. Dated evidence in `sources/` and `archive/` intentionally describes earlier code ([zasady.md](../../../zasady.md)); it is exempt, but carries the dated banner from stage 3.

## Verification

Each stage PR records the commands it ran and their results. The final state is checked by re-running the audit areas in a fresh session and comparing with the baseline report.

## Deliberately kept or deferred

Findings or checks that are intentionally not fixed yet, with the reason (acceptance criterion 1).

| Item | Reason | Resume when |
|---|---|---|
| `ruff` rule `FAST002` (dependencies as `Annotated[...]`) | About 255 mechanical changes across routers, many in files changed by the open E-006 PR #17; a conflict-free rewrite needs that PR merged first | E-006 PR #17 is merged |
| `ruff` rule set `I` (import sorting) | Reorders imports in 34 files, several of them changed by PR #17 | E-006 PR #17 is merged |
| `ruff` `E402` in `backend/tests/conftest.py` | Kept by `per-file-ignores`: the test environment is configured before the application is imported, so the order is deliberate | Not planned |
| `# noqa` on `B039` (`llm_usage.py`), `ASYNC230` (`restore_recovery.py`), `E402` (`scripts/check_alpha_apk.py`) | False positives with a reason next to each `noqa`: a frozen dataclass default, a one-off command-line tool, and an import after `sys.path` setup | Not planned |

## Decisions

| ID | Decision | Stage |
|---|---|---|
| D-011 | Concrete budgets and supplier pricing are removed from public documents. Variable names and the mechanism (`AI_MONTHLY_WARN_USD`, `AI_MONTHLY_HARD_USD`) stay documented; values live in environment configuration and private notes | 2 |
| D-012 | Unreachable Android screens (Learning, Profile, Packs) are deleted. History keeps them; parked epics describe product intent, not this code | 4 |
| D-020 | Testerzy dostają wyłącznie podpisaną alfę (`build-alpha.ps1`); `build-apk.ps1` jest usunięty. Dwa skrypty zapisywały ten sam `dist/Vocabulario.apk`, a build debug ma publiczny klucz | 2 |
| D-013 | The ephemeral `persist_words = false` mode is removed; cards are always persisted. Tests that rely on it are rewritten | 0 |

## Dependencies

- **Start:** none.
- **Followed by:** [F-001](../F-001-repository-foundation/README.md) starts after stage 2 and re-reviews `CLAUDE.md` when this feature is `done`; the checks from stage 1 become the deterministic base for [F-010](../F-010-repository-steward/README.md).
- **Constraints:** E-006 work in progress (PR #17) touches inflection code; stage 4 coordinates with it to avoid conflicts.

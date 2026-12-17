# Repository audit · 13 December 2026

Dated evidence for [E-007](../README.md). Not a backlog: the work it triggers is planned in [E-007/F-009](../features/F-009-repository-cleanup/README.md), and keeping the repository in this state is [E-007/F-010](../features/F-010-repository-steward/README.md).

## Method

Read-only audit of `main` plus the E-007 documents, run as five parallel review agents with one area each, followed by manual verification of the most important findings in the code.

| Area | Scope |
|---|---|
| Privacy and hygiene | All 749 tracked files, `.gitignore`, bounded scan of Git history |
| General documentation | 29 Markdown files outside `docs/epics/`, checked against code and configuration |
| Epic documentation | 92 Markdown files in `docs/epics/` (about 9,900 lines); about 150 file paths, 80 endpoints and 519 identifiers compared with the code |
| Backend | `backend/app` (128 files, about 39,000 lines) and `backend/tests` (78 files, 661 tests); `ruff` run read-only |
| Android, scripts, root, CI | `android/app/src/main` (155 files, about 39,500 lines), `scripts/`, `infra/`, `.railway/`, `.github/workflows/`, `e2e/` |

Findings marked **verified** were re-checked by hand after the agents reported them.

## Summary

The structure is sound. No secrets are tracked or present in pushed history, general documentation has no broken links, epic numbering and status indexes are consistent, and the code has one TODO and no leftover debug output.

The problem is content drift. Much of the documentation was written before implementation and never brought back in line with the code, and code from withdrawn features was left behind. For agent-assisted work this is the most harmful combination: an agent reads an outdated description or dead code and treats it as current.

## 1. Defects and risks

| # | Finding | Location | Impact | Status |
|---|---|---|---|---|
| 1.1 | `api_error` is used but not imported | `backend/app/api/v1/sync.py:350` | A `LookupError` produces HTTP 500 instead of the intended 503 | verified; fixed in [PR #19](https://github.com/stepienov/vocabulario/pull/19) |
| 1.2 | `environment` defaults to `"development"` and `debug` to `True`; development routes are mounted when `environment == "development"` | `backend/app/core/config.py:37-38`, `backend/app/main.py:169` | If `ENVIRONMENT` is missing in a deployed environment, unauthenticated development routes go live, including one that deletes all learning data; `deployment_errors()` does not catch it | verified; fixed in [PR #19](https://github.com/stepienov/vocabulario/pull/19) |
| 1.3 | `persist_words` defaults to `False` | `backend/app/core/config.py:129` | A deployment that omits the variable silently stops persisting cards | verified; fixed in [PR #21](https://github.com/stepienov/vocabulario/pull/21): the setting and the mode are removed (D-013) |
| 1.4 | Lemma article sets differ between backend and Android: two Android copies lack `"l"` | `android/.../data/LemmaKeys.kt:3`, `android/.../data/imports/ImportModels.kt:183` vs `backend/app/core/lemma_keys.py` and `CardMembership.kt` | Different lemma keys on device and server for elided articles | verified |
| 1.5 | The README deploy variable list is incomplete | `README.md:77-90` vs `Settings.deployment_errors()` | A deployment that follows the README fails `/health/ready` with 503 (missing e.g. `AUTH_RATE_LIMIT_KEY`, `SUPPORT_EMAIL`, mail and AI budget settings) | verified; naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26): jedna lista zmiennych w `docs/setup/konfiguracja-wdrozenia.md`, zgodność z walidacją pilnuje test |
| 1.6 | `ruff` is configured minimally and never runs in CI | `backend/pyproject.toml`, `scripts/ci_check.py` | 504 findings with current defaults (31 with classic `E4,E7,E9,F`); finding 1.1 was not caught | verified; fixed in [PR #22](https://github.com/stepienov/vocabulario/pull/22): explicit rule set, `ruff` in `ci_check.py`; deferred rules are listed in [F-009](../features/F-009-repository-cleanup/README.md#świadomie-zostawione-lub-odłożone) |
| 1.7 | `GET /health` publicly returns `environment` and `persist_words` | `backend/app/main.py:178-184` | Unnecessary disclosure of configuration | reported; fixed in [PR #19](https://github.com/stepienov/vocabulario/pull/19) |

**Follow-up, 13 December 2026.** Findings 1.1, 1.2 and 1.7 are fixed in [PR #19](https://github.com/stepienov/vocabulario/pull/19), merged and deployed to production on 13 December 2026: settings fail closed (`production`, `debug=false`) when `ENVIRONMENT` is missing, `/health` returns only the status, and `sync.py` imports `api_error`. A read-only check of the Railway services showed `ENVIRONMENT` set explicitly in `production` and `staging`, and the development routes returning 404 in both, so finding 1.2 was a latent risk, not an exposed one.

## 2. Privacy

No API keys, tokens, private keys, real e-mail addresses or personal paths are present in tracked files. Pushed history was scanned for common secret formats with no hits.

| Finding | Location | Recommended action |
|---|---|---|
| Personal reference to a family member's data in production | `docs/epics/E-001-google-play-beta/README.md:7` | Rephrase as "only maintainer-owned accounts"; done in [PR #21](https://github.com/stepienov/vocabulario/pull/21) |
| Budgets and supplier pricing in public documents | E-001 README and tasks | Owner decides whether they stay public; usunięte w [PR #27](https://github.com/stepienov/vocabulario/pull/27) (D-011) |
| Cloud project identifier and reference device model | `docs/setup/wydanie-android.md`, `beta-bramki.md`, `README.md` | Replace with neutral wording; zrobione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) |
| Real-looking private LAN IP in a template | `android/local.properties.example:6` | Use a placeholder; zrobione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) |
| About 510 local agent checkpoint refs (`refs/agents/*`) containing early working states and the local home path | Local repository only, not on the remote | Never push them; delete locally when no longer needed |
| Windows user name and a test account e-mail in deleted scripts | Pushed history | Accept; rewriting history is not justified |

## 3. Documentation that does not match the code

### General documentation

- Two competing tester APK paths: `build-apk.ps1` (debug build, old production host) in `README.md` and `build-alpha.ps1` in `docs/setup/wydanie-android.md`; both write `dist/Vocabulario.apk`. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): zostaje podpisana alfa, D-020.*
- Two production hostnames in use across documents and templates (`vocabulario.io` and the Railway default host). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): `vocabulario.io`; stary adres zostaje w datowanych dowodach i danych testowych.*
- "16" and "17" interface languages used for the same fact (16 languages, 17 resource files including the default). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): fakt zapisany w `scripts/README.md`.*
- CI described incompletely in `README.md`, `CONTRIBUTING.md` and `.github/copilot-instructions.md`. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a): jedna lista w `CONTRIBUTING.md`.*
- The quick start installs without dev dependencies, so `ci_check.py` cannot run as documented; Python and `uv` versions are not stated. *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a).*
- `scripts/README.md` omits `check_alpha_apk.py`, `check_aab_16kb.py` and `compact_shared_card_content.py` (the last one writes to a database). *Naprawione w [PR #26](https://github.com/stepienov/vocabulario/pull/26) (F-009 etap 2a).*
- `docs/README.md` does not list E-005, E-006 or E-007.
- `docs/reference/wzbogacanie-karty-schemat.md` mixes the maintained contract with dated measurements, a changelog and "today" statements that are no longer true. *Naprawione w [PR #27](https://github.com/stepienov/vocabulario/pull/27) (F-009 etap 2b): kontrakt osobno, pomiary w `sources/` epica E-002.*
- `.env.example` points to a non-existent path, advertises settings the code does not read and lacks required ones. *Naprawione w [PR #24](https://github.com/stepienov/vocabulario/pull/24) (F-009 etap 1b): poprawna ścieżka, wszystkie pola `Settings`, bez kluczy spoza `Settings` i listy wyjątków; test pilnuje zgodności. Pola `Settings`, których kod nie używa (sekcja 4), usuwa etap 4.*

### Epic documentation

At least 14 confirmed factual errors about the code, for example:

| Document | States | Code |
|---|---|---|
| E-001/F-004/T-001 | Password hashing with bcrypt, minimum 8 characters | Argon2, minimum 15 characters (`backend/app/core/passwords.py`) |
| E-001/F-005/T-001 | Google sign-in without a nonce | Nonce is set |
| E-001/F-003 tasks | Gates `require_identity` / `require_study_access`; file `TokenRefresher.kt` | Neither exists; the code uses `get_verified_user`; the file was replaced. *Linki do pliku prowadzą od [PR #24](https://github.com/stepienov/vocabulario/pull/24) do jego wersji w historii; opis zostaje do etapu 3* |
| E-002/F-001/T-002 | Edit `backend/railway.toml` | File removed; configuration is in `.railway/railway.ts` |
| E-002 sources | Full system prompts | Differ from the prompts in `backend/app/ai/prompts/v1.py` |

Other epic findings:

- Eight links point to an anchor of the account policy section, which has since been renamed "historical" and still describes the withdrawn e-mail change. *Kotwice poprawione w [PR #24](https://github.com/stepienov/vocabulario/pull/24), a `check_docs.py` zgłasza odtąd każdy zepsuty link; treść sekcji zostaje do etapu 3.*
- Status misuse: the withdrawn e-mail change task is `done` instead of `cancelled`; three specification-only tasks are `done` without implementation evidence.
- Two header formats across epics; several sources still call the beta analysis "the current plan", against [zasady.md](../../zasady.md).
- E-005 describes merged code as "this branch".
- E-002 has 13 tasks in `verification_required` with no evidence recorded.
- Size: E-001 and E-002 hold 72% of the epic documentation; the largest source file is a 1,279-line working log.
- A Cursor-only `.tsx` canvas in E-004 sources.

## 4. Dead code, duplication and structure

### Backend

- Dead features, roughly 1,500–2,000 lines: the e-mail change service and its schemas, `services/import_ai.py` with its prompts and schema, `_verify_ready_lemmas` with the `import_verify` prompt (contradicting the documented "no `import_verify`" invariant), about ten functions in `services/lookup_candidates.py`, `lsp/tense_labels.py`, unused prompts, and a push stub for a Google API that no longer exists.
- Unused settings and dependencies: `redis_url` and the `redis` package, `alembic`, `llm_provider`, `llm_rate_limit_per_minute`, `llm_max_retries`, two unused OAuth settings, and a second migration entry point.
- Duplicated helpers: leading-article stripping in five places, text normalisation in four, the language-pair key built by hand in several modules.
- Confusing names: two `enrichment` modules, two `schemas` packages, "LSP" meaning Language Spec Package.
- Large files: `api/v1/learning.py` (1,738 lines, router with business logic), `services/llm.py` (1,476 lines, including a large mock in production code).
- Model names hard-coded in prompts override the model settings.
- In-process job deduplication assumes a single replica; the assumption is not documented.
- Tests import helpers from other test modules; `test_email_change.py` tests a different feature; no direct tests for `services/srs.py` and `services/import_urls.py`.

### Android

- About 840 lines of unreachable screens (Learning, Profile, Packs) and an unused callback.
- Four files over 2,000 lines (`HomeScreen.kt`, `TenseUiLabels.kt`, `HomeViewModel.kt`, `LearningRepository.kt`).
- `TenseUiLabels.kt` is generated by `scripts/lsp_fill_ui_labels.py` but has no "generated" header.
- No Gradle version catalog; versions repeated across build files.

### Root, scripts and CI

- Two backend launchers and two install methods (`pip install -e .` vs `uv sync`).
- `scripts/i18n_export_gaps.py` writes into `docs/` to a path `.gitignore` does not cover; stale entries in `.gitignore`.
- A script named `*_test.py` that is not a test.
- CI triggers on a non-existent `master` branch, has no concurrency group and no path filters, so a documentation-only change runs the full Android job. Fixed in [PR #22](https://github.com/stepienov/vocabulario/pull/22).
- Redis is started by `infra/docker-compose.yml` but unused.

### Agent instructions

- `.github/copilot-instructions.md` describes CI and the enrichment pipeline incompletely.
- Local Cursor rules reference files that no longer exist.
- No shared `CLAUDE.md` or `AGENTS.md` yet ([E-007/F-001](../features/F-001-repository-foundation/README.md)).

## 5. Recommended order

Cleanup comes before writing `CLAUDE.md`, so that the context describes a clean repository. The plan, scope and acceptance criteria are in [E-007/F-009](../features/F-009-repository-cleanup/README.md). Preventing a return to this state is [E-007/F-010](../features/F-010-repository-steward/README.md).

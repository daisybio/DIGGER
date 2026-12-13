# PLAN: dependency-upgrade
Spec: SPEC.md · Tier: M

## Phase 1: Python 3.12 image and Django 5.2 code port
- Goal: The web image and the verify-repo image build on Python 3.12 with the new pins, and the app imports, migrates on SQLite and passes `manage.py check`.
- Touches: docker/web/Dockerfile, docker/web/requirements.txt, the verify image Dockerfile under .claude/skills/verify-repo/docker, container/DomainExplorer/settings/i18n.py, the three pickle5 imports in container/domain/nease/, container/domain/Process/exon.py (raw SQL string wrapped in text()), any other removed API the import or check reveals.
- Checks: build a fresh web image and a fresh verify image from it, record Python and Django versions of both; `pip check` clean; migrate and `import_datasets` on a fresh SQLite file; `python -W error::django.utils.deprecation.RemovedInDjango60Warning manage.py check` inside the image → exit 0; early smoke check with production settings against a disposable postgres:16 (assert backend and server version, read one imported table); import of load_data and NEASE load with the two published archives; acceptance tests: A1, A3, A7, first pass of A8.
- Evidence: build tail, image tags and versions, pip check output, list of code edits, loader asset list and organism keys, any pin lowered for pickle loading (ADR 0004).
- Rollback: `git revert` the phase commit; the old image tag stays in the local Docker cache.
- Runs on: laptop

## Phase 2: Behaviour parity on SQLite
- Goal: Every existing fast and full check passes on the new stack with the golden NEASE snapshot unchanged.
- Touches: only what the checks reveal (pandas 2.x and numpy 2.x API changes in container/domain/Process/ and container/domain/nease/); never the golden file or tests.
- Checks: before starting, record the exact CRAP violations on the base commit; fast.sh and harness.sh → tests pass with a nonzero count, manage.py check passes, and no CRAP violation beyond the recorded ones; `dpython.sh -m pytest -q domain/test_nease.py -m fast` and test_pages.py, test_handoff.py, test_settings_guard.py → all pass; acceptance tests: A4, A5, A6.
- Evidence: test summaries, any pin lowered and why, a NEASE classic_enrich run naming the Enrichr libraries it uses (KEGG_2019_Human, Reactome_2016, WikiPathways_2019_Human), showing the names were accepted without the fallback to the full list and a result table came back.
- Rollback: revert the phase commit.
- Runs on: laptop

## Phase 3: PostgreSQL 16, runbook and mutation run
- Goal: The app runs against postgres:16, compose uses it, a dump and restore runbook exists, and mutmut runs.
- Touches: docker-compose.yml (new volume name for postgres 16), docs/work/dependency-upgrade/POSTGRES-RUNBOOK.md, a throwaway check script under .claude/skills/verify-repo/scripts, .claude/skills/verify-repo/scripts/mutation.sh (run inside the image, fail on tool errors or zero evaluated mutants, score informational), README note on the image bump.
- Checks: throwaway postgres:16 container then `migrate`, `import_datasets` and the page tests against it → exit 0 with the backend asserted as PostgreSQL 16; restore rehearsal: dump from a seeded postgres:12 container into a separate postgres:16 volume, then a seeded NeaseSavedRun row and an imported table are readable; mutation run inside the image with at least one evaluated mutant; final audit comparing all open alerts with `pip list` of the final image including transitives; acceptance tests: A2, A8, A9, A10.
- Evidence: migrate and import output, page test summary against Postgres, mutation score, restore rehearsal output, runbook covering when to stop writes and how to switch back to the postgres 12 volume, final alert audit table with resolved versions and any exception where no compatible fix exists.
- Rollback: revert the phase commit; no persistent volumes are touched by the checks.
- Runs on: laptop

## Codex critique
| # | Point | Decision | Reason |
|---|---|---|---|
| 1 | A8 could pass on SQLite | act on | Early production-settings smoke check against postgres:16 added to Phase 1. |
| 2 | A9 has no restore or rollback check | act on | Restore rehearsal with a separate volume and a switch-back step added to Phase 3. |
| 3 | A2 compares direct pins only, too early | act on | Final audit on installed versions including transitives moved to Phase 3. |
| 4 | Stale image or SQLite database could be reused | act on | Fresh builds, version records and a fresh migrate and import added to Phase 1. |
| 5 | Mutation script runs on the host and can pass with zero mutants | act on | mutation.sh changed to run in the image and fail on zero evaluated mutants. |
| 6 | A7 "all pickles" ambiguous | act on | Phase 1 lists assets and organism keys for both loaders and both archives. |
| 7 | A4 exit code conflicts with CRAP exception | act on | Base violations recorded first; the check is no new violation plus nonzero test count. |
| 8 | A3 does not enforce deprecations | act on | Check runs with RemovedInDjango60Warning promoted to an error. |
| 9 | Enrichr smoke run can fall back silently | act on | Library names fixed in Phase 2 and acceptance requires no fallback. |
| 10 | A6 network page scope unclear | dismiss | The boundary is the form page (HTTP 200); results content is covered by the golden NEASE snapshot. |

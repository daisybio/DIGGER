# SPEC: dependency-upgrade
Tier: M · Date: 2026-12-13

## Goal
The DIGGER web image runs on Python 3.12, Django 5.2 LTS and current patched packages, and no open Dependabot alert remains that a version bump can close.

## Non-goals
- No feature changes and no refactoring of views.py or the CRAP backlog.
- No regeneration of data archives unless loading old pickles proves impossible.
- No production database migration; only the runbook and the compose image change.
- No upgrade of the preprocess/ pipeline or DIGGER_env.yml.

## Constraints
- Work on branch `dependency-upgrade`; nothing is pushed.
- All Python runs in Docker through scripts/dpython.sh; the verify image is rebuilt on 3.12.
- Django 5.2 needs PostgreSQL 14 or newer (ADR 0003).
- Existing pickles should load unchanged (ADR 0004).

## Interface / usage sketch
docker/web/requirements.txt and Dockerfile change; docker-compose.yml uses postgres:16. `docker-compose up -d --build` then the README sequence works as before.

## Acceptance criteria
| ID | Criterion (observable) | Check (command or script) | Expected evidence |
|---|---|---|---|
| A1 | Web image builds on Python 3.12 with the new pins | docker build of docker/web | build succeeds; `pip check` prints no broken requirements |
| A2 | The final image has no installed package (including transitives) inside an open alert's vulnerable range, except listed exceptions with no compatible fix; no kaleido, pickle5, biopython, chardet | script comparing `pip list` of the image with `gh api repos/daisybio/DIGGER/dependabot/alerts` | empty violation list or a table of exceptions with reasons |
| A3 | `manage.py check` passes with Django removal warnings treated as errors | `manage.py check` run through `runpy` in the image after `warnings.simplefilter('error', RemovedInDjango60Warning)` (the `-W` command line cannot name a Django class, because CPython resolves `-W` categories before site-packages are importable) | exit 0 and the output contains "System check identified no issues" |
| A4 | Fast and full verify-repo checks pass | fast.sh and harness.sh | tests pass with a nonzero count; no CRAP violation beyond those recorded on the base commit |
| A5 | NEASE golden snapshot unchanged by the run (the committed golden was regenerated once on master code, Python 3.7, with the stricter digest that keeps numeric cells exact) | dpython.sh -m pytest -q domain/test_nease.py -m fast | passed, golden file not regenerated |
| A6 | Gene and transcript pages render and the network form page returns HTTP 200; handoff and settings tests pass | dpython.sh -m pytest -q domain/test_pages.py domain/test_handoff.py domain/test_settings_guard.py | all passed |
| A7 | All pickles read by domain.Process.load_data and by NEASE load.py load from both published archives (DDI file optional as in the loader) | start Django shell in image and import domain.Process.load_data | no exception; organism dict keys equal the folder list |
| A8 | The app works against PostgreSQL 16 under production settings | throwaway postgres:16 container, `migrate`, `import_datasets`, one imported-table read | backend and server version asserted as PostgreSQL 16; commands exit 0 |
| A9 | compose uses postgres:16 on a new volume; a restore rehearsal from a seeded postgres:12 dump succeeds; runbook covers stopping writes and switching back | grep docker-compose.yml; rehearsal script; read POSTGRES-RUNBOOK.md | seeded NeaseSavedRun and an imported table readable after restore |
| A10 | mutmut runs inside the image and evaluates at least one mutant | `harness.sh --mutation --base master` | evaluated-mutant count above zero; score reported, not gated |

## Expected results
Golden snapshot: identical. pandas 2.x may order rows differently, which the order-free hash already tolerates; any other diff is a finding, not a snapshot update. The 6912-combination NEASE sweep is not run now (hours); it is listed as an optional follow-up.

## Open questions
- Does networkx 3.7 load the networkx 2.4 pickles → settle by A7; lower the pin if not.
- Does gseapy 1.3.2 still accept the Enrichr library names NEASE uses → settle by a NEASE run; the golden test may not hit this path (NEEDS-CHECK).
- Does the django-pandas 0.6.7 API still match its uses → settle by the page tests.

## Decisions
- docs/decisions/0002-python-3-12-django-5-2-lts.md
- docs/decisions/0003-postgres-16.md
- docs/decisions/0004-pickle-compat-and-dead-pins.md

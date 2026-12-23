---
name: verify-repo
description: How to prove a change in this repo works – which script checks what, fixtures and feature maps. Use when writing a phase's checks, verifying work, or before claiming something is done.
---
Scripts live in .claude/skills/verify-repo/scripts/ and are configured in config.sh. Each prints a short summary and exits non-zero on failure.

| Check | Command | Proves | Runtime | Where |
|---|---|---|---|---|
| fast | `bash .claude/skills/verify-repo/scripts/fast.sh` | lint, fast tests, CRAP and complexity of changed functions (also runs as the Stop hook) | about 35 s (budget 60 s) | laptop |
| full | `bash .claude/skills/verify-repo/scripts/harness.sh` | all tests except the NEASE sweep (incl. the 35 s p-value monotonicity check), `manage.py check`, CRAP ratchet | about 5 min | laptop |
| final | `bash .claude/skills/verify-repo/scripts/harness.sh --mutation --base <ref>` | full + mutation score of changed code. runs in the digger-verify image (about 25 min; one worker, 5 GB cap, score informational) | | laptop |
| NEASE sweep | `bash .claude/skills/verify-repo/scripts/dpython.sh -m pytest -q domain/tests.py` | no parameter combination of the 6912 crashes NEASE (asserts no values) | hours; ask me first | laptop |
| golden snapshot | `... dpython.sh -m pytest -q domain/test_nease.py -m fast` | Standard.tsv/human NEASE tables unchanged (order-free hash); regenerate only on purpose with `UPDATE_GOLDEN=1` | about 20 s | laptop |
| handoff + settings | `... dpython.sh -m pytest -q domain/test_handoff.py domain/test_settings_guard.py` | HIPPIE token accepts only fresh, correctly signed, valid input; production settings stay locked down | about 8 s | laptop |
| pages | `... dpython.sh -m pytest -q domain/test_pages.py` | gene, transcript and network pages render for TP53 | about 10 s | laptop |
| page content | `... dpython.sh -m pytest -q domain/test_page_snapshots.py` | text, tables, links and graphs of five pages unchanged (order-free); regenerate only on purpose with `UPDATE_GOLDEN=1` | about 15 s | laptop |
| structure snapshots | `... dpython.sh -m pytest -q domain/test_structure_snapshots.py` | pages, search forms and NEASE results of human and mouse are unchanged: cells in order, graph nodes and edges as records; never regenerate during the code structure task | about 40 s | laptop |
| browser graphs | `bash docs/work/code-structure/baseline/baseline.sh new python /baseline/browser_check.py compare` | vis-network draws the same nodes and edges as the code of 941c095, for every filter and confidence switch; needs the image `digger-browser` (`docker/browser.Dockerfile`), internet access and `baseline.sh prepare` | about 40 s | laptop |
| identical pages | `docs/work/code-structure/baseline/compare_pages.py`, see its header | 439 requests per organism give the same HTML, status and redirects as the code of 941c095; only for changes that must not alter the HTML | about 1 min | laptop |
| shared data | `... dpython.sh -m pytest -q domain/test_shared_data.py` | graphs load once before the fork without a database connection, pages need at most 30 queries, NEASE runs saved without a graph open, parallel drawing works | about 30 s | laptop |
| NEASE runs | `... dpython.sh -m pytest -q domain/test_nease_runs.py` | saved runs hold no graph and give the same tables in a fresh process, old runs open, overlapping runs do not influence each other | about 3 min | laptop |
| logging | `... dpython.sh -m pytest -q domain/test_logging.py` | production logs INFO but not DEBUG, submitted IDs stay out of the log, a failed NEASE run logs its traceback | about 10 s | laptop |
| cleanup | `... dpython.sh -m pytest -q domain/test_auto_clean.py` | `auto_clean.sh` deletes exactly what its dry run lists and stops without the eternal folder | about 1 s | laptop |

Where: set `cluster` for any check that needs a GPU, a licence, a large download or sensitive data. Do not run those locally.
Fixtures: container/domain/test_files/Standard.tsv (2 KB, about 20 s per NEASE run) and golden/standard_human.json. Pages need container/run/dev.sqlite3 (see references/features/web-views.md).
Environment: all Python runs in Docker through scripts/dpython.sh; read references/features/environment.md first.
Feature maps: references/features/*.md – read the one for the area you are touching before changing it.
When a check misses a bug, add or sharpen a script here; don't add a sentence somewhere.
Stop hook too noisy for a moment (e.g. a long discussion with a dirty tree): `touch .claude/.cache/stop-off`; delete the file to re-enable.

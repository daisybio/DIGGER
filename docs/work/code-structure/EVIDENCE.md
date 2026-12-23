# EVIDENCE: DIGGER code structure

## Alignment (2026-12-22)
- Local data compared with Zenodo record 14770005 by size and CRC-32. Human: identical. Mouse: `DomainG.pkl`, `graph.pkl` and both `pathway_hierarchy` files differed, and `DDI.pkl` was missing. They were replaced; afterwards 27 of 27 and 20 of 20 files are identical. The CSV files were identical before, so `run/dev.sqlite3` was not rebuilt.
- Baseline with the new mouse data and the unchanged code of 941c095: `harness.sh` → exit code 0, 93 passed in 595.62 s, `manage.py check` passes, 266 functions checked without a CRAP violation. Other containers were running on the laptop, so the time is not a reference value.
- The 23 acceptance tests in `tests/acceptance/test_code_structure.py` were read but not run as a whole.

## Phase 1: safety net (2026-12-22)
No application code changed. `container/conftest.py` gained a fixture that translates `ILIKE` for SQLite.

### Inputs
| Page | Human | Mouse |
|---|---|---|
| Gene | RAD51, ENSG00000051180 | Rad51, ENSMUSG00000027323 |
| Transcript | TP53, ENST00000269305 | Rad51, ENSMUST00000151406 |
| Transcript with a missing domain that has interactions | TP53, ENST00000413465 | Cbl, ENSMUST00000206147 |
| Exon with two domains | ENSE00003611871 | ENSMUSE00001280261 |
| Exon without a domain | ENSE00003605891 | ENSMUSE00001312030 |
| Network | the existing list of 100 genes | the mouse genes with the same symbols, without two that crash the page: 92 genes |
| NEASE | `Standard.tsv` | `rMATS.txt` |

### Results
| Criterion | Command | Result |
|---|---|---|
| A2 | `UPDATE_GOLDEN=1` with `test_structure_snapshots.py`, then four runs in separate processes | 29 passed in each run. 25 new golden files, 488 KB. About 15 s for the pages and 25 s for NEASE |
| A2 | The same tests and the old snapshots in a clean clone with the Zenodo archives and a new database | 29 and 7 passed |
| A3 | `test_structure_snapshot_notices` | A changed cell, a missing row, a missing edge, another endpoint, another confidence and another label are each noticed. `test_A3` itself fails until the reader changes in phase 4, as planned |
| A5 | The shell steps of the workflow in a clean clone, with one byte added to `data.zip` | `data.zip: FAILED`, exit code 1. With the original file the check passes and the database is built in 59 s |
| A11, A22, A23 | `baseline.sh new python -m pytest test_code_structure.py -k "A11 or A22 or A23"` | 3 passed |
| A16 | `browser_check.py record` with the old code, then `compare` with the current code | No difference in 10 pages. A deliberately wrong endpoint for edges of high confidence was reported on the mouse transcript and exon pages |
| A4, A5 | Pull request #77, runs 51167143491 and 51167530920 | The first run downloaded and cached the archives; all 122 tests passed, but the complexity check rejected `test_snapshot_reader.py`. After the fix in db5da41 the second run restored the archives from the cache and is green |
| A20 | `harness.sh` on db5da41 | Exit code 0, 122 passed in 309.81 s, 295 functions checked without a CRAP violation |
| A2, A4, A5 | `test_code_structure.py` | Pass. `test_A2` failed at first, because it took the test helper for application code. The user agreed to rename the helper and to rewrite the branch, so the commits have new hashes: db5da41, which the GitHub runs above name, is now 3170ff5 |
| A16, A18 | `test_code_structure.py`, corrected with the user's consent | `test_A16` passes with the current code. `test_A18` fails on the link to vis-network without a version, which phase 5 changes |

### Baseline of the old code
Recorded in `baseline/baseline.json` by `baseline/record.py`, and in `baseline/browser.json.gz` by `baseline/browser_check.py`.

| Page | SQL queries, human / mouse | Median time in ms, human / mouse |
|---|---|---|
| gene | 3 / 3 | 5.6 / 4.5 |
| transcript | 10 / 8 | 131.0 / 100.2 |
| exon | 7 / 6 | 25.1 / 17.3 |
| multiple | 32 / 28 | 101.1 / 47.0 |
| network | 0 / 0 | 51.7 / 8.3 |
| nease | 2 / 2 | 42.9 / 28.0 |

Memory: 2,166 MB with two gunicorn workers (`measure_pss.py`, master 629 MB, workers 763 and 774 MB). It was measured while other tests were running.

Nodes and edges drawn at first load: human transcript 11/10, 9/13 and 189/189; mouse transcript 3/2, 9/9 and 14/13; human network 100/1,296; mouse network 33/132; human and mouse multiple-query page 8/16 and 7/10.

### Findings
- **Mouse network analysis fails with the published data.** In the mouse `DDI.pkl` of Zenodo, 13,026 of 30,400 edges have no `confidence`. `network_analysis.py` reads this value without a default, so the page returns HTTP 500 as soon as two submitted proteins interact through such an edge. Two of the first 94 mouse genes were enough. The error is older than this task and was not fixed, because this task must not change behaviour. It is reported as issue #78.
- The mouse file also names a confidence `medium`, where the other files say `mid`.
- `ppi_data_mouse` holds six rows, all with human IDs. Residue evidence therefore cannot be covered for mouse; PLAN.md had asked for it.
- The NEASE result page asks Enrichr for its list of libraries each time it is opened. The snapshot tests replace that answer.

## Phase 2: dead code, logging and data access (2026-12-22)
Three commits: "Remove unused code, templates and static files", "Send the messages of the web app and NEASE to logging" and "Collect all SQL statements in Process/queries.py". No golden file changed.

| Criterion | Command | Result |
|---|---|---|
| Search before deletion | `git grep` for every name in ADR 0010 | Only the definitions, the complexity baseline and the acceptance test mention them |
| A6 | `test_code_structure.py -k test_A6`, which includes `manage.py check` and `collectstatic` | Pass |
| A7, A9, A11, A22, A23 | `baseline.sh new python -m pytest test_code_structure.py` | 5 passed |
| A8 | `test_A8` with production settings and an empty PostgreSQL 16 | Pass. `test_logging.py` checks the same with SQLite in the harness |
| A10 | `test_A10` with the human folder mounted a second time as the organism `extra`, and database views for its tables | Pass. The first attempt failed, because `nease/load.py` had imported the dictionary of organisms by name; it now reads it through the module |
| A19 | `test_nease_runs.py` | 8 passed |
| A1, A2 | `test_page_snapshots.py`, `test_nease.py`, `test_structure_snapshots.py`; `git diff 941c095` on the old golden files | Pass after every commit; the diff is empty |
| A20, item 6 | `harness.sh` | Exit code 0, 122 passed in 368 s, 281 functions checked without a CRAP violation |
| A20, items 5 and 1 | The tests of `harness.sh` in two or three containers at once, then `crap.py` on the combined coverage and `manage.py check` | 125 passed each time, no CRAP violation. On the final code of phase 2, `harness.sh` itself: exit code 0, 125 passed in 256 s, 300 functions checked without a CRAP violation. It was not run separately for item 5 |

Sample of the new log at level INFO:
```
22:34:23 INFO domain.views: Submitted NEASE job with params: human, Standard, 0.05, False, False, 0.05, 0.95, False, ['high']
22:34:23 INFO domain.nease.process: Delta PSI column was not found. Proceeding with all events (no filtering)
22:34:30 INFO domain.nease.nease: No known linear motif are affected by AS
22:34:35 ERROR domain.views: NEASE run failed
```

### Findings
- With production settings, Django did not write the traceback of an unhandled error to the console. The user asked for it, so `production.py` now sends Django's errors to the container log. `test_logging.py` raises an error in a page and finds its traceback once; without the setting the test fails.
- `nease/file_equality_check.py` read `/home/elias/DIGGER/...` and was not imported anywhere. It was deleted with the user's consent.
- After these two changes the tests of `harness.sh` ran in three containers: 126 passed, no CRAP violation. A7, A9 to A11, A22 and A23 pass.
- `queries.py` was not yet run against PostgreSQL with data. That is part of A21 in phase 5.

## Phase 3: views and named results (2026-12-22)
Four commits: 48cc2a8 (named results), 735272f (NEASE result context), 00939c9 (domain view) and 8ad52c5 (search forms). `views.py` went from 1,061 lines at 941c095 to 913. No golden file changed.

| Criterion | Command | Result |
|---|---|---|
| A7, A9, A11, A13, A22, A23 | `baseline.sh new python -m pytest test_code_structure.py` on 8ad52c5 | 6 passed |
| A12 | Reading the diff; `test_page_snapshots.py`, `test_nease.py`, `test_nease_runs.py`, `test_structure_snapshots.py` | `_nease_result_context` and `exd.domain_view` are the only definitions; the tests pass. `test_A12` itself, which starts the first three of these files, was not run |
| No change in the HTML | `baseline/compare_pages.py` with the code of 941c095 and of 8ad52c5 | 878 requests, 439 per organism: random transcripts, exons, genes and lists, and 31 inputs for each search field. Status, redirect target and HTML are identical. Two pages return HTTP 500 in both versions and are compared by status only |
| A20 | The tests of `harness.sh` in three containers at once, then `crap.py` on the combined coverage and `manage.py check`, on 8ad52c5 | 126 passed, 305 functions checked without a CRAP violation, no issue found by the check. `harness.sh` itself was not run |

### Differences that were kept
- A fresh NEASE run shows the submitted analysis name; a reopened run uses `get_custom_name()`.
- The first domain is chosen by comparing the number of original edges with the number of confidence groups, which is always four.
- `enable_Proteinview` has a limit of 70 original edges for exons and of 200 edges in total for transcripts.
- The first exon form cuts off the version before it looks for commas, so `ENSE1.1,ENSE2` searches only the first ID. The other forms look for commas first.

### Findings
- **Some human exon pages return HTTP 500.** Two of 130 random exons failed, ENSE00003805136 and ENSE00003647082, with `KeyError: 'False'` in `TranscriptsID_to_table`. The lookup of the gene returns `False` when it finds no NCBI gene ID, and the page then uses this value as an ID. The error is older than this task and was not fixed, because this task must not change behaviour. It is reported as issue #79.

## Phase 4: graph data as JSON and shared templates (2026-12-23)
### Commit 1: snapshot reader (2026-12-23)
Both readers accept the old JavaScript objects and the new JSON scripts. No application code and no golden file changed.

| Criterion | Command | Result |
|---|---|---|
| A15, A3 | `baseline.sh new python -m pytest test_code_structure.py -k 'A3 or A14 or A15'` | `test_A3` and `test_A15` pass. `test_A14` fails, as expected before item 4, because four modules still write JavaScript objects |
| A15 on pages without item 4 | `dpython.sh -m pytest domain/test_page_snapshots.py domain/test_structure_snapshots.py domain/test_snapshot_reader.py` | 40 passed |
| Changes are noticed in the JSON form | `test_reader_notices_changes_in_json` | A missing node, a missing edge, another label, another endpoint and another confidence are each noticed |
| Fast checks | `fast.sh` | 72 passed, no CRAP violation |

The reader expects one flat list per graph. Each item names its confidence, and `width` is a multiple of `WIDTH_SCALE`. This is the form that `test_A3`, `test_A14` and `test_A15` use.

### Commits 2 to 5: graph data as JSON
Four commits, one per graph: f44c0cb (protein), 3c47911 (domain), 9952c26 (multiple queries) and 764159c (network analysis). Commits 6 and 7 share the templates. A last commit splits `vis_pv_node_`, whose complexity had grown to 12.

| Criterion | Command | Result |
|---|---|---|
| A1, A2 | `test_page_snapshots.py` and the page tests of `test_structure_snapshots.py` after every commit | Pass; no golden file changed |
| A3, A7, A9, A11, A13, A14, A15, A17, A22, A23 | `baseline.sh new python -m pytest test_code_structure.py`, before the split of `vis_pv_node_` | 10 passed |
| A14 | `git grep` for `{id:` and `{from:` in the Python files of the app | No match |
| A16 | `browser_check.py compare` after every graph and template commit and on the final code | No page differs from 941c095. The script `test_A16` itself was not run |
| A17 | Reading the templates; `test_A17` | Exon and transcript include `protein_view.html`, `domain_view.html`, `interaction_view.html` and `canvas_height.html`. Both NEASE pages extend `nease_result_base.html`. The visualization templates went from 5,063 to 3,357 lines |
| Same content for more inputs | `compare_pages.py content` on the final code | 878 requests, 439 per organism: status, redirect, text, tables and graphs are the same as with 941c095 |
| Same colours, widths, lengths and options | A one-time script that reads the complete nodes, edges and options from vis-network, on 764159c without the shared templates | 68 states of 8 pages are identical |
| Example walk-through | A one-time script that clicks through all steps in the old and the new code | The 10 steps show the same text, tab, position and highlighted element, without a script error |
| A20 | The tests of `harness.sh` in three containers, `crap.py` on the combined coverage, `manage.py check` | 133 passed, 312 functions checked without a CRAP violation, no issue found. After the split of `vis_pv_node_`, only `test_nease_runs.py` was not repeated. `harness.sh` itself was not run |

`phase4-pages.jpg` shows one human page of each kind with its views.

### Differences
- When the graph of a multiple query cannot be built, the page now shows its tables without a graph. Before, a second error led to HTTP 500.
- A page whose domains have no interactions gets an empty DomainView instead of a script error. This follows from the code and was not tried in the browser.
- Exon and transcript keep their visible differences as parameters of the shared templates.
- The start value of the ProteinView filter is now read from its list on both pages. The exon page had `PPI` as a fixed value, which is also the first entry of the list.

### Findings
- **The domain list of the exon page has no effect.** The graph always shows the domain that was preselected, also when the list names another one. For ENSE00000654697 the list starts with PF04692, while the graph shows PF00341. Four of the ten sampled exons with several domains offer more than one entry, and all four are affected. 941c095 behaves the same, so it was not fixed here. 6,265 human and 5,728 mouse exons encode more than one domain. It is reported as issue #80.
- The ProteinView of the exon page asks for `network_legend.png`, which does not exist, so its legend is missing. Only `network_legend.webp` exists. The snapshots contain the wrong name, so it was not changed. It is reported as issue #81.

## Phase 5: browser libraries and final check (2026-12-23)
`vis-network` 10.3.2 and `feather-icons` 4.29.2 are pinned with integrity hashes (fbdd423, ADR 0015).

### Verifier (Haiku), range 941c095..fbdd423
| criterion | verdict | evidence |
|---|---|---|
| A18: vis-network 10.3.2 and feather-icons 4.29.2 pinned, with integrity and crossorigin | PASS | `dpython.sh -m pytest -q /repo/tests/acceptance/test_code_structure.py -k test_A18` gave "1 passed, 22 deselected in 11.89s", exit 0. Separately, curl of the two pinned URLs plus `openssl dgst -sha384` gave `sha384-qEqAs1VsN9WH2myXDbiP2wGGIttL9bMRZBKCl54ZnzpDlVqbYANP9vMaoT/wvQcf` (feather, 76,047 bytes) and `sha384-rNcvTc5qbpL2GvGmlRIqi/4sW5xItNOHoR0qUpR8PPmM+QFIQm3cOARvBkk7yv2U` (vis, 646,088 bytes). Both match the attributes in the three templates. `git grep unpkg` (outside docs) finds only these three pinned lines plus two test lines. |
| A16: browser graphs equal to 941c095 (nodes, edges, labels, confidences, console errors) | PASS | `bash docs/work/code-structure/baseline/baseline.sh new python /baseline/browser_check.py compare`, exit 0. Final line: "different: none". The per-page lines (for example "human network 1 states, 1 different") count distinct graph states, not differences; the compare itself (`old != new` against browser.json.gz recorded at 941c095) is the pass condition. Console errors (404 on exon pages, vis font option error on network pages) equal the recorded ones. |
| A20: full harness passes | PASS | `bash .claude/skills/verify-repo/scripts/harness.sh`, exit 0. Output: "tests PASS (133 passed, 34 warnings in 390.09s)", "check PASS", "{"functions_checked": 312, "violations": []}", "crap PASS". |
| A1: golden NEASE snapshot and recorded files unchanged | PASS | `git diff --diff-filter=MDR --name-only 941c095 HEAD -- container/domain/test_files/golden/` gave 0 files. `--diff-filter=A` gave 25 new files, all `structure_*`. The golden snapshot tests passed in the harness run above. |
| A21: gunicorn with production settings and PostgreSQL 16, both organisms, NEASE run and reopen | BLOCKED | `DIGGER_PRODUCTION_URL` is unset, `docker ps` shows no running containers, and no disposable gunicorn/PostgreSQL 16 stack was started. Starting one needs the full data import and was not run in this verification. |
| A4: green pull request run on HEAD, `pull_request` as the only trigger | BLOCKED | `git status -sb` shows origin/code-structure at 03034f3, with HEAD two commits ahead (fbdd423 unpushed). `gh run list` shows run 51300008838 on 03034f3, still in_progress, and no run for HEAD. The workflow file has `on: pull_request` only. |

### Checks after the verifier
| Criterion | Command | Result |
|---|---|---|
| A21 | `test_A21` against a disposable stack: `postgres:16`, `migrate`, `import_datasets`, the `digger-web` image with the gunicorn flags of `start.sh` and production settings. The recorded network jobs, NEASE run files and `NeaseSavedRun` rows were copied into it | Passes. Every recorded page, and a new and a reopened NEASE run for human and mouse. No error or traceback in the server log |
| A4 | Pull request #77, run 51332548798 on e005598 | Green |
| Page times | Median of 10 requests per page, 941c095 and the branch in turn, two rounds | No page of the branch is more than 10 % slower |
| Memory | `measure_pss.py 2`, 941c095 and the branch | 2,206 MB before and 2,163 MB after |
| Mutation | `harness.sh --mutation --base 941c095` | 133 passed, no CRAP violation in 237 changed functions. Mutation score 0.60 (1,207 of 2,020 killed, 71 without a covering test), below the informational minimum of 0.7 |

### Codex adversarial review (`codex-adversarial.md`)
**Act on**
- Finding 5, two behaviour changes (a multiple query without a graph no longer returns HTTP 500, and domains without interactions get an empty DomainView): the user accepted both on 2026-12-23.
- Finding 6, final checks missing: done above, except A4, which needs a push.

**Consider**
- Finding 1, `browser_check.py` does not read the confidence of an edge: true, because `readGraph` removes it. The confidence switches change which edges are drawn, so it is checked indirectly, and a one-time comparison of complete edges on 764159c found no difference.
- Finding 2, the browser check does not open a NEASE pathway visualisation: true. It should be clicked once during the server test.

**Dismiss**
- Finding 3, submitted IDs at DEBUG level: A8 is about production settings, which log INFO, and the old code printed these values always.
- Finding 4, sorted cells and rows in the snapshot reader: this is intended, because the order differs between processes (PLAN.md, phase 1).

## Shortcuts
- The saved NEASE runs and network jobs behind `baseline.json` stay in `.claude/.cache/baseline-941c095` on the laptop. On another machine, `baseline.sh prepare` and both recordings have to be repeated.
- The Docker build step of the workflow was not rehearsed locally, because it would replace the local image `digger-web`.
- The script that built the A21 stack was a temporary file and is not in the repository.

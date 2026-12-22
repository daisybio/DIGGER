# PLAN: DIGGER code structure (phase 4 of the audit)
Spec: SPEC.md · Tier: M

After every commit: page snapshots, golden NEASE snapshot, full enrichment table and the new snapshots pass, and the golden files are unchanged (A1, A2). The full harness runs once at the end of each item. Heavy checks run one at a time.

## Phase 1: safety net
- Goal: every page that the restructuring touches has a recorded reference for human and mouse, and GitHub runs the harness on pull requests.
- Commits: (1) additional snapshots and baselines, (2) browser check, (3) workflow.
- Touches: `container/domain/test_*.py`, new files in `test_files/golden/`, `verify-repo` scripts and their description, `.github/workflows/tests.yml`. No application code.
- Details:
  - Mouse inputs are chosen so that the pages contain domains and missing domains. The mouse data holds no residue evidence (EVIDENCE.md, phase 1). NEASE uses `Standard.tsv` for human and `rMATS.txt` for mouse.
  - Run IDs, dates, job links and CSRF tokens become placeholders. The new tests compare table cells in order, because the existing test sorts the words of a row. Values whose order differs between processes are sorted within their cell only.
  - The browser check counts nodes and edges in headless Chromium and collects console errors. It is a prototype first; if it does not work reliably, the fallback is a check by hand in the browser, and SPEC.md is updated with the user's consent.
  - Graph references keep each node and edge as a structured record, so that endpoints, labels and confidences stay together.
  - Search-form requests (A22), the stub for Enrichr (A23), query counts (A11), page times and memory are recorded with the unchanged code.
  - The workflow builds the app image and the verification image, downloads the archives with retries, checks their checksums, caches them and builds the database in every run.
- Checks: new snapshot tests pass twice in separate processes; each deliberate change makes them fail (A3); a changed archive is refused (A5); acceptance tests A2, A3, A5, A22, A23.
- Evidence: recording commands, duration and size of the new files, node and edge counts per page.
- Rollback: revert the commits; no application code is affected.
- Runs on: laptop. A4 needs a pull request, so the branch is pushed and a draft pull request against master is opened at the end of this phase. The user agreed to this on 2026-12-22.

## Phase 2: dead code, logging and data access
- Goal: unused code is gone, messages go through `logging`, and SQL lives in one module.
- Commits: (1) item 6, (2) item 5, (3) item 1.
- Touches: `domain/Process/`, `domain/nease/`, `domain/views.py`, settings, static files, `domain/database/`.
- Details: search again for callers before deleting, including names used in templates and strings. `queries.py` returns the same data frames, column names and row order as the current statements. Names in `nease` that saved runs refer to stay importable. `test_shared_data.py` uses `process_data.engine` and changes together with item 1.
- Checks: acceptance tests A6 to A11 and A19; `collectstatic`; harness.
- Evidence: search results before deletion, query counts, a sample of the new log.
- Rollback: revert the single commit of the item.
- Runs on: laptop.

## Phase 3: views and named results
- Goal: views only read the request, call `Process/` and render.
- Commits: (1) named results in `Process/`, (2) merged NEASE result context, (3) merged domain view, (4) shared symbol lookup and ID clean-up of the two search forms.
- Touches: `domain/views.py`, `domain/Process/`.
- Details: differences between the copies are kept, not smoothed over. Known ones: a fresh run shows the submitted analysis name, while a reopened run uses `get_custom_name()`; the first domain is chosen by comparing the number of original edges with the number of confidence groups; `enable_Proteinview` has different limits for exons and transcripts.
- Checks: acceptance tests A12, A13 and A22; harness.
- Evidence: list of the differences that were kept.
- Rollback: revert the single commit.
- Runs on: laptop.

## Phase 4: graph data as JSON and shared templates
- Goal: Python returns data, templates turn it into graphs, and duplicated template parts exist once.
- Commits: (1) snapshot reader, (2) item 4, (3) item 3.
- Touches: `transcript.py`, `exonstodomain.py`, `network_analysis.py`, `mutliple_query.py`, the visualization templates, `test_page_snapshots.py` (reader only).
- Details: JavaScript constants such as `CHOOSEN` and `L1` cannot be written in JSON. Python sends their names, and one script in the templates replaces them with the values. Item 4 is split into one commit per graph type.
- Checks: acceptance tests A14 to A17; browser check before and after (A16); harness.
- Evidence: node and edge counts before and after, screenshots of one page of each kind.
- Rollback: revert the single commit.
- Runs on: laptop.

## Phase 5: browser libraries and final check
- Goal: pinned libraries, and everything proven together.
- Commits: (1) item 8, (2) evidence.
- Touches: `base.html`, `nease_setup.html`, the NEASE result template.
- Checks: acceptance test A18; browser check; gunicorn with PostgreSQL (A21); comparison of time and memory with the baseline from phase 1; `/verify-phase` with the Haiku verifier, Codex adversarial review and `harness.sh --mutation --base 941c095`; green run on the pull request (A4).
- Evidence: all results in EVIDENCE.md; the user tests on the server before merging.
- Rollback: revert the commit.
- Runs on: laptop, then the server (user).

## Codex critique
| # | Point | Decision | Reason |
|---|---|---|---|
| 1 | The PostgreSQL test can pass although NEASE fails, because errors also return HTTP 200 | act on | A21 now requires the result page, a filled table and a reopened run |
| 2 | Equal counts and sorted words can hide changed endpoints or confidences | act on | Graphs are recorded as structured records; A3 and A16 changed |
| 3 | A test uses `process_data.engine`, and A11 allows any increase up to 30 queries | act on | The test changes with item 1; A11 compares with recorded counts |
| 4 | Snapshots of the forms do not show that a submitted search still works | act on | New criterion A22 |
| 5 | The stub for Enrichr has no phase and no test | act on | New criterion A23, in phase 1 |
| 6 | A traceback can contain a submitted ID | act on in part | A8 now covers log messages only. Filtering exception texts would be new behaviour |
| 7 | The cached database can be out of date | act on | Only the archives are cached |
| 8 | Several commits per item and an early draft pull request differ from the agreed sequence | act on | The user agreed to both on 2026-12-22; ADR 0010 records it |
| 9 | Speed and memory have no baseline procedure | act on | Recorded in phase 1; differences above 10 % are investigated |

## Blind acceptance tests
Codex wrote `tests/acceptance/test_code_structure.py` from SPEC.md alone. It was committed unchanged. Points found while reading it:
- `test_A18` cannot pass. It requires `feather-icons` on the gene, transcript or exon page, but only the NEASE pages load it. Proposed correction: also request `/nease_analysis`. This waits for the user's decision and is needed in phase 5.
- `test_A14` looks for graph data that is a list directly in the template context. Today the transcript page holds one list per confidence in a dictionary. SPEC.md asks for lists of dictionaries, so phase 4 either passes flat lists or proposes a change of the test to the user.
- `test_A3` feeds JSON to the snapshot reader, so it passes only after the reader changes in phase 4. In phase 1, A3 is shown by deliberate changes to recorded pages.
- `test_A11`, `test_A16`, `test_A21`, `test_A22` and `test_A23` read recordings of the unchanged code from the file named in `DIGGER_BASELINE`. Phase 1 creates this file in the format that the test file describes. `test_A16` also needs Playwright in the verification image, which is not a runtime dependency.
- `test_A16` cannot pass, for three reasons found in phase 1. Playwright calls `vis.Network` in `wait_for_function`, which raises an error, so the expression needs `Boolean(...)`. The test compares the networks of a page in the order Chromium returns them, and that order varies. It requires a drawn graph on the NEASE page, but NEASE draws with plotly, not with vis-network. `baseline/browser_check.py` checks A16 without these problems. The correction of the test waits for the user.

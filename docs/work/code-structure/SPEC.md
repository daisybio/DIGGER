# SPEC: DIGGER code structure (phase 4 of the audit)
Tier: M · Date: 2026-12-22

## Goal
The web app is easier to read and change, and GitHub tests every pull request, with no change in behaviour, page content or scientific results.

## Non-goals
- The section "Related findings that change scientific results" in NOTES.md: pathways with the same name, the mouse list of non-coding exons, and the input type `Spycone`. The code keeps its current behaviour there.
- `preprocess/`, a new frontend framework, moving the graphs into a database, and a NEASE job queue.
- Renaming `mutliple_query.py`.
- One shared template for the whole exon and transcript pages. They share only the network-view parts.
- Mutation testing and the NEASE sweep of 6,912 cases in GitHub Actions.

## Constraints
- One branch, `code-structure`, small commits that each belong to one item, and one pull request, opened as a draft at the end of phase 1. The user tests on the server before merging.
- The recorded files in `container/domain/test_files/golden/` that exist at commit 941c095 are never regenerated or edited.
- Shared graphs and cached views are never modified (ADR 0009). No database connection is opened before the workers fork.
- NEASE runs saved before this change still open, so the module and class names stored in their pickle files stay importable.
- Python 3.12, Django 5.2 and PostgreSQL 16 stay. No new runtime dependency.
- Python runs locally only in the `digger-verify` image. The laptop has 15 GB of RAM, so heavy checks run one at a time.
- Local data equals Zenodo record 14770005 for human and mouse since 2026-12-22. The server uses the same data.

## Interface / usage sketch
Order of the work: additional snapshots, continuous integration (item 7), dead code (6), logging (5), data access (1), views (2), graph data as JSON (4, preceded by a commit for the snapshot reader), shared templates (3), browser libraries (8).

- URLs, form fields and response formats stay as they are.
- `domain/Process/queries.py` holds every SQL statement of the web app and is the only module in `Process/` that uses `settings.DATABASE_ENGINE`. Other modules call its functions.
- `domain/Process/load_data.py` stays the only loader of the page data and defines the list of organisms. `domain/nease/load.py` loads the NEASE tables for each of these organisms that has a folder in `domain/nease/data/`.
- Functions in `Process/` that return more than three values return a named result, such as a dataclass or `NamedTuple`.
- Functions that build graphs return lists of dictionaries. Templates receive them through Django's `json_script`.
- Each module logs through `logging.getLogger(__name__)`. The settings send messages from level INFO to the container log.
- `.github/workflows/tests.yml` runs on the event `pull_request` only.

## Acceptance criteria
"Both organisms" means human and mouse with the same set of checks.

| ID | Criterion (observable) | Check (command or script) | Expected evidence |
|---|---|---|---|
| A1 | The existing page snapshots, the golden NEASE snapshot and the full enrichment table are unchanged after every commit | `test_page_snapshots.py` and `test_nease.py`; `git diff 941c095 --` on the golden files | Tests pass; the diff is empty |
| A2 | Snapshots recorded with the unchanged code exist for both organisms: gene, exon, transcript and network pages, the multiple-query page, both search forms, a fresh NEASE result, the same run reopened, the example result, and the NEASE tables with the full enrichment table | pytest against new golden files; `git log` on these files | Each file has one recording commit, made before any restructuring; tests pass after every later commit |
| A3 | A changed cell, a missing row, a missing graph edge, or an edge with another endpoint or confidence makes the new snapshot tests fail, also when all counts stay the same | A deliberate change of each kind, reverted afterwards | One failure per change |
| A4 | A pull request starts one workflow that runs `harness.sh` on data from Zenodo for both organisms. A push without a pull request starts none | The Actions page for this pull request; the triggers in the workflow file | A green run that includes the snapshot tests; `pull_request` is the only trigger |
| A5 | The workflow checks the downloaded archives before using them. Only the verified archives are cached; the database is built from them in every run | Checksums in the workflow, tried locally with a changed file; the cache step in the workflow file; a second run | A changed archive stops the job; the second run restores the archives and passes |
| A6 | The dead code listed in ADR 0010 is gone and nothing refers to it | `git grep` for each name; `manage.py check`; `collectstatic` | No matches outside `docs/`; both commands succeed |
| A7 | `domain/` contains no `print` call except in `management/commands/` and tests | Search of the syntax tree for calls of `print` | No match |
| A8 | With production settings, an ordinary INFO message and the traceback of a failed NEASE run reach standard output or standard error. The log messages of the app do not contain submitted gene lists. The text of an exception in a traceback may contain a submitted value | pytest that submits a network job and a failing NEASE run and captures the formatted log | INFO message and traceback present; submitted IDs absent from the log of the successful network job |
| A9 | SQL and `DATABASE_ENGINE` appear in `Process/` only in `queries.py`, and `views.py` contains no SQL | `git grep` for `read_sql`, `SELECT` and `DATABASE_ENGINE` | Matches only in `queries.py` |
| A10 | The NEASE loader has no fixed list of organisms. An organism without a NEASE folder still has working gene pages, and the app starts | pytest with a temporary extra organism | The app starts; NEASE data exists for human and mouse only |
| A11 | No covered page needs more SQL queries than before | Query counts per page and organism, recorded with the unchanged code | Each count is at most the recorded one |
| A12 | The result context of a NEASE run is built in one function, and domain nodes and edges are merged in one function | Reading the diff; the NEASE and page snapshots | One definition of each; snapshots pass |
| A13 | No function in `Process/` returns a plain tuple of more than three values | Search of the syntax tree for `return` statements | No match |
| A14 | No Python code builds JavaScript objects by joining strings. A label that contains quotes, `<` or `</script>` reaches the browser as data | `git grep` for `{id:` and `{from:`; pytest with such a label | No match; the label is unchanged after parsing the JSON |
| A15 | The changed snapshot reader accepts the old and the new form. It passes on the code before item 4 and still reports a missing node or edge | pytest on the commit that changes only the reader | Pass without item 4; failure after removing an edge |
| A16 | In a real browser, the exon, transcript, multiple-query, network and NEASE pages draw the same graphs as before: the same node IDs and labels, edge endpoints and confidences, also after using each switch for domain and confidence | NEEDS-CHECK: script with headless Chromium, run on 941c095 and on the branch | Equal graphs; no new console errors |
| A17 | The two NEASE result pages extend one base template, and exon and transcript include the same network-view parts | Reading the templates; snapshots and A16 | No duplicated blocks for these parts; checks pass |
| A18 | `vis-network` 10.3.2 and `feather-icons` 4.29.2 load with a fixed version, an integrity hash and `crossorigin` | `git grep unpkg`; hash computed from the downloaded file; A16 | Every unpkg link is pinned and has a matching hash; the browser loads them |
| A19 | NEASE runs saved by the old code open and give the same pathway table | `test_nease_runs.py` | Pass |
| A20 | The full harness passes | `harness.sh` after every item | Exit code 0 |
| A21 | Production still works with PostgreSQL | gunicorn with production settings and PostgreSQL 16: pages, one NEASE run and the same run reopened, for both organisms | Status 200, the expected result page rather than the form or an information page, and a filled result table |
| A22 | Both search forms react to input as before, for both organisms | Requests recorded with the unchanged code: valid IDs, gene symbols, IDs with spaces or a version suffix, unknown input and symbols with several matches | Same redirect target or message |
| A23 | The classic NEASE enrichment behaves as before | pytest with a stub in place of Enrichr, for a successful and a failing response, recorded with the unchanged code | Same table and same error response; no network access |

## Expected results
- No measurable change in speed or memory. The baseline is recorded in phase 1 with `docs/work/audit-improvements/measure_pss.py` and with the median time of five requests per page after a warm-up. A difference of more than 10 % is investigated.
- `views.py` (1,061 lines) and the two NEASE templates (2,426 lines together) become clearly shorter. This is not a pass criterion.
- The Zenodo archives are 151 MB. The first workflow run of a pull request is slower because it downloads them and builds the database; later runs use the cache.

## Open questions
- How to count drawn nodes and edges in a headless browser (A16). To be settled by a prototype before item 4.
- Whether the classic NEASE enrichment can be covered. It calls the online service Enrichr, so it is left out of the snapshots and of GitHub Actions; A23 checks the code around it with a stub.
- Whether the GitHub runner has enough memory and time for the full harness. To be settled by the first run.

## Decisions
- [0008: No NEASE job queue, and code structure comes later](../../decisions/0008-audit-scope.md)
- [0009: Load the data once and share it between workers](../../decisions/0009-share-data-between-workers.md)
- [0010: Scope and order of the restructuring](../../decisions/0010-code-structure-scope.md)
- [0011: Snapshots cover human and mouse equally](../../decisions/0011-snapshots-human-and-mouse.md)
- [0012: GitHub Actions test pull requests with the Zenodo data](../../decisions/0012-ci-with-zenodo-data.md)
- [0013: SQL in one module, two loaders with one organism list](../../decisions/0013-data-access-modules.md)
- [0014: Logging instead of print](../../decisions/0014-logging.md)
- [0015: Browser libraries are pinned on unpkg](../../decisions/0015-pin-browser-libraries.md)

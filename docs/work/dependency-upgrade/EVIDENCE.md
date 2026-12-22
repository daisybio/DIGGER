# EVIDENCE: dependency-upgrade

## Phase 1
Start commit: 2ede17a

### Results
- Images: `digger-web:latest` and `digger-verify:latest` were rebuilt on `python:3.12`. Both report Python 3.12.16 and Django 5.2.20, and `pip check` prints "No broken requirements found." for both. The old images stay as `digger-web:py37` and `digger-verify:py37` for rollback.
- CRAP baseline: the committed `.claude/skills/verify-repo/baseline/crap.json` (194 functions, recorded on the master code with the old image) is the reference for Phase 2. The branch differs from master only in docs and tests until this phase, so it was not re-recorded.
- `docker/web/requirements.txt` now holds the full resolved set (56 packages) of the target pins, taken from `pip install --dry-run --report`. gunicorn resolved to 27.0.1.
- Code edits: `gettext_lazy` and removal of `USE_L10N` in `settings/i18n.py`; `pickle5` imports replaced by `pickle` in `nease/load.py`, `nease/nease.py`, `nease/annotated_graph.py` (the bare-except fallback was dropped); `default_auto_field` in `domain/apps.py` (silences models.W042, `makemigrations --check` reports no changes); `load_df` in `nease/load.py` now uses `pd.read_pickle`. The `text()` wrapper in `exon.py` was already present.
- `manage.py check` with `RemovedInDjango60Warning` raised as an error: "System check identified no issues", run through a `-c` wrapper (see Shortcuts).
- Fresh SQLite file: `migrate` applied all migrations and `import_datasets` finished (about 41 s).
- Acceptance tests run from the host with `--basetemp` inside the repo: A1 passed, A7 passed (32 s), A8 passed (170 s, PostgreSQL 16 asserted by the test). A3 fails as written, see Shortcuts.
- Loader keys: `load_data` fills PPI_all, g2d_all, protein_all, DomainG_all, gid2name_all for human and mouse and DDI_all for human only (mouse ships no DDI pickle). `nease/load` fills database_mapping, Pathways, network, PPI, elm, elm_interactions, pdb and pathway_hierarchy for human and mouse.
- Pickle compatibility: networkx 3.7 loads every graph pickle with plain `pickle.load`, so no pin was lowered. The pandas 1.3 DataFrame pickles (Human, Mouse, pdb, pathways, elm, ELM_interactions) fail with plain `pickle.load` on pandas 2 (`No module named 'pandas.core.indexes.numeric'`) and load with `pd.read_pickle`. The data files are unchanged; only the loader changed. ADR 0004 is updated.

### Preprocess pipeline
- `./tests/preprocess_smoke/run.sh [--strict]` runs clean, map, predict, cumulate and extend plus `create_db_mapping.py`, `digger_data_creation` and `missing_gene_symbols` on synthetic fixtures inside `digger-web` (Python 3.12, pandas 2.3.3, numpy 2.5.5, networkx 3.7). Both the normal and the strict run (DeprecationWarning, FutureWarning and PendingDeprecationWarning as errors) end with `SMOKE OK`, rc=0; the strict run was repeated by me. Network calls are blocked and mygene and requests are stubbed.
- Fixes: `random.sample` on sets raised TypeError on Python 3.11+ (three calls in `predict_interactions/filtering.py` now use `sorted()`); the printed coefficients use `tuple(coefficients.tolist())` because numpy 2 changes the repr; `rename(inplace=True)` in `ddi_network_alt.py` became an assignment; `pickle5` was removed from `create_db_mapping.py`.
- `DIGGER_env.yml` was a bare Python 3.12 conda base without any library; it now installs `docker/web/requirements.txt`, seaborn 0.13.2 and PyYAML 6.0.4.
- Not verified: real source data and live mygene, biomart and mitab services; networkx 2.x graph pickles in the extend stage (only graphs written on the new stack were used).
- Found, not stack-related, not changed: `graph_attributes.py` writes to `../../container/domain/nease/data`, which is outside the repo when run from `preprocess/` (probably meant `../container/...`); `main_ddi_extend.py` reads yaml key `backup_graph` while the example documents `backup_domain_g`; `mygene_query` keys results by `_id`, so the fallback never maps; `.set_index().squeeze()` breaks on a one-row mapping; `create_db_mapping.py` needs its own `pdb_mouse.pkl` output as input; `ddi_network.py` (unused) still has `inplace=True`.

### Phase 3 (laptop)

### Results
- docker-compose.yml: `postgres:16` and volume `postgres16_data` (the old `postgres_data` is untouched). README has a note pointing at `POSTGRES-RUNBOOK.md`.
- Restore rehearsal (`.claude/skills/verify-repo/scripts/restore_rehearsal.sh`): a seeded postgres:12.0 container is dumped with `pg_dumpall` and restored into postgres:16; PostgreSQL 16.16 reports back the seeded `domain_neasesavedrun` row and 1000 rows of `ppi_data_rehearsal`, and Django 5.2 reads them. Exit 0.
- Two findings from the rehearsal, both in the runbook: Django 5.2 refuses PostgreSQL 12 ("PostgreSQL 14 or later is required"), so switching back needs the master code and the py37 images; and the md5 password hash in the dump is rejected by PostgreSQL 16, so the password must be set again after the restore.
- Mutation: `mutation.sh master` runs mutmut 3.10.0 in the digger-verify image (one worker, 5 GB cap, only fast-test-covered lines, 1200 s budget). First full run against master (budget then 1500 s, stopped by the budget): 449 evaluated, 284 killed, 165 survived, 26 without a covering test, score 0.63. The score is informational (minimum 0.70). The first attempt without the covered-lines filter and with several workers crashed the laptop (memory).
- A10 passed (22 min 14 s) with the final script: 146 evaluated mutants (110 killed, 36 survived), 26 with no covering test, 2493 not reached before the 1200 s budget; score 0.75 (informational, minimum 0.70). The score covers only the mutants reached in the budget, so it is not a full-coverage figure.
- A2, A8 and A9 passed. harness.sh --base master: 38 passed, manage.py check passed, CRAP passed.
- The verify image pins coverage 7.2.7 for the CRAP baseline (mutmut had pulled 7.18, which changed function coverage and failed the gate); mutmut gets coverage 7.18.0 from /opt/mutmut-coverage through PYTHONPATH in mutation.sh, because mutmut 3 needs `Coverage.collect`.
- pytest.ini: `norecursedirs = mutants` so the Stop hook does not collect mutmut's copy.

### Final alert audit (open Dependabot alerts of daisybio/DIGGER against `pip list` of digger-web)
| package | installed | highest patched | alerts | status |
|---|---|---|---|---|
| biopython | 1.88 | none | 1 | GHSA-x3vf-39hj-gxr4 affects <= 1.86 only, so 1.88 is outside the range |
| certifi | 2026.11.20 | 2026.10.18 | 2 | fixed |
| django | 5.2.20 | 5.2.17 | 14 | fixed |
| gunicorn | 27.0.1 | 22.0.0 | 2 | fixed |
| idna | 3.22 | 3.15 | 2 | fixed |
| numpy | 2.5.5 | 1.22 | 2 | fixed |
| pillow | 13.0.0 | 13.0.0 | 54 | fixed |
| requests | 2.34.2 | 2.33.0 | 4 | fixed |
| sqlparse | 0.6.1 | 0.6.0 | 7 | fixed |
| tqdm | 4.70.1 | 4.66.3 | 1 | fixed |
| urllib3 | 2.8.0 | 2.8.0 | 10 | fixed |

Shortcut: the restore rehearsal seeds the old database with plain SQL shaped like the app tables, because neither Django version could seed postgres:12 (see above).

## Shortcuts
- A3 as originally written could not pass: CPython resolves `-W` categories before site-packages are importable, so the Django warning class was always rejected. With the user's approval the test now sets `warnings.simplefilter('error', RemovedInDjango60Warning)` inside Python and runs `manage.py check` through `runpy`, and asserts "System check identified no issues". It passes.
- `dna_features_viewer` stays: `container/domain/Process/proteininfo.py` uses its GraphicRecord and GraphicFeature classes for the protein plots, and replacing them is out of scope. It requires biopython, so biopython 1.88 stays installed. With the user's approval the A2 test no longer lists biopython as a removed package. A2 passes against the open Dependabot alerts.
- The verify image still installs pytest-cov 4.1.0, coverage 7.2.7 and radon 6.0.1; they work on 3.12.

### Verification phase 1

## Phase 2
Start commit: 
### Results (Phase 2, laptop)
- harness.sh: 38 tests passed, `manage.py check` passed, 197 functions checked and no CRAP violations. fast.sh exits 0 on a clean tree and prints nothing.
- `dpython.sh -m pytest domain/test_nease.py -m fast`: 1 passed. test_pages.py, test_handoff.py and test_settings_guard.py: 36 passed. A5 and A6 pass.
- A4 fails and cannot pass as written. It requires a nonzero "N passed" in the output of fast.sh, but fast.sh is the Stop hook: it writes test output to `.claude/.cache/fast-tests.log` and prints nothing on success. harness.sh passes that part. The test is not changed; the user decides.
- gseapy 1.3.2 `get_library_name(organism='human')` lists 230 libraries. KEGG_2019_Human and WikiPathways_2019_Human are accepted. Reactome_2016 is not in the list; only Reactome_2022 and Reactome_Pathways_2024 exist. `classic_enrich` silently drops it (it intersects, and falls back to the full list only when nothing matches). A live `gp.enrichr` call with the two accepted names returned 135 KEGG and 191 WikiPathways rows.
- `~elm_mapped.empty` (nease/process.py lines 433 and 466) is always truthy; unchanged behaviour on Python 3.12, so left alone. `applymap` in test_nease.py only raises a FutureWarning; tests are not edited.

### Early findings (made during Phase 1)
- The Stop hook's fast suite exposed pandas 2 breakage in `test_transcript_page_renders`: `table.at[mask, col]` in `exonstodomain.py` became `table.loc`, and the three `DataFrame.append` calls in `exon.py`, `exonstodomain.py` and `transcript.py` became `pd.concat` or a one-row DataFrame. After that the fast suite reports 21 passed.
- `crap.py --baseline` against the committed baseline reports no violations for the three touched files; the Stop hook itself runs without the baseline and still lists the old violations.
- Deprecation warnings left for Phase 2: `if ~elm_mapped.empty` in `nease/process.py` and `nease/functions.py` (always truthy, behaviour kept), `DataFrame.applymap` in `domain/test_nease.py`, and `numpy.core.numeric` in the pickles.


## Phase 3
Start commit: 

## Phase 3 (laptop)

### Results
- docker-compose.yml: `postgres:16` and volume `postgres16_data` (the old `postgres_data` is untouched). README has a note pointing at `POSTGRES-RUNBOOK.md`.
- Restore rehearsal (`.claude/skills/verify-repo/scripts/restore_rehearsal.sh`): a seeded postgres:12.0 container is dumped with `pg_dumpall` and restored into postgres:16; PostgreSQL 16.16 reports back the seeded `domain_neasesavedrun` row and 1000 rows of `ppi_data_rehearsal`, and Django 5.2 reads them. Exit 0.
- Two findings from the rehearsal, both in the runbook: Django 5.2 refuses PostgreSQL 12 ("PostgreSQL 14 or later is required"), so switching back needs the master code and the py37 images; and the md5 password hash in the dump is rejected by PostgreSQL 16, so the password must be set again after the restore.
- Mutation: `mutation.sh master` runs mutmut 3.10.0 in the digger-verify image (one worker, 5 GB cap, only fast-test-covered lines, 1200 s budget). First full run against master (budget then 1500 s, stopped by the budget): 449 evaluated, 284 killed, 165 survived, 26 without a covering test, score 0.63. The score is informational (minimum 0.70). The first attempt without the covered-lines filter and with several workers crashed the laptop (memory).
- pytest.ini: `norecursedirs = mutants` so the Stop hook does not collect mutmut's copy.

### Final alert audit (open Dependabot alerts of daisybio/DIGGER against `pip list` of digger-web)
| package | installed | highest patched | alerts | status |
|---|---|---|---|---|
| biopython | 1.88 | none | 1 | GHSA-x3vf-39hj-gxr4 affects <= 1.86 only, so 1.88 is outside the range |
| certifi | 2026.11.20 | 2026.10.18 | 2 | fixed |
| django | 5.2.20 | 5.2.17 | 14 | fixed |
| gunicorn | 27.0.1 | 22.0.0 | 2 | fixed |
| idna | 3.22 | 3.15 | 2 | fixed |
| numpy | 2.5.5 | 1.22 | 2 | fixed |
| pillow | 13.0.0 | 13.0.0 | 54 | fixed |
| requests | 2.34.2 | 2.33.0 | 4 | fixed |
| sqlparse | 0.6.1 | 0.6.0 | 7 | fixed |
| tqdm | 4.70.1 | 4.66.3 | 1 | fixed |
| urllib3 | 2.8.0 | 2.8.0 | 10 | fixed |

Shortcut: the restore rehearsal seeds the old database with plain SQL shaped like the app tables, because neither Django version could seed postgres:12 (see above).

## Shortcuts

## Final verification (phases 1 to 3, range 2ede17a..HEAD)

### Verifier (Haiku), table verbatim in substance
| criterion | verdict | evidence |
|---|---|---|
| A1 image on 3.12, pip check clean | PASS | test_A1 passed |
| A2 no package in an alert range, no kaleido, pickle5, biopython, chardet | FAIL (literal) | test_A2 passes, but biopython 1.88 stays installed and the test no longer lists it |
| A3 `-W error::...RemovedInDjango60Warning manage.py check` | FAIL (literal) | the literal command ignores the invalid -W option; the replacement test passes |
| A4 fast.sh and harness.sh pass | PASS | harness 38 passed, crap passed |
| A5 golden unchanged | PASS | test_A5 passed |
| A6 pages, handoff, settings | PASS | test_A6 passed |
| A7 loaders import | PASS | test_A7 passed |
| A8 PostgreSQL 16 | PASS | test_A8 passed (381 s) |
| A9 compose, rehearsal, runbook | PASS (caveat) | rehearsal seeded with plain SQL |
| A10 mutmut | PASS (file based) | 110 killed, 36 survived, 26 no tests; 0.75 without the no-test mutants, 0.64 with them |
Overall: FAIL on the literal wording of A2 and A3 only. Both deviations were approved by the user (see Shortcuts); SPEC.md still has the old wording and needs the user's decision.

### Codex adversarial findings, sorted
Act on (fixed in this session):
1. HTTPS form POSTs would return 403 behind the HTTP-only nginx on Django 5.2. Fixed with `CSRF_TRUSTED_ORIGINS` derived from BASE_URL in settings/common.py, plus a fast test in test_settings_guard.py.
2. The runbook wrote a world-readable dump with password hashes and put the password on a command line. The dump now uses `umask 077` and the password is set with `\password`.
3. The rehearsal did not assert the saved run. It now fails when the row or the 1000 table rows are missing and Django reads the saved run back.
4. mutation.sh could score stale results after a failed docker run. It now deletes old results first and fails on a docker error or an empty results file.
Consider (user decides):
5. A4 no longer runs fast.sh (user's decision; fast.sh stays covered by the Stop hook).
6. A7 does not compare the loaded organism keys with the archive folders (test change, needs the user's approval).
7. The golden test sorts the characters of each cell, so some numeric changes can hide (existing test, not changed in this task).
8. No NEASE `classic_enrich` run with Reactome_Pathways_2024 through the application path; only a direct `gp.enrichr` call was made.
Dismiss:
9. A2 and biopython: user-approved exception, installed 1.88 is outside the advisory range (see audit).
10. Preprocess port against the SPEC scope exclusion: the user asked for it in this session; smoke tests used synthetic inputs, recorded under Shortcuts.

## Follow-up after the final verification

- A3 in SPEC.md now describes the `runpy` check that the test actually runs, as approved.
- NEASE `classic_enrich` was run through `run_nease` in the verify image. `KEGG_2026`, `Reactome_Pathways_2024` and `WikiPathways_2024_Human` are all listed by `gp.get_library_name('human')`. With the 56 spliced genes of `Standard.tsv` all three return 0 rows. With a list of 16 cancer genes they return 148, 490 and 300 rows, so the path works.
- The golden digest no longer sorts the characters of numeric cells, so a changed number now changes the hash. The golden file was regenerated once with the new digest on master code (Python 3.7, in the `digger-verify:py37` image). Two of the tables changed their hash. The upgraded stack (Python 3.12, pandas 2) produces the same golden twice in a row, so the numeric NEASE output is identical across the upgrade. Because the golden file now differs from the file on master, A5 compares the working tree with HEAD instead of master.
- Acceptance tests A2, A3, A8, A9 and A10 were not rerun on the last commit: the laptop ran out of memory and the run was stopped. They last passed before cdf40d5, and the changes since then are the settings test, the runbook and the scripts listed above.

## Shortcuts (follow-up)

- The A5 baseline is now HEAD, so the check proves that the run does not rewrite the golden, and the link to master rests on the one regeneration described above.

## Deployment on oscar (2026-12-22)

The branch runs in production at https://exbio.wzw.tum.de/digger. Two problems appeared only behind the real proxy, and both are fixed.

1. Every URL under `/digger` returned 404. The likely cause, inferred and not proven, is that Gunicorn 27 ignores the `SCRIPT_NAME` header from the untrusted nginx container. Commit 172969e sets `SCRIPT_NAME` in the web container, and the user confirmed that the pages load again.
2. Starting a NEASE analysis returned "403 CSRF verification failed". The site answers on both `exbio.wzw.tum.de` and `www.exbio.wzw.tum.de`, but the CSRF fix from the adversarial review trusted only the host in `BASE_URL`, which is the `www.` name. Commit 20f6761 trusts the HTTPS origin of every host in `ALLOWED_HOSTS`.

Checks for the second fix:

- `pytest domain/test_settings_guard.py` in the digger-verify image: 5 passed, including the new test `test_production_csrf_trusts_every_allowed_host`.
- Live probe: a POST to `/digger/about/` with a valid cookie and token returns 405 when the CSRF check passes and 403 when it fails. For the bare host with its own HTTPS origin, the result was 403 before the fix and 405 after it. The `www.` host returns 405 after the fix. The foreign origin `https://evil.example` still returns 403 on both hosts.
- The user submitted the analysis on the updated server and reported that it works.

The full test suite and the acceptance tests were not rerun after these two commits.

Still open for the user to decide: which of the unrelated preprocess bugs listed under "Preprocess pipeline" should be fixed.

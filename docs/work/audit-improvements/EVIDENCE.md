# EVIDENCE: DIGGER audit improvements

## Audit baseline (2026-12-22, before any change)
Measured in the `digger-verify` image with SQLite, repository mounted read-only.
- Importing `DomainExplorer.wsgi`: graphs not loaded, 65 MB. Importing `DomainExplorer.urls`: loaded, 1,656 MB, 7.7 s.
- `/ID/human/ENST00000269305`: 2.0 s, 404 queries, 2,322 KB, 140 KB after gzip.
- `/ID/exon/human/<svg onload=probe()>/`: status 200, the tag is returned unescaped.
- Network analysis of 500 random isoforms: 8.49 s with the profiler on.
- NEASE on `Standard.tsv`: 22.9 s with the profiler on; saved run 6.0 MB.

## Phase 1: security, data mixing and cleanup (2026-12-22)

### Baselines recorded with the unchanged code
| What | Where | Check |
|---|---|---|
| Content of the gene, two transcript, exon and 100-gene network pages (A11) | `container/domain/test_files/golden/pages.json.gz` | `domain/test_page_snapshots.py`; four repeated runs in separate processes agreed |
| Full enrichment table for `Standard.tsv`, 4,477 rows (A13) | `golden/standard_human_enrichment.csv.gz` | `test_full_enrichment_table_is_unchanged` |
| A NEASE run saved by the old code, 6.0 MB (2.1 MB compressed), and one pathway table from it (A15) | `container/domain/test_files/legacy_run/` | used in phase 3 |
| Memory of gunicorn (A9) | `measure_pss.py` | see below |

Memory after every worker has served the page set and one NEASE run: 1,861 MB with one worker (master 52, worker 1,809) and 3,666 MB with two (master 48, workers 1,807 and 1,811). Five workers did not fit into the free memory of the laptop. The value for five workers is therefore extrapolated: 48 + 5 x 1,809 = about 9,090 MB. The limit for A9 is half of that, about 4,550 MB. The old code can be measured again from commit c39f0d5.

Command, from the repository root (the last argument before `<` is the number of workers):
`docker run --rm -i --memory=6g --memory-swap=6g --entrypoint "" -u $(id -u):$(id -g) -e HOME=/tmp -e DJANGO_SETTINGS_MODULE=DomainExplorer.settings.development -v "$PWD:/repo" -w /repo/container digger-verify python - 2 < docs/work/audit-improvements/measure_pss.py`

### Results
| Criterion | Result |
|---|---|
| A1, A2, A3, A13, A19 | Acceptance tests pass in the disposable image (8 passed; the only failure in that selection was A10, which belongs to phase 2) |
| A4, A5, A18 | Acceptance tests pass (3 passed). An unreadable eternal folder is covered by `domain/test_auto_clean.py` |
| A6, A17 | Acceptance tests pass against a temporary Compose stack with nginx 1.30.9, PostgreSQL 16 and one web worker. UUID-named downloads return 200, numbered files 404, with and without a `/digger` prefix. `nginx -t` is successful |
| A11 | All five page snapshots match the baseline |
| A16 | `harness.sh`: 71 passed, `manage.py check` passes, no new CRAP violation |

- The list of previous NEASE analyses in the browser was checked in headless Chromium with a hostile analysis name: the old script ran the injected code, the new one shows the name as text, and both cards still open their run.
- Dry run on the local media: 157 files, of which 156 were NEASE runs in `seven_days`. The other one was `run/media/README`, which is tracked in git; the script now keeps it.
- `fast.sh` still exits with an error while these files have uncommitted changes. All its tests pass, but it has no baseline for complexity and reports long functions that existed before.

### Found and fixed beyond the plan
- `nease_analysis/extra_functions` returned the function name and error texts as unescaped HTML.
- `static/domain/loadStore.js` inserted saved analysis names into the page as HTML. A shared NEASE link could trigger this.
- The message about an invalid standard format contained HTML tags. It is now plain text, because error messages are escaped.

## Phase 2: memory and page speed (2026-12-22)

Measured on the laptop in the `digger-verify` image with SQLite, each page requested a second time.

| What | Before | After |
|---|---|---|
| Gunicorn with five workers, PSS after pages and one NEASE run per worker | about 9,090 MB (extrapolated) | 3,588 MB (measured; master 445, workers 613 to 647) |
| Gunicorn with two workers | 3,666 MB | 2,162 MB |
| TP53 transcript page | 1.97 s, 404 queries | 0.63 s, 10 queries |
| BRCA1 transcript page | 0.71 s | 0.37 s, 10 queries |
| Exon page | 1.56 s | 0.28 s, 7 queries |
| Network of 500 isoforms, without the profiler | 6.87 s | 0.05 s |
| TP53 page through nginx | 2,379 KB | 153 KB with gzip |

The network gain is larger than expected. It was checked: 6.14 of the 6.87 s were table scans for ID lookups, which are now dictionary lookups, and the resulting table of 413 interactions is identical.

### Results
| Criterion | Result |
|---|---|
| A7, A8, A10, A22 | Acceptance tests pass in the disposable image (11 passed, 13 skipped, none failed; the skipped ones need nginx, special mounts or phase 3) |
| A9 | 3,588 MB, limit about 4,550 MB. To be measured again after phase 3 with a full graph cache |
| A11 | All five page snapshots match, with SQLite and with PostgreSQL 16 |
| A12 | Acceptance test passes through nginx. Pages, CSS, JavaScript and CSV files are compressed, also for HTTP/1.0 and proxied requests; JPEG images are not |
| A13 | Golden snapshot and full enrichment table are unchanged |
| A16 | `harness.sh`: exit code 0, 80 passed, no CRAP violation |
| A22 | No Django or SQLAlchemy connection is open after importing `wsgi`. With gunicorn (three workers, production settings), PostgreSQL and nginx, 32 of 32 page requests and three simultaneous NEASE runs returned 200, and every worker served pages |

- Old and new lookups were compared on 200 to 725 IDs per function and organism, including genes with several NCBI IDs, unknown IDs and missing values. All valid results agree. All 19,654 Pfam names agree with the database.
- The filtered NEASE graph was compared with the old copy-and-delete version for both organisms and three confidence sets. Nodes, edges, attributes and order are identical.

### Found and fixed beyond the plan
- Transcript pages failed with HTTP 500 when two threads of one worker drew protein images at the same time: `plt.clf()` cleared the figure of the other thread. The old code fails in the same way (20 of 36 requests in a stress test). After the fix all 36 succeed.
- A transcript whose gene has no NCBI ID raised an error. It is now treated as having no ID, so it no longer breaks a page that only lists it.

### Known limits
- The page for several comma-separated IDs still runs its queries per transcript. It was not part of the plan.
- NEASE plots (`get_stats`, `create_plot`) also use the global state of matplotlib, so two simultaneous runs in one worker could disturb each other's images. This was not tested and belongs to A21 in phase 3.

## Phase 3: NEASE speed and storage (2026-12-22)

Measured on the laptop in the `digger-verify` image, `Standard.tsv`, human, without the profiler.

| What | Before | After |
|---|---|---|
| NEASE run, first one with these settings in a worker | 11.7 s | 3.7 s |
| NEASE run, later ones | 9.4 s | 0.8 s |
| Saved run | 6.0 MB | 0.65 MB |
| Gunicorn with five workers, full graph cache | about 9,090 MB before phase 2 (extrapolated) | 3,442 MB (master 443, workers 564 to 621) |

The gain for later runs is larger than expected. It was checked: the old code scanned the pathway table three times for each of 4,477 pathways, copied the PPI graph and rebuilt the set of structural interactions in every run. The results below are identical.

### Results
| Criterion | Result |
|---|---|
| A9 | 3,442 MB, limit about 4,550 MB. Every worker held four human graph views with their degrees and had served the page set and one NEASE run |
| A13 | Golden snapshot and full enrichment table are unchanged. In addition, 80 tables from the old and new code were compared for human (`Standard.tsv`) and mouse (`rMATS.txt`), with and without predicted interactions and with DDI-only on and off. All are identical, apart from the order of partners within a cell, which already differed between processes |
| A14 | The saved file holds no graph for all eight settings |
| A15 | The run saved by the old code opens and gives the stored pathway table |
| A16 | `harness.sh`: exit code 0, 86 passed, no CRAP violation |
| A20 | Eight saved runs give the same tables in a fresh process |
| A21 | Eight runs in two threads, and one after its graph was evicted, equal the isolated runs. The shared graph is unchanged. Plots drawn by two threads are byte-identical to plots drawn alone |

The other acceptance tests that need no nginx passed again (11 passed, plus 3 for the cleanup).

### Found and fixed beyond the plan
- The first version cached copies of the filtered graph, as planned. The measurement showed 1.8 GB per worker, so the cache now holds views of the shared graph.
- A closed plot kept its 1200 dpi canvas of more than 400 MB until the next garbage collection. The memory is now released right after saving. The images are byte-identical to those of the old code.

### Found, not changed, because it would change scientific results
- `nease/load.py` keeps only the non-coding exon list of the last organism. This has no effect today, because the human and mouse files are identical. That itself looks like a mistake in the mouse data: with "remove non-in-frame exons", mouse runs are filtered with the human list.
- 102 human pathways and 1 mouse pathway share a name with another one. The enrichment table shows the ID, source and result of the first one for all of them.
- Runs with the input type `Spycone` always fail, because `process_spycone` returns variables that it never sets.

### Final phase check, range c39f0d5..aa8fee3
Blind verifier (Haiku). It confirmed its extra comparison of old and new NEASE tables for human DDI-only and mouse rMATS input. Overall verdict: BLOCKED, because of A9 and A22; no criterion failed.

| Criterion | Verdict | Remark |
|---|---|---|
| A1 to A3, A5 to A8, A10 to A18, A20, A21 | PASS | From `harness.sh`, targeted test runs and an nginx 1.30.9 container with a stub upstream |
| A4 | PASS (gap) | No nested eternal file was tested. Fixed in 2baf6a7 |
| A9 | BLOCKED | The value before the change is extrapolated, not measured. The verifier measured 2,702 MB while the laptop was swapping; PSS leaves out swapped memory, so the 3,442 MB above is the value to use |
| A19 | PASS (partial) | The verifier did not inspect the download files; the acceptance test does, and it passes |
| A22 | BLOCKED | The verifier did not run the test with gunicorn and PostgreSQL. It was repeated afterwards and passes, see below |

Codex adversarial review (`codex-adversarial.md`):

| # | Finding | Decision | Reason |
|---|---|---|---|
| 2 | Cleanup protects nothing if the eternal folder is a symlink or a file | act on, fixed | Reproduced; it would have deleted files of eternal runs. Commit 2baf6a7 |
| 5 | The overlap test does not force an overlap | act on, fixed | A new test evicts the cache while two runs are certainly active. Commit 2baf6a7 |
| 3 | The page snapshots sort words across a whole table row, so swapped columns or a lost minus sign are not noticed | not changed | The user decided on 2026-12-22 that it is not needed |
| 1 | Downloads of an expired job stay reachable by their UUID link, up to about 63 days in total | act on, fixed | The user asked for it. Django now serves the downloads and refuses them once the job has expired |
| 6 | `find -mtime +31` deletes after 32 full days | not changed | The user wants deletion after 32 days, so that it is certainly later than a month |
| 4 | The memory baseline is extrapolated | dismiss | Five old workers do not fit on the laptop; one and two workers were measured |

A22 after phase 3: gunicorn with three workers and production settings, PostgreSQL 16 with a fresh import. 32 of 32 page requests returned 200, spread over all three workers. Two NEASE runs, with and without predicted interactions, returned 200, could be reopened and gave the pathway table. They ran one after the other: with three simultaneous runs a worker was killed at the 4 GB limit of the test container.

`harness.sh --mutation --base c39f0d5` on 2baf6a7: exit code 0, 92 passed, no CRAP violation. Mutation score 0.64 (1,133 killed, 636 survived, 70 without a covering test); the target of 0.70 is informational. The time limit of 20 minutes covered 1,839 of 5,560 mutants, and only the fast tests take part, so most of the slow NEASE tests do not count. Most survivors are in views and page functions from before this task, such as `views.exon` and `exonstodomain.input_transcript`.

After the change to the downloads: `harness.sh` exit code 0, 93 passed, no CRAP violation. Acceptance tests: 11 passed, 13 skipped as before. nginx 1.30.9 with the prefix `/digger`: the configuration is valid, `/media/jobs/` returns 404 for UUID and numbered files, and other media return 200.

Server test: the user deployed the branch and reported on 2026-12-22 that the test went well and that everything works. The first real cleanup run, at the following midnight, had not happened yet.

### Known limits
- Saving a 1200 dpi plot needs several hundred MB for a moment. Several NEASE runs at the same time therefore need clearly more memory than the 3,442 MB measured at rest. The old code had the same peak.

## Shortcuts
- Download files of a network job are rewritten each time the job is opened, and cleanup goes by file age. They can therefore remain on disk for up to 32 days after the last visit, although they can no longer be downloaded once the job has expired.
- Values that come only from our own database, such as gene names inside graph scripts, are still written without escaping.

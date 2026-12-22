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

## Shortcuts
- Download files of a network job are rewritten each time the job is opened, and cleanup goes by file age. They can therefore remain on disk for up to 31 days after the last visit, which can be later than the expiry of the job itself.
- Values that come only from our own database, such as gene names inside graph scripts, are still written without escaping.

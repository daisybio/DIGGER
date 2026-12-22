# SPEC: DIGGER audit improvements, phases 1 to 3
Tier: M · Date: 2026-12-22

## Goal
DIGGER no longer exposes or mixes user data, uses far less memory, serves its pages faster, and runs and stores NEASE analyses more cheaply, with unchanged scientific results.

## Non-goals
- Restructuring the code (phase 4). It starts only after the user has tested phases 1 to 3 on the server.
- A background job queue for NEASE, a new frontend framework, moving the graphs into a database, or rewriting `preprocess/`.

## Constraints
- Python 3.12, Django 5.2 and PostgreSQL 16 stay as they are. No new runtime dependency.
- Scientific output does not change: page content, network tables, and NEASE tables, p-values and scores.
- NEASE runs saved before this change still open.
- Python runs locally only in the `digger-verify` image. The laptop has 15 GB of RAM, so memory-heavy checks run one at a time.
- Delivery is one branch, `audit-improvements`, with one commit per phase and one pull request. The user deploys it.

## Interface / usage sketch
- URLs keep their shape. `/vis_network/job/<organism>/<job>` takes a UUID; any other or expired job shows an "expired, please run it again" page.
- `auto_clean.sh --dry-run` lists the files the cleanup would delete and deletes nothing.

- Paths inside the web container, where the project root is `/code`:
  - `run/jobs/<uuid>.json`: job inputs, not served by nginx.
  - `run/media/jobs/tables/<uuid>.csv` and `run/media/jobs/networks/<uuid>.{sif,graphml}`: job downloads, served by Django at `/vis_network/jobs/<organism>/<uuid>.<csv|sif|graphml>` until the job expires.
  - `run/media/nease_tables/<run_id>_*.csv` and `run/media/images/<run_id>*.jpg`: files of a NEASE run.
  - `nease_events/{zero_days,seven_days,thirtyone_days,onehundredeightysix_days,eternal}/<run_id>.pkl`: saved NEASE runs.
- A NEASE run is a POST to `/nease_analysis` with the file `splicing-events-file` and the fields `organism`, `inputType` (for example `Standard`) and `analysis_name`. The result page shows the analysis name and file name, and `/nease_analysis?runId=<run_id>` shows them again. Unknown exon IDs are shown on the page `/ID/exon/<organism>/<exon_id>/`. The network form does not repeat rejected input.
- SQLAlchemy queries go through `django.conf.settings.DATABASE_ENGINE`.
- nginx is built from `docker/nginx/Dockerfile`. The laptop has `docker-compose`, not the `docker compose` plugin.

## Acceptance criteria
| ID | Criterion (observable) | Check (command or script) | Expected evidence |
|---|---|---|---|
| A1 | HTML in an exon ID, NEASE analysis name, uploaded file name or error message is never returned as live markup | pytest, Django test client | The `<svg onload=...>` probe appears only in escaped form |
| A2 | Two network jobs never share an ID, and job inputs are not stored under `MEDIA_ROOT` or as pickle | pytest | Distinct UUIDs; the input file is JSON outside `MEDIA_ROOT` |
| A3 | A numeric, malformed, unknown or expired job link shows the "expired" page, not a server error. A job expires 31 days after its creation time stored in the job file, whether or not cleanup has run | pytest with a back-dated job | The page contains the message; no 500 |
| A4 | Cleanup deletes job files older than 31 days and other media older than 186 days, keeps every file of eternal NEASE runs (nested ones included), and keeps the existing 0, 7, 31 and 186 day retention of saved runs | Script test on a temporary directory with back-dated files | Exactly the expected files remain |
| A5 | `--dry-run` lists the same files that a real run deletes, and deletes nothing | Same script test | Identical lists; no file removed |
| A6 | Postgres is published on localhost only, nginx is pinned to 1.30.9 (the stable release on 2026-12-22), and its request limit is `client_max_body_size 105m` | `docker-compose config`, `nginx -t`, two uploads through nginx | `127.0.0.1:5461`; a 100,000,000-byte file is not refused by nginx; a 120,000,000-byte request gets HTTP 413 |
| A7 | Importing `DomainExplorer.wsgi` loads the graphs, so gunicorn workers share them | Python check in the image | `domain.Process.load_data` and `domain.nease.load` are in `sys.modules` |
| A8 | The human and mouse graphs are held in memory once per process | Python check in the image | The NEASE graph is the same object as `DomainG_all[organism]` |
| A9 | Total memory of the gunicorn master and five workers stays well below five separate copies, after every worker has served the page set and one NEASE run and the graph cache is full. Measured after phase 2 and again after phase 3 | PSS summed over all gunicorn processes; worker PIDs logged per request | At most 50 % of the value measured before the change |
| A10 | The TP53 transcript page (ENST00000269305) needs at most 30 SQL queries, counting Django and SQLAlchemy queries together | pytest with a counter on both connections | Count of 30 or fewer (404 before) |
| A11 | The gene page for ENSG00000141510, transcript pages for ENST00000269305 and ENST00000357654, exon page for ENSE00003518480 and a network job with a fixed list of 100 genes keep their content | Snapshots taken before the change: visible text, table rows and graph nodes and edges, each sorted; job UUIDs and CSRF tokens replaced by a placeholder | No differences except the escaping from A1 |
| A12 | nginx compresses HTML | `curl -H 'Accept-Encoding: gzip'` against the nginx container | `Content-Encoding: gzip` |
| A13 | NEASE results for `Standard.tsv` are unchanged | Golden snapshot test, plus the full enrichment table before and after, matched on (Pathway ID, Source) with duplicate rows counted | Same rows and counts; p-values and scores equal within 1e-9 relative or both zero; missing values in the same places |
| A14 | A saved NEASE run no longer contains the interaction graph, with or without predicted interactions | pytest | The saved object holds no graph; file size recorded in EVIDENCE.md |
| A15 | A NEASE run saved by the old code opens, and pathway analysis on it works | pytest with a file written by the old code | Same pathway table as before |
| A16 | Existing checks still pass | `harness.sh` | Exit code 0 |
| A17 | Job inputs and results created before this change cannot be downloaded through nginx once the new version runs | Request `/media/jobs/<number>.txt`, `/media/jobs/tables/<number>.csv` and `/media/jobs/networks/<number>.{sif,graphml}` | HTTP 404 for each |
| A18 | Cleanup stops before deleting any media, with a non-zero exit code, if the eternal folder is missing or unreadable | Script test | No media file removed |
| A19 | The organism is stored with the job. Opening the job under another organism shows the "expired" page and does not touch its downloads | pytest | Download files unchanged |
| A20 | A run saved by the new code and loaded in a fresh process gives the same pathway table as before saving | pytest for human and mouse, with and without predicted interactions, and with DDI-only on and off | Equal tables |
| A21 | Overlapping NEASE runs with different settings give the same results as isolated runs, also after a cache eviction, and leave the shared graph unchanged | pytest with two threads | Equal tables; node and edge counts and confidences unchanged |
| A22 | Loading the application opens no database connection before the workers fork, and database pages work in every worker | Connection check after importing `wsgi`; smoke test with gunicorn and PostgreSQL | No open connection; status 200 from every worker |

## Expected results
Baselines were measured on 2026-12-22 in the `digger-verify` image on the laptop with SQLite.
- One process: 1,656 MB. Loading the graph once should save a few hundred MB.
- TP53 transcript page: 2.0 s, 404 queries, 2,322 KB (140 KB with gzip). Expected: below 1 s.
- Network analysis of 500 isoforms: 8.5 s with the profiler on. Expected: below 3 s on the same measurement.
- NEASE on `Standard.tsv`: 23 s with the profiler on. Expected: below 10 s once the caches are warm.
- Saved NEASE run: 6 MB without predicted interactions, up to 28 MB seen locally. Expected: about 3 MB or less.
Times are targets, not pass criteria, because they depend on the machine. A much larger gain than expected is treated as a possible bug.

## Open questions
- Whether the reverse proxy in front of nginx already compresses responses. The user can see this on the server; compressing in our nginx is harmless either way.

## Decisions
- [0005: Unguessable network jobs that expire](../../decisions/0005-network-job-ids-and-expiry.md)
- [0006: Media cleanup keeps eternal NEASE runs](../../decisions/0006-media-cleanup.md)
- [0007: Postgres is reachable from localhost only](../../decisions/0007-postgres-localhost-only.md)
- [0008: No NEASE job queue, and code structure comes later](../../decisions/0008-audit-scope.md)
- [0009: Load the data once and share it between workers](../../decisions/0009-share-data-between-workers.md)

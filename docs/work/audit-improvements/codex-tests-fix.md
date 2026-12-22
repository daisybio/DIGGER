Updated only `tests/acceptance/test_audit_improvements.py`. All other tests remain unchanged. `git diff --check` passed.

| Test | What changed | Result against current code |
|---|---|---|
| A1 | Exon, NEASE analysis name and filename, including reopening by `runId` | **Failed** — live markup on all three pages |
| A4 | Real paths, retention periods, eternal tables and images | **Failed** — invalid `find` argument `+FOUR_DELETE_AFTER` |
| A5 | Corrected cleanup fixtures and paths | **Failed** — same cleanup error |
| A18 | Added positive control to prevent false passes | **Failed** — control caught the unrelated cleanup error |
| A6 | `docker-compose`, Dockerfile version, 120 MB threshold | **Failed** — nginx is 1.17.5 instead of 1.30.9 |
| A10 | Combined Django and SQLAlchemy counters | **Failed** — 404 queries (294 + 110), limit 30 |
| A17 | Corrected all four legacy download paths | **Skipped** — no configured nginx stack |

The live nginx upload and download checks remain unverified. No implementation code was read or modified.
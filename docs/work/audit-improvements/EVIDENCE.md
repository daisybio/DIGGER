# EVIDENCE: DIGGER audit improvements

## Audit baseline (2026-12-22, before any change)
Measured in the `digger-verify` image with SQLite, repository mounted read-only.
- Importing `DomainExplorer.wsgi`: graphs not loaded, 65 MB. Importing `DomainExplorer.urls`: loaded, 1,656 MB, 7.7 s.
- `/ID/human/ENST00000269305`: 2.0 s, 404 queries, 2,322 KB, 140 KB after gzip.
- `/ID/exon/human/<svg onload=probe()>/`: status 200, the tag is returned unescaped.
- Network analysis of 500 random isoforms: 8.49 s with the profiler on.
- NEASE on `Standard.tsv`: 22.9 s with the profiler on; saved run 6.0 MB.

## Shortcuts
- None yet.

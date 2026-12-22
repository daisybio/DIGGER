Created [tests/acceptance/test_audit_improvements.py](tests/acceptance/test_audit_improvements.py). No other repository files were modified.

Pytest collected **22 criterion IDs**, including six explicit skips where the permitted references were insufficient. No application behavior was mocked.

Verification in `digger-verify` confirmed several current failures, including **294 SQL queries** against A10’s limit of 30 and the cleanup script’s invalid `+FOUR_DELETE_AFTER` argument.

**Specification conflict:** A6 requires `105m`, which equals 110,100,480 bytes. Its specified 110,000,000-byte rejection threshold falls below that limit. The test preserves both requirements.

The full suite has not been verified against a running deployment. Coverage limitations are listed below.

| Criterion | Test | Coverage and verification |
|---|---|---|
| A1 | `test_A1` | Partial. Error probe failed. Other input surfaces lack documented submission interfaces. |
| A2 | `test_A2` | Failed. Current job IDs are numeric. |
| A3 | `test_A3` | Failed on invalid job handling. Expiry assumes a JSON creation timestamp. |
| A4 | `test_A4` | Failed. Cleanup reports invalid `-mtime` argument. |
| A5 | `test_A5` | Failed. Dry run reports the same error. |
| A6 | `test_A6` | Written. Requires Compose stack. Specification conflict noted above. |
| A7 | `test_A7` | Failed WSGI preload check. |
| A8 | `test_A8` | Failed human graph identity check. |
| A9 | `test_A9` | Skipped. Missing pre-change PSS and worker warmup measurements. |
| A10 | `test_A10` | Failed. 294 queries versus maximum 30. |
| A11 | `test_A11` | Skipped. Missing original snapshots and fixed 100-gene input. |
| A12 | `test_A12` | Written. Requires running nginx. |
| A13 | `test_A13` | Golden snapshot passed. Full enrichment baseline unavailable. |
| A14 | `test_A14` | Skipped. Saved-object interface and prediction settings undocumented. |
| A15 | `test_A15` | Skipped. Missing legacy saved run and expected pathway table. |
| A16 | `test_A16` | Written. Full harness not executed. |
| A17 | `test_A17` | Written. Requires nginx and seeded legacy files. |
| A18 | `test_A18` | Missing-directory case passed. Unreadable-directory case unverified. |
| A19 | `test_A19` | Blocked by current numeric job IDs. |
| A20 | `test_A20` | Skipped. Save, reload and pathway interfaces undocumented. |
| A21 | `test_A21` | Skipped. Cache eviction trigger and overlapping-run settings undocumented. |
| A22 | `test_A22` | Pre-fork connection check passed. Five-worker PostgreSQL smoke test unverified. |
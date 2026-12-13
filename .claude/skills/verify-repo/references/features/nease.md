# NEASE enrichment (domain/Process/nease_output.py, domain/nease/)

What it does: takes a splicing-event table (Standard, MAJIQ, Whippet, rMATS) and an organism, maps events to exons, domains and interacting residues, and returns `info_tables` (`domains`, `edges`, `elm`, `pdb`) plus an enrichment object.

How to drive it: call `no.run_nease(table, organism, params, filename, name)`; see `container/domain/test_nease.py` for the helper `info_tables(...)`. Fixtures are in `container/domain/test_files/` (Standard.tsv is 2 KB, Whippet and MAJIQ are 12 to 19 MB).

Checks:
- Fast: `test_standard_human_matches_golden_snapshot` compares row counts and an order-free hash of every table against `test_files/golden/standard_human.json`. After a deliberate scientific change, regenerate with `UPDATE_GOLDEN=1` and review the diff.
- Slow (in harness.sh): `test_rmats_mouse_tighter_p_value_never_adds_results` (p 0.05 vs 0.001, about 35 s).
- Hours, on request only: `bash .claude/skills/verify-repo/scripts/dpython.sh -m pytest -q domain/tests.py` (6912 parameter combinations, 5 to 40 s each). It only proves nothing crashes; it asserts no values.

Gotchas:
- The golden snapshot is the current output, not a scientifically validated result. The golden file was generated from the code as of the discover-checks session.
- Cells such as "Affected binding" list partners in set order, which changes between processes. Compare them order-free.
- With rMATS, p=1 takes about 160 s; use p=0.05 and below in tests.
- Whippet gave identical tables for p_value 1, 0.05 and 0.0 in one probe. That may mean Whippet ignores `p_value`; nobody has confirmed it.
- NEASE tests need `@pytest.mark.django_db` and the imported `run/dev.sqlite3`.

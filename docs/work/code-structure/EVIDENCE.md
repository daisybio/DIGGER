# EVIDENCE: DIGGER code structure

## Alignment (2026-12-22)
- Local data compared with Zenodo record 14770005 by size and CRC-32. Human: identical. Mouse: `DomainG.pkl`, `graph.pkl` and both `pathway_hierarchy` files differed, and `DDI.pkl` was missing. They were replaced; afterwards 27 of 27 and 20 of 20 files are identical. The CSV files were identical before, so `run/dev.sqlite3` was not rebuilt.
- Baseline with the new mouse data and the unchanged code of 941c095: `harness.sh` → exit code 0, 93 passed in 595.62 s, `manage.py check` passes, 266 functions checked without a CRAP violation. Other containers were running on the laptop, so the time is not a reference value.
- The 23 acceptance tests in `tests/acceptance/test_code_structure.py` were read but not run as a whole.

## Shortcuts

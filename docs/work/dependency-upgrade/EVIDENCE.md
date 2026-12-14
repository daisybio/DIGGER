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

### Shortcuts
- A3 as written cannot pass: CPython resolves `-W` categories before site-packages are importable, so `-W error::django.utils.deprecation.RemovedInDjango60Warning` always prints "Invalid -W option ignored", which the test rejects. The test was not edited. The equivalent check (warnings.simplefilter inside Python, then `manage.py check`) is clean. The user must decide how to change A3.
- `biopython` 1.88 is installed as a dependency of `dna_features_viewer` (used in `Process/proteininfo.py`). A2 requires biopython to be absent, so this needs a decision in Phase 3.
- `preprocess/create_db_mapping.py` still imports `pickle5`; it belongs to the offline pipeline and is outside this task.
- The verify image still installs pytest-cov 4.1.0, coverage 7.2.7 and radon 6.0.1; they work on 3.12.

### Verification phase 1

## Phase 2
Start commit: 

## Phase 3
Start commit: 

## Shortcuts

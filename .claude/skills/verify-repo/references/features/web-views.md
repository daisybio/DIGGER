# Views, templates and the HIPPIE handoff (domain/views.py, templates/)

What it does: organism-scoped gene, transcript, exon and network pages, plus `receive-token/`, which accepts a signed token from HIPPIE (salt `hippie-handoff`, max age 300 s, secret `HIPPIE_HANDOFF_SECRET`) and redirects to the network result page.

How to drive it: Django test client, see `container/domain/test_pages.py` (TP53 = ENSG00000141510, canonical transcript ENST00000269305) and `container/domain/test_handoff.py`.

Checks: all fast. `test_settings_guard.py` pins production defaults (DEBUG off, ALLOWED_HOSTS not `*`).

Gotchas:
- Pages run raw SQL on tables created by `manage.py import_datasets`. `container/conftest.py` makes `django_db` tests use `container/run/dev.sqlite3` (each test in a rolled-back transaction) and aborts the run with a hint if that file is missing. Build it once with `manage.py migrate && manage.py import_datasets` (85 s, 590 MB, gitignored).
- The app opens `domain/data/...` relative to `container/`, so pytest and `manage.py` must run with `container/` as the working directory. `dpython.sh` does this.
- Invariant: `_redirect_to_id_job` requires every submitted ID to match the Ensembl pattern, for both `receive_token` and the `network` form. Mixed valid and invalid IDs are rejected; `test_handoff.py` covers this with a parametrized test, of which two cases per view are marked fast.
- The symbol search uses `ILIKE`, which SQLite does not know. `container/conftest.py` translates it to `LIKE` in tests. With `runserver` on SQLite, `/isoform_level` still fails for every single search term.
- The mouse table `ppi_data_mouse` holds six rows with human IDs, so mouse pages never show residue evidence.
- In the mouse `DDI.pkl`, 13,026 of 30,400 edges have no `confidence`. The network page returns HTTP 500 when two submitted proteins interact through such an edge. See issue #78. `network_92_mouse_genes.txt` avoids them.
- The partner that an exon page preselects depends on set order when several partners have the same percentage.

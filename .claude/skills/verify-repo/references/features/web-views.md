# Views, templates and the HIPPIE handoff (domain/views.py, templates/)

What it does: organism-scoped gene, transcript, exon and network pages, plus `receive-token/`, which accepts a signed token from HIPPIE (salt `hippie-handoff`, max age 300 s, secret `HIPPIE_HANDOFF_SECRET`) and redirects to the network result page.

How to drive it: Django test client, see `container/domain/test_pages.py` (TP53 = ENSG00000141510, canonical transcript ENST00000269305) and `container/domain/test_handoff.py`.

Checks: all fast. `test_settings_guard.py` pins production defaults (DEBUG off, ALLOWED_HOSTS not `*`).

Gotchas:
- Pages run raw SQL on tables created by `manage.py import_datasets`. `container/conftest.py` makes `django_db` tests use `container/run/dev.sqlite3` (each test in a rolled-back transaction) and aborts the run with a hint if that file is missing. Build it once with `manage.py migrate && manage.py import_datasets` (85 s, 590 MB, gitignored).
- The app opens `domain/data/...` relative to `container/`, so pytest and `manage.py` must run with `container/` as the working directory. `dpython.sh` does this.
- Known gap: `receive_token` checks only `input_query[0]` against the Ensembl pattern, and that element comes from a set, so a token that mixes valid and invalid IDs passes or fails at random. There is no test for it yet.

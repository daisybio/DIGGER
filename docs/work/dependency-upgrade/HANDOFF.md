# HANDOFF: dependency-upgrade
Tier: M · Phase: none started (align and plan done) · Branch: dependency-upgrade · Last commit: 137e215

## Done so far
- SPEC.md with acceptance criteria A1 to A10 (EVIDENCE.md has empty sections for each phase).
- ADRs 0002 (Python 3.12, Django 5.2 LTS), 0003 (PostgreSQL 16), 0004 (pickles load unchanged, drop kaleido, pickle5, biopython, chardet).
- PLAN.md with three phases and the sorted Codex critique (9 act on, 1 dismissed).
- Codex acceptance tests in tests/acceptance/test_dependency_upgrade.py, committed unedited and never run.

## Decisions
- Target pins are in the chat history only; ADR 0002 names Python 3.12, Django 5.2.x latest (5.2.20), pandas 2.3.x, SQLAlchemy 2.0.x. Other targets: Pillow 13.0.0 or newer 13.x, urllib3 2.8.0, requests 2.34.2, certifi 2026.11.20, idna 3.22, sqlparse 0.6.1, gunicorn 23.0.0 or newer, numpy 2.x, scipy 1.18.1, statsmodels 0.15.0, networkx 3.7, matplotlib 3.11.2, plotly 7.2.0, gseapy 1.3.2, mygene 3.2.2, biothings-client 0.5.1, django-pandas 0.6.7, psycopg2-binary 2.9.13, pytest-django 4.14.0, pytest-xdist 3.9.0. Let pip resolve the rest and write the final set into requirements.txt.

## Open questions
- Does networkx 3.7 load the networkx 2.4 pickles? Settle with A7; lower the pin if not and log it in EVIDENCE.md.
- Does gseapy 1.3.2 accept KEGG_2019_Human, Reactome_2016 and WikiPathways_2019_Human? Settle in Phase 2.
- Codex's A7 test cannot check per-pickle coverage; list the loader assets and organism keys in Phase 1 and tighten nothing without asking.

## Notes
- Codex CLI can hang with no output; wrap calls in `timeout 540`.
- Earlier cleanup memo: memory file digger-change-constraints says "stay on Python 3.7"; the user explicitly overrode this for this task.

## Next step
Phase 1 (laptop): record the CRAP baseline on master, then edit docker/web/Dockerfile and requirements.txt, port the Django code (gettext_lazy, USE_L10N, pickle5 imports, text() in exon.py:247), build fresh web and verify images, and run the Phase 1 checks in PLAN.md.

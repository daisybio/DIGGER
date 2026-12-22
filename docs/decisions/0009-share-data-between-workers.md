# 0009: Load the data once and share it between workers
Date: 2026-12-22 · Status: accepted · Task: docs/work/audit-improvements

## Context
Gunicorn ran with `--preload`, but `wsgi.py` never imported the modules that load the graphs. Every worker therefore loaded its own copy, about 1.8 GB each. NEASE also loaded a second copy of the interaction graph, although the files are identical.

## Decision
`wsgi.py` imports the URL configuration, so the graphs are loaded before the workers fork, and then freezes the garbage collector. NEASE uses `DomainG_all` from `load_data` and copies only the edges it needs. ID lookups are dictionaries built at start-up. Pfam names come from `Pfam-A.clans.tsv` instead of the database, because no database connection may be opened before the fork.

## Alternatives considered
- Read the Pfam names from the database on first use – every worker would hold its own copy.
- Keep a separate `graph.pkl` for NEASE – it doubles the largest object in memory.

## Consequences
Shared objects must never be modified. The web app no longer reads `nease/data/*/graph.pkl`; `DomainG.pkl` decides the NEASE results. `Pfam-A.clans.tsv` must stay in the human data folder, or the app does not start. New data files need a restart, as before.

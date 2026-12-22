# 0013: SQL in one module, two loaders with one organism list
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
SQL statements are spread over four modules in `domain/Process/`, and three of them define their own `engine`. `nease/load.py` has a fixed list of species, while `load_data.py` scans `domain/data/`.

## Decision
`domain/Process/queries.py` holds all SQL statements and the only `engine`. `load_data.py` keeps the page data in memory. `nease/load.py` stays the loader of the NEASE tables, but takes its organisms from `load_data` and loads those that have a NEASE folder.

## Alternatives considered
- One module for everything – mixes NEASE tables with page data for little gain.

## Consequences
Adding NEASE data for an organism no longer needs a change in the loader. The NEASE class itself still accepts only human and mouse.

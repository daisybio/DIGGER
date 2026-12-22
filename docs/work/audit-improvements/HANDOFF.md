# HANDOFF: DIGGER audit improvements
Tier: M · Branch: `audit-improvements` · Current phase: 3 (not started) · Last commit before this file: 8e9719e (phase 2)

## Done so far
- Phases 1 and 2 are finished and committed. Results: EVIDENCE.md, "Phase 1" and "Phase 2".
- Acceptance tests A1 to A8, A10, A12, A13, A16 to A19 and A22 pass. A9 is 3,588 MB (limit 4,550). A11 is covered by `container/domain/test_page_snapshots.py`.
- `tests/acceptance/test_audit_improvements.py` was written by Codex. Do not edit it; propose changes to the user.

## Decisions
- ADRs 0005 to 0009. ADR 0009: graphs are shared between workers and must never be modified in place.
- Phase 4 starts only after the user has tested phases 1 to 3 on the server.

## Open questions
- Whether the reverse proxy in front of nginx already compresses responses. This does not block any phase.
- Whether `graph.pkl` and `DomainG.pkl` are equal on the server, as they are locally (md5 check in PLAN.md, "Server test").

## Things to know
- `join_graph(organism, confidences)` in `nease/nease.py` is the function to cache. `load()` already rebuilds the graph if `Join` is None, so `save()` only has to set it to None.
- `run_nease` passes one list as `confidences`; the constructor appends "original" to it and `run_nease` removes it again after saving. Do not use that list itself as a cache key.
- NEASE plots use the global state of matplotlib (`get_stats`, `create_plot`). Check this together with A21; the same problem caused HTTP 500 on transcript pages.
- A9 must be measured again with a full cache: `measure_pss.py` with 5 workers fits into 5 GB. Command in EVIDENCE.md.
- A14, A15, A20 and A21 need their own tests. For A15, use `container/domain/test_files/legacy_run/` (saved with `min_delta` 0.05 and `p_value` 0.05; `pathway.csv` is the table for `path:hsa04721`).
- Codex waits forever unless stdin is closed: call `codex.sh` with `</dev/null`. Docker cannot see the scratchpad under `/tmp`; pass scripts over stdin.
- The board row is `tasks/digger-audit-phases-1-3`. The board is shared, so keep details of open security holes out of it.

## Next step (laptop)
Start phase 3 in PLAN.md: cache the filtered graphs (at most four per worker), save runs without the graph, then run `/verify-phase` with the Haiku verifier, Codex adversarial review and mutation testing.

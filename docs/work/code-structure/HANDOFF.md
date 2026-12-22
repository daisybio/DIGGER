# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, draft pull request #77 · phases 1 to 3 finished, phase 4 not started · last code commit 8ad52c5 · the commits of phases 2 and 3 are not pushed yet

## Done
- Phase 1: snapshots, recordings of the old code, browser check, GitHub workflow (EVIDENCE.md, "Phase 1").
- Phase 2: dead code, logging, `Process/queries.py`, NEASE loader (EVIDENCE.md, "Phase 2").
- Phase 3: named results, one NEASE result context, one domain view, shared search helpers (EVIDENCE.md, "Phase 3"). A7, A9, A11, A13, A22 and A23 pass; 878 requests give the same HTML as the old code.

## Decisions
- ADRs 0010 to 0015 in `docs/decisions/`.
- All eight items, human and mouse covered equally, several small commits per large item.
- The pull request stays a draft until the server test. GitHub Actions run on pull requests only.
- Any change of an acceptance test needs the user's answer.
- The crash of the mouse network analysis is not fixed here; it is issue #78.

## Open questions
- Should the HTTP 500 of exon pages for genes without an NCBI gene ID become an issue (EVIDENCE.md, "Phase 3", findings)?
- `test_A14` may not fit graph data grouped by confidence; see PLAN.md, phase 4.

## Next step (laptop)
Phase 4 in PLAN.md: first the commit that changes only the snapshot reader (A15), then graph data as JSON with one commit per graph type (A14, A16), then shared templates (A17).
Start with `test_A14` and `test_A15`, and settle the question about `test_A14` with the user before changing the graph functions. `exd.domain_view` also builds HTML options and JavaScript cases that the templates should take over.
After each commit run the snapshot tests; use the browser check for graphs. `compare_pages.py` only suits commits that leave the HTML unchanged.
To save time, run `test_nease_runs.py` split with `-k "overlapping or contains_no_graph"` and its opposite next to the other tests. Three containers are the limit for the memory.
Never regenerate a golden file. The old code and its recorded runs are in `.claude/.cache/baseline-941c095`; do not delete them.

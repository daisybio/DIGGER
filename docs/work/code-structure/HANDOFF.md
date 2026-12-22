# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, pushed, draft pull request #77 · phase 1 finished, phase 2 not started · last commit before this handoff: db5da41

## Done
- Phase 1, no application code changed: snapshots for human and mouse, recordings of the old code, browser check, GitHub workflow (EVIDENCE.md, "Phase 1").
- SPEC.md, PLAN.md, blind acceptance tests, ADRs 0010 to 0015.

## Decisions of the user
- All eight items, human and mouse covered equally, several small commits per large item.
- GitHub Actions run on pull requests only, without mutation testing and without the NEASE sweep.
- The pull request stays a draft until the server test.

## Open questions
- Q15: may `test_A18` also request `/nease_analysis`? It cannot pass without this. Needed in phase 5.
- Q16: may `test_A16` be corrected? It cannot pass for three reasons (PLAN.md, "Blind acceptance tests"). Needed in phase 4.
- Q17: mouse network analysis returns HTTP 500 for some inputs, because the mouse `DDI.pkl` has edges without a confidence. Fix it, and in this pull request or in its own? A fix needs to know what a missing confidence means.
- Q18: `test_A2` fails, because it takes the test helper `snapshot_reader.py` for application code recorded together with the golden files. Rename it to `test_snapshot_reader.py` and rewrite the pushed commit 264c927 (force push), or let the test ignore the helper?
- `test_A14` may not fit graph data grouped by confidence; see PLAN.md, phase 4.
- Do not edit an acceptance test without the user's answer.

## Next step (laptop)
Phase 2 in PLAN.md: item 6 (dead code), then item 5 (logging), then item 1 (`queries.py`), one commit each. Start by searching for callers of every name in ADR 0010.
After each commit run the snapshot tests; run pages and NEASE of `test_structure_snapshots.py` in two parallel containers (`-k "page or network or notices"` and `-k nease`).
Never regenerate a golden file. The old code and its recorded runs are in `.claude/.cache/baseline-941c095`; do not delete them.

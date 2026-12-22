# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, pushed, draft pull request #77 · phase 1 finished, phase 2 not started · last commit before this handoff: 3170ff5

## Done
- Phase 1, no application code changed: snapshots for human and mouse, recordings of the old code, browser check, GitHub workflow (EVIDENCE.md, "Phase 1").
- SPEC.md, PLAN.md, blind acceptance tests, ADRs 0010 to 0015.

## Decisions of the user
- All eight items, human and mouse covered equally, several small commits per large item.
- GitHub Actions run on pull requests only, without mutation testing and without the NEASE sweep.
- The pull request stays a draft until the server test.
- `test_A16` and `test_A18` were corrected with the user's consent. Any other change of an acceptance test needs the user's answer.
- The crash of the mouse network analysis is not fixed here; it is issue #78.

## Open questions
- `test_A14` may not fit graph data grouped by confidence; see PLAN.md, phase 4.

## Next step (laptop)
Phase 2 in PLAN.md: item 6 (dead code), then item 5 (logging), then item 1 (`queries.py`), one commit each. Start by searching for callers of every name in ADR 0010.
After each commit run the snapshot tests; run pages and NEASE of `test_structure_snapshots.py` in two parallel containers (`-k "page or network or notices"` and `-k nease`).
Never regenerate a golden file. The old code and its recorded runs are in `.claude/.cache/baseline-941c095`; do not delete them.

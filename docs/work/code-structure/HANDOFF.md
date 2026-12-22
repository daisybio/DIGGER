# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, draft pull request #77 · phases 1 and 2 finished, phase 3 not started · last code commit: 40d4a75 · the commits of phase 2 are not pushed yet

## Done
- Phase 1: snapshots, recordings of the old code, browser check, GitHub workflow (EVIDENCE.md, "Phase 1").
- Phase 2: dead code removed, `print` replaced by logging, all SQL in `Process/queries.py`, NEASE loader without a fixed organism list (EVIDENCE.md, "Phase 2"). A6 to A11, A19, A22 and A23 pass.

## Decisions
- ADRs 0010 to 0015 in `docs/decisions/`.
- All eight items, human and mouse covered equally, several small commits per large item.
- The pull request stays a draft until the server test. GitHub Actions run on pull requests only.
- Any change of an acceptance test needs the user's answer. `test_A16` and `test_A18` were corrected with the user's consent.
- The crash of the mouse network analysis is not fixed here; it is issue #78.

## Open questions
- May `nease/file_equality_check.py` be deleted? Nothing imports it and its path points to another user's home folder.
- Should tracebacks of unhandled page errors reach the container log? Today they do not (EVIDENCE.md, "Phase 2", Findings).
- `test_A14` may not fit graph data grouped by confidence; see PLAN.md, phase 4.

## Next step (laptop)
Phase 3 in PLAN.md, one commit each: named results in `Process/`, merged NEASE result context, merged domain view, ID clean-up of the two search forms. The shared symbol lookup already exists as `queries.gene_id_of_symbol`.
Start by listing the functions that return more than three values (`test_A13`) and the differences between the copies in `views.py`.
After each commit run the snapshot tests. To save time, run `test_nease_runs.py` split with `-k "overlapping or contains_no_graph"` and its opposite next to the other tests; about 4 GB of memory stay free. Run `harness.sh` at the end of each item.
Never regenerate a golden file. The old code and its recorded runs are in `.claude/.cache/baseline-941c095`; do not delete them.

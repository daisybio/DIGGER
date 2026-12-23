# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, draft pull request #77 · phases 1 to 5 finished · fbdd423 and later commits are not pushed

## Done
- Phase 1: snapshots, recordings of the old code, browser check, GitHub workflow (EVIDENCE.md, "Phase 1").
- Phase 2: dead code, logging, `Process/queries.py`, NEASE loader (EVIDENCE.md, "Phase 2").
- Phase 3: named results, one NEASE result context, one domain view, shared search helpers (EVIDENCE.md, "Phase 3").
- Phase 4: graph data as JSON, shared view templates, one NEASE base template (EVIDENCE.md, "Phase 4"). A14 to A17 are shown; 878 requests give the same content as the old code.

## Decisions
- ADRs 0010 to 0016 in `docs/decisions/`.
- The pull request stays a draft until the server test. GitHub Actions run on pull requests only.
- Any change of an acceptance test needs the user's answer.
- Not fixed here: issue #78 (mouse network analysis), issue #79 (exon pages without an NCBI gene ID), issue #80 (domain list of the exon page) and issue #81 (legend image of the exon page).

## Open questions
- Does the user accept the two behaviour changes (EVIDENCE.md, "Phase 4", "Differences")?
- May the branch be pushed? A4 needs a green run on the head.

## Next step (laptop, then server)
Push, watch the pull request run, then the user tests on the server and clicks a NEASE pathway visualisation. Delete this file when the task is finished.
The old code and its recorded runs are in `.claude/.cache/baseline-941c095`.

# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, draft pull request #77 · phases 1 to 4 finished, phase 5 not started · phase 4 is pushed (03034f3), GitHub run 51300008838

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
- None.

## Next step (laptop)
Phase 5 in PLAN.md: pin the browser libraries (A18), then the final check: `/verify-phase` with the Haiku verifier, Codex adversarial review, `harness.sh --mutation --base 941c095`, and gunicorn with PostgreSQL 16 (A21).
`feather-icons` is now loaded in `nease_result_base.html` and `nease_setup.html`, `vis-network` in `templates/base.html`.
Three containers are the limit for the memory, and only one `baseline.sh new` may run at a time, because it replaces its copy of the code.
Never regenerate a golden file. The old code and its recorded runs are in `.claude/.cache/baseline-941c095`; do not delete them.

# HANDOFF: DIGGER audit improvements
Tier: M · Branch: `audit-improvements` · Phases 1 to 3 finished · Last code change: downloads of expired jobs are refused

## Done so far
- All three phases are implemented, checked and committed. Results: EVIDENCE.md.
- The final phase check ran: no criterion failed. A9 compares with an extrapolated value, because five old workers do not fit on the laptop.

## Decisions
- ADRs 0005 to 0009. Phase 3 caches filtered views of the shared graph, not copies (ADR 0009).
- The page snapshot test stays as it is (user, 2026-12-22). Cleanup deletes job files after 32 days.
- Phase 4 starts only after the user has tested phases 1 to 3 on the server. Its input is `docs/work/code-structure/NOTES.md`.

## Open questions for the user
- NEASE data: the mouse list of non-coding exons is identical to the human one, and pathways that share a name all show the result of the first one. Fixing either changes scientific results.
- Does the reverse proxy in front of nginx already compress responses?

## Next step (server, user)
Follow "Server test by the user" in PLAN.md, including the md5 check of `DomainG.pkl` and `graph.pkl`. Then open the pull request.

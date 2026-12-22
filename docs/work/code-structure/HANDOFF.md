# HANDOFF: DIGGER code structure
Tier M · branch `code-structure`, not pushed · alignment and planning finished, phase 1 not started · last commit before this handoff: d46b0a0

## Done
- Pull request #76 is merged; the branch starts from master 941c095.
- SPEC.md, PLAN.md with the sorted Codex critique, and ADRs 0010 to 0015.
- Local mouse data replaced with the Zenodo version, and a green baseline harness with 93 tests (EVIDENCE.md, "Alignment"). The old files are in `.claude/.cache/mouse-data-before-zenodo/`.
- Blind acceptance tests by Codex, committed unchanged (PLAN.md, "Blind acceptance tests").

## Decisions of the user
- All eight items, human and mouse covered equally, several small commits per large item.
- GitHub Actions run on pull requests only, without mutation testing and without the NEASE sweep.
- At the end of phase 1, push `code-structure` and open a draft pull request against master. It stays a draft until the server test.

## Open questions
- Q15: may `test_A18` also request `/nease_analysis`? It cannot pass without this, because only the NEASE pages load `feather-icons`. Needed in phase 5. Do not edit the test without the user's answer.
- `test_A14` may not fit graph data grouped by confidence; see PLAN.md, phase 4.

## Next step (laptop)
Phase 1 in PLAN.md: record the additional snapshots and baselines for human and mouse with the unchanged code, then the browser check, then the workflow. Start by choosing the mouse gene, transcripts and exon. No application code changes in this phase. Never regenerate the existing golden files, and run heavy checks one at a time.

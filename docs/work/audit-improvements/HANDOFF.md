# HANDOFF: DIGGER audit improvements
Tier: M · Branch: `audit-improvements` · Current phase: 2 (not started) · Last commit before this file: 18b05a1 (phase 1)

## Done so far
- Phase 1 is finished and committed. Results and baselines: EVIDENCE.md, "Phase 1".
- Acceptance tests A1 to A6, A13, A16 to A19 pass. A11 is covered by `container/domain/test_page_snapshots.py`.
- `tests/acceptance/test_audit_improvements.py` was written by Codex. Do not edit it; propose changes to the user.

## Decisions
- ADRs 0005 (network jobs), 0006 (media cleanup), 0007 (Postgres on localhost) and 0008 (scope).
- Phase 4 starts only after the user has tested phases 1 to 3 on the server.

## Open questions
- Whether the reverse proxy in front of nginx already compresses responses. This does not block any phase.

## Things to know
- A9 limit: about 4,550 MB for five workers, extrapolated from one and two workers. Run `measure_pss.py` with the command in EVIDENCE.md.
- A14, A15, A20 and A21 still need their own tests in phase 3. For A15, use `container/domain/test_files/legacy_run/` (saved with `min_delta` 0.05 and `p_value` 0.05; `pathway.csv` is the table for `path:hsa04721`).
- The A22 test covers only Django's own connection. In phase 2, also check the SQLAlchemy engine and run a smoke test with gunicorn and PostgreSQL.
- For checks with nginx, copy `docker/` and `docker-compose.yml` to an ignored `tmp-stack/` folder with a dummy `.env` that also sets `COMPOSE_PROJECT_NAME`, and override the web service to one worker. Remove the stack, its volumes and the folder afterwards.
- `fast.sh` (the Stop hook) reports old long functions while touched files are uncommitted. `harness.sh` compares with the baseline and is the check that counts.
- Codex waits forever unless stdin is closed: call `codex.sh` with `</dev/null`. Docker cannot see the scratchpad under `/tmp`; pass scripts over stdin.
- The board row is `tasks/digger-audit-phases-1-3`. The board is shared, so keep details of open security holes out of it.

## Next step (laptop)
Start phase 2 in PLAN.md: load the graphs before the fork, share one NEASE graph, reduce the queries of the TP53 page from 404 to at most 30, and enable gzip in nginx.

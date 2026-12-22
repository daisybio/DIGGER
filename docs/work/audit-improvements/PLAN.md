# PLAN: DIGGER audit improvements, phases 1 to 3
Spec: SPEC.md · Tier: M

Each phase is one commit on `audit-improvements` and can be reverted on its own. All checks run on the laptop, one container at a time.

## Phase 1: Security, data mixing and cleanup
- Goal: user data is neither exposed nor mixed, and old media is cleaned up safely.
- First step, before any behaviour changes: record the baselines that later phases compare against. These are order-free snapshots of the gene, transcript, exon and network pages, the full NEASE enrichment table for `Standard.tsv`, one small NEASE run saved by the old code, and the summed PSS of the gunicorn master and five workers. SPEC.md A9, A11 and A13 define how each one is compared.
- Interfaces: job files live in `run/jobs/<uuid>.json` and hold the organism, the creation time and the input; downloads stay in `media/jobs/`. nginx serves only UUID-named files from `media/jobs/`, so files from old jobs become unreachable at once. The network view renders the "expired" page for any missing or non-UUID job. `auto_clean.sh [--dry-run]` takes its root folder from an environment variable so that it can be tested, and stops before deleting media if it cannot read the eternal folder.
- Escaping: remove `|safe` from everything a user can influence. Tables that contain links keep their markup, but the values inside them are escaped where the links are built. Graph data that is written into scripts gets the same check.
- Touches: `domain/views.py`, `Process/network_analysis.py`, `Process/nease_output.py`, `nease/process.py` (`webify_table`), the setup and visualization templates, `docker/web/auto_clean.sh`, `docker/nginx/`, `docker-compose.yml`.
- Checks: `dpython.sh -m pytest -q domain/test_pages.py domain/test_handoff.py` and the new tests pass; `bash -n` and the temporary-directory test for the cleanup script; `nginx -t` in the built image; `docker-compose config`; `harness.sh`. Acceptance tests: A1 to A6, A16 to A19.
- Evidence: baselines, test output, dry-run output on local media.
- Rollback: revert the commit. Files deleted by a real cleanup run cannot be restored.
- Runs on: laptop

## Phase 2: Memory and page speed
- Goal: workers share one copy of the data, and pages need few queries.
- Interfaces: `wsgi.py` imports the URL configuration so that `--preload` loads the data before the fork, then calls `gc.freeze()` to keep the pages shared. No database connection may be opened before the fork. NEASE takes its graph from `load_data` and must never modify it, because that object is now shared.
- Page speed: Pfam names and ID lookups become dictionaries built at start-up. Per-transcript queries become one query per page. NEASE `load()` learns to rebuild a missing graph in this phase, one phase before anything is saved without it, so that phase 3 can be reverted safely. Partner edges are grouped once instead of scanning the graph for every partner.
- Compression: gzip in nginx for HTML, CSS, JavaScript, JSON and CSV.
- Touches: `DomainExplorer/wsgi.py`, `Process/{load_data,process_data,network_analysis,transcript,exonstodomain,gene}.py`, `nease/load.py`, `docker/nginx/nginx.conf.template`.
- Checks: page snapshots match; query count for TP53 is 30 or fewer; summed PSS is at most half of the baseline; `curl` shows gzip; `harness.sh`. a smoke test with gunicorn and PostgreSQL. Acceptance tests: A7 to A12, A16, A22.
- Evidence: before and after table for memory, time, queries and page size.
- Rollback: revert the commit; no data changes.
- Runs on: laptop

## Phase 3: NEASE speed and storage
- Goal: NEASE runs faster and saves only what cannot be rebuilt.
- Interfaces: a cache keyed by organism and the set of confidences holds the filtered graph; the annotated edge set and pathway degrees are also keyed by the DDI-only option. Cached objects are read-only. The number of cached graphs is limited to four per worker, because each one costs memory in every worker. Changed during phase 3: the cache holds filtered views of the shared graph instead of copies, because four copies per worker broke the memory limit of A9 (see ADR 0009).
- Storage: `save()` leaves out the graph; `load()` from phase 2 already rebuilds it from the organism and confidences. Files written by the old code still contain the graph and are used as they are.
- Touches: `nease/{nease,functions,annotated_graph,load}.py`, `Process/nease_output.py` only if needed.
- Checks: golden snapshot unchanged; full enrichment table equal within 1e-9; overlapping runs match isolated runs; a new saved run reopens correctly; memory measured again with a full cache; old saved run opens; `harness.sh`. Acceptance tests: A13 to A16, A20, A21, plus A1 to A12, A17 to A19 and A22 again on the final branch.
- Final phase: `/verify-phase` with the Haiku verifier, Codex adversarial review and mutation testing.
- Evidence: before and after table for run time and file size.
- Rollback: revert the commit. Runs saved without a graph still open, because phase 2 can already load them. Reverting phase 2 as well would make them unreadable.
- Runs on: laptop

## Server test by the user
1. Build the new images, but do not start them.
   Also run `md5sum container/domain/data/*/DomainG.pkl container/domain/nease/data/*/graph.pkl`. The two human files must be equal, and so must the two mouse files, because NEASE now uses `DomainG.pkl`. Check that `Pfam-A.clans.tsv` is in the human data folder.
2. Run `docker-compose run --rm --entrypoint auto_clean.sh web --dry-run` and check the list.
3. Start the containers and test the pages, a network job, an old NEASE link and a new NEASE run.
Merge and phase 4 follow after the user's report.

## Codex critique
| # | Point | Decision | Reason |
|---|---|---|---|
| 1 | Old job inputs stay downloadable | act on | nginx serves only UUID-named job files; new criterion A17. |
| 2 | Cleanup could delete eternal results if the folder is missing | act on | Cleanup stops in that case; new criterion A18, and A4 covers nested files and saved-run retention. |
| 3 | Reverting phase 3 makes new runs unreadable | act on | Loading without a graph moves to phase 2, before compact saving starts. |
| 4 | No test reopens a newly saved run | act on | New criterion A20. |
| 5 | Memory is measured before the caches exist | act on | A9 is measured again after phase 3 with a full cache of at most four graphs. |
| 6 | Sequential runs do not prove isolation | act on | New criterion A21 with overlapping runs. |
| 7 | Preload checks do not prove database safety | act on | New criterion A22 with PostgreSQL. |
| 8 | Job expiry and organism are underspecified | act on | Expiry counts from the stored creation time; new criterion A19. |
| 9 | Several checks lack exact pass conditions | act on | A6, A11 and A13 now name limits, versions, pages and comparison rules. |

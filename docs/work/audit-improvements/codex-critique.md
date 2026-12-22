I found **nine substantive issues**. The first three should be resolved before implementation. The three-phase structure itself is reasonable and consistent with ADR 0008.

## Findings

1. **Phase 1 leaves existing user inputs publicly accessible.** The plan moves new inputs outside `MEDIA_ROOT`, but existing numeric pickle files remain accessible through nginx until cleanup removes them. Invalidating Django job links does nothing to prevent direct downloads. Add an explicit migration or nginx denial rule for legacy inputs and numeric downloads. Verify that previously accessible URLs stop working immediately after deployment.  
   Evidence: `PLAN.md:9–12`, ADR `0005:5–8`, `container/domain/views.py:59–61,734–737`, `docker/nginx/nginx.conf.template:34–35`.

2. **The cleanup can irreversibly delete eternal results if it cannot identify protected runs.** A4 tests normal retention, but neither the specification nor the plan defines what happens when the eternal directory is missing, unreadable or incorrectly mounted. Require cleanup to abort before deleting media if it cannot establish the protected set. Test those failures, nested result files and the existing 0-, 7-, 31- and 186-day event retention policies.  
   Evidence: `SPEC.md:28–29`, `PLAN.md:12–14`, ADR `0006:8,15`, `docker/web/auto_clean.sh:6–24`.

3. **The promised independent rollback is incompatible with the new NEASE storage format.** Phase 3 explicitly acknowledges that reverting it makes newly saved runs unreadable. Requiring users to repeat analyses is especially problematic for eternal runs whose original inputs may no longer be available. Define a recovery procedure and test it before deployment. A simpler alternative is to land backward-compatible loading separately before enabling compact writes.  
   Evidence: `PLAN.md:4,31,36`, `SPEC.md:14`, ADR `0006:8`.

4. **There is no acceptance test for reopening a newly saved compact run.** A14 verifies graph omission, while A15 exercises only the legacy format. Both can pass when graph reconstruction is completely broken. Add a save–restart–load test that compares pathway results against the original analysis for both organisms, with and without predicted interactions and with DDI-only enabled and disabled.  
   Evidence: `SPEC.md:37–39`, `PLAN.md:30–33`, `container/domain/nease/nease.py:115–121,280–292`.

5. **The memory acceptance test happens before the final memory-intensive change.** Phase 2 establishes the PSS improvement, then Phase 3 introduces per-worker graph caches without repeating A9. The final application could lose most of the measured savings. Specify a cache limit, a reproducible workload that fills it, and a final PSS measurement including the gunicorn master and all workers. Confirm that every worker actually served the workload.  
   Evidence: `SPEC.md:31–33`, `PLAN.md:8,23,30–35`, `docker/web/start.sh:10`.

6. **Sequential NEASE comparisons cannot establish isolation under production concurrency.** The plan checks two consecutive runs, but production uses two threads per worker. Concurrent requests can expose shared mutable state that sequential tests miss. Add overlapping analyses with different settings, compare each against an isolated reference, and verify that the shared graph remains unchanged. Also repeat a previous configuration after cache eviction.  
   Evidence: `PLAN.md:19,30,33`, ADR `0008:15`, `docker/web/start.sh:10`.

7. **The preload checks do not establish database safety.** Phase 2 prohibits opening database connections before the fork, but A7 only checks module membership. A successful import can satisfy A7 while leaving an inherited database connection. Add a startup check that detects connection creation during preload and a PostgreSQL-backed smoke test after workers fork. The recorded SQLite baselines cannot establish this production behavior.  
   Evidence: `SPEC.md:12,31,43`, `PLAN.md:19,23`.

8. **Job expiry and ownership of generated downloads are underspecified.** A3 does not establish whether a 32-day-old job must expire before cron runs. Network downloads are regenerated under the job ID, so their modification times can differ from the input's age. The organism also comes independently from the URL. Define expiry from job creation, bind the organism to the stored input, and test that changing the organism cannot overwrite an existing job's downloads.  
   Evidence: `SPEC.md:19,26–28`, ADR `0005:8`, `container/domain/views.py:752–774`, `container/domain/Process/network_analysis.py:207–208,230,240`.

9. **Several acceptance checks lack reproducible pass conditions.** A6 leaves the upload ceiling and supported nginx release unspecified. A11 does not identify page fixtures, comparison fields or how generated UUIDs are normalized. A13 does not define row identity, duplicate handling, zero values or missing values. Set these rules before capturing baselines. For uploads, test both a valid 100,000,000-byte file with multipart overhead and a request exceeding the explicit nginx limit.  
   Evidence: `SPEC.md:30,35,37`, `PLAN.md:8,12,33`, `container/domain/views.py:871–873`.

## Recommendation

Keep the existing phases, but make baseline definitions a prerequisite for Phase 1 and repeat the security, scientific-equivalence and memory checks against the final combined branch. This requires little additional infrastructure and closes the main gaps between individual phase acceptance and production behavior.

I read both task documents and all four linked ADRs and inspected the relevant implementation and deployment files. I did not edit files or run the application, benchmarks or test suite.
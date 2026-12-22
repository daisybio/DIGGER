I found **nine issues worth resolving before implementation**. The most important are gaps in the regression checks that could allow the restructuring to change behaviour while passing acceptance.

### 1. The production smoke test can pass when NEASE fails.

A21 requires HTTP 200 everywhere. Several exception handlers already return the NEASE setup page with HTTP 200. Network failures can similarly return an information page.

**Evidence:** `SPEC.md:59`, `PLAN.md:54`, `container/domain/views.py:768–782,856–859,978–990`.

Require the expected result template, representative result content and a successfully reopened NEASE run for each organism.

### 2. The graph checks can miss changes to scientific information.

A16 compares node and edge counts. The existing snapshot reader sorts the words of each graph item, losing associations between properties and values. Equal counts can conceal changed endpoints, confidence assignments or domain membership. The planned conversion of JavaScript constants introduces another opportunity for silent changes.

**Evidence:** `SPEC.md:52–54`, `PLAN.md:44–46`, `container/domain/test_page_snapshots.py:23–25,49–51`, `docs/decisions/0011-snapshots-human-and-mouse.md:10`.

Record structured graph references before conversion. Compare identities, endpoints, relevant attributes and visible graph contents after each switch. Include a deliberate endpoint or confidence change that preserves counts.

### 3. The SQL consolidation breaks an existing test, and A11 does not establish its stated guarantee.

An existing test directly accesses `process_data.engine`, which ADR 0013 requires moving. Phase 2 omits test changes. Furthermore, the query counter currently covers four human pages and permits any increase up to 30 queries.

**Evidence:** `PLAN.md:23–25`, `SPEC.md:49`, `docs/decisions/0013-data-access-modules.md:8`, `container/domain/test_shared_data.py:44–56,69–72`, `container/domain/test_page_snapshots.py:15–20`.

Update the test caller in the data-access commit. Record baseline query counts per covered page and organism, then compare against those counts.

### 4. Search-form snapshots do not establish that the lookup refactor preserves behaviour.

Phase 3 merges symbol lookup and ID cleaning. A2 requires snapshots of the forms but does not specify submitted inputs, redirects, validation failures or ambiguous results. An unchanged form can submit to broken lookup logic.

**Evidence:** `SPEC.md:26,40`, `PLAN.md:11–15,32–35`.

Add baseline request tests for both forms and organisms covering valid IDs, symbols, whitespace, unknown inputs and ambiguous matches where applicable. Assert the resulting destination or displayed error.

### 5. The promised classic-enrichment stub has no implementation phase or acceptance test.

The spec explicitly promises a stub for the online enrichment service. No phase schedules it, and none of A1–A21 requires it.

**Evidence:** `SPEC.md:68`, `PLAN.md:6–16,30–36`, `container/domain/views.py:1013–1014`. The command `git grep -n 'classic' -- 'container/domain/test*.py'` returned no matches.

Add a deterministic stub in Phase 1 and exercise the successful and failing response paths without contacting Enrichr.

### 6. The logging criterion leaves a privacy failure untested.

A8 requires tracebacks while excluding submitted IDs. Exception messages themselves can contain submitted values. Moving explicit gene-list messages to DEBUG does not prevent those values from appearing in an INFO-level or ERROR-level traceback.

**Evidence:** `SPEC.md:46`, `docs/decisions/0014-logging.md:8`, `PLAN.md:24–26`.

Force an exception containing a distinctive submitted identifier and capture the actual formatted production log output. Require useful traceback information and absence of the identifier. Also assert that an ordinary INFO message appears.

### 7. The CI cache has no invalidation or restoration acceptance check.

The workflow caches downloaded data and a generated SQLite database. Neither A4 nor A5 establishes that a subsequent run uses compatible cached data after an importer, schema or archive change. A successful cold run cannot establish this.

**Evidence:** `SPEC.md:42–43,64`, `PLAN.md:14–18`, `docs/decisions/0012-ci-with-zenodo-data.md:8,16`.

The simpler alternative is to cache only the verified archives and rebuild SQLite on each run. If database caching is necessary, specify its invalidation inputs and demonstrate both cache restoration and invalidation.

### 8. The plan conflicts with the agreed commit and pull-request sequence.

The spec and ADR 0010 require one commit per item. Phase 3 explicitly schedules four commits for one item, and Phase 4 permits further splitting. The spec also places the pull request at the end, while Phase 1 requires a draft pull request. Consequently, the distinction between checks after every commit and checks after every item matters.

**Evidence:** `SPEC.md:15,24,39–40`, `PLAN.md:4,18,32,44`, `docs/decisions/0010-code-structure-scope.md:8,19`.

Resolve this before recording evidence. I recommend one early draft pull request, snapshot checks after every commit and the full harness after every completed item. Record the agreed exception to the commit policy in the ADR.

### 9. The performance and memory comparison has no reproducible baseline procedure.

The spec requires investigation of a measurable change, but the plan schedules the comparison only at the end. It specifies neither workloads nor measurement methods, repetitions or thresholds. This leaves reviewers without a consistent way to judge a regression, particularly given the shared-memory design.

**Evidence:** `SPEC.md:17,62`, `PLAN.md:54–55`, `docs/decisions/0009-share-data-between-workers.md:8,13–16`.

Record baseline measurements in Phase 1 using the same representative requests, worker configuration and warm-up procedure intended for final verification. Use proportional set size for shared memory and define what variation warrants investigation.

---

I read both task documents and all eight linked ADRs and inspected the relevant existing tests and application paths. I did not edit files or run the application, harness or browser checks. The findings concern the plan and its ability to establish acceptance.
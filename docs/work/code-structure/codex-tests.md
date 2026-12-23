Created [tests/acceptance/test_code_structure.py](tests/acceptance/test_code_structure.py). No other files modified. I did not read implementation code.

**Verification:** All 23 tests collected in `digger-verify`. A3 and A15 exposed the existing snapshot reader’s missing JSON support. A16 reported missing Playwright.

| Criterion | Test | Coverage or limitation |
|---|---|---|
| A1 | `test_A1` | Golden-file diff and existing snapshots |
| A2 | `test_A2` | Recording history and snapshot execution, partial coverage |
| A3 | `test_A3` | Deliberate content and graph mutations |
| A4 | `test_A4` | Workflow configuration, live PR run unverified |
| A5 | `test_A5` | Workflow checks, tampering and cache restoration unverified |
| A6 | `test_A6` | Dead names, files and Django commands |
| A7 | `test_A7` | AST print-call detection |
| A8 | `test_A8` | Requires production settings |
| A9 | `test_A9` | SQL and engine placement |
| A10 | `test_A10` | Requires temporary organism dataset |
| A11 | `test_A11` | Requires baseline query recordings |
| A12 | `test_A12` | Regression checks only. Consolidation requires code review |
| A13 | `test_A13` | AST tuple-return detection |
| A14 | `test_A14` | Graph construction and JSON label escaping |
| A15 | `test_A15` | Legacy and JSON snapshot reader |
| A16 | `test_A16` | Requires Chromium, Playwright and baseline recordings |
| A17 | `test_A17` | Template inheritance and shared includes |
| A18 | `test_A18` | Pinned versions and downloaded integrity hashes |
| A19 | `test_A19` | Existing legacy-run regression |
| A20 | `test_A20` | Full harness execution |
| A21 | `test_A21` | Requires production stack and recorded page expectations |
| A22 | `test_A22` | Requires recorded search requests and responses |
| A23 | `test_A23` | Requires recorded Enrichr responses and expected results |

The full suite remains unexecuted. Historical recordings, live infrastructure checks and A12’s structural review remain outstanding.
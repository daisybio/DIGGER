Added ten pytest tests in [test_dependency_upgrade.py](/home/konstantin/Programming/DIGGER/tests/acceptance/test_dependency_upgrade.py), one per criterion ID. I read no implementation code and changed only that file. The Docker Python wrapper collected all ten tests. The acceptance checks themselves were not run.

| Criterion | Test | Coverage |
|---|---|---|
| A1 | `test_A1` | Builds the web image, checks runtime versions, and runs `pip check`. |
| A2 | `test_A2` | Checks installed packages against open Dependabot alerts and verifies the four removed packages are absent. The spec lists no exceptions. |
| A3 | `test_A3` | Runs Django’s system check with removal warnings treated as errors. |
| A4 | `test_A4` | Runs both verification scripts and requires passing tests. CRAP enforcement relies on the harness exit status. |
| A5 | `test_A5` | Runs the NEASE golden test and compares the snapshot byte-for-byte with `master`. |
| A6 | `test_A6` | Runs the page, handoff, and settings suites and checks for skipped or deselected tests. |
| A7 | `test_A7` | Imports both loaders with freshly extracted published archives. Per-pickle coverage and exact organism-key equality remain unverified because the spec does not identify the pickle inventory or the public dictionary exports. |
| A8 | `test_A8` | Migrates and imports datasets under production settings, asserts PostgreSQL 16, and reads an imported row. |
| A9 | `test_A9` | Checks the Compose image, the new volume name, and runbook presence. The seeded restore and rollback instructions remain unverified because the checkout contains neither a rehearsal script nor the runbook. |
| A10 | `test_A10` | Runs the mutation harness and requires a positive evaluated-mutant count and a reported score. |
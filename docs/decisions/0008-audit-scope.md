# 0008: No NEASE job queue, and code structure comes later
Date: 2026-12-22 · Status: accepted · Task: docs/work/audit-improvements

## Context
The audit of 2026-12-22 proposed four phases and raised a background queue for NEASE runs. Long runs have not caused problems so far.

## Decision
NEASE keeps running inside the web request. Phases 1 to 3 are delivered on one branch with one commit per phase. Phase 4, the code restructuring, starts after the user has tested phases 1 to 3 on the server.

## Alternatives considered
- Add a queue now – another service to operate without a known problem to solve.
- Include phase 4 – mixes restructuring with behaviour changes and makes a server problem harder to trace.

## Consequences
Ten simultaneous long runs can still occupy all request threads. Revisit the queue if that happens. The findings for phase 4 are kept in `docs/work/code-structure/NOTES.md`.

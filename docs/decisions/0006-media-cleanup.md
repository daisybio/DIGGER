# 0006: Media cleanup keeps eternal NEASE runs
Date: 2026-12-22 · Status: accepted · Task: docs/work/audit-improvements

## Context
The cleanup script never deleted media, because a missing `$` made `find` reject its argument. Repairing it alone would also delete the tables and plots of NEASE runs that were saved as eternal.

## Decision
The cleanup deletes media older than 186 days but keeps every file that belongs to a run in `nease_events/eternal`. The script gets a `--dry-run` option, and the user checks its list on the server before the first real run.

## Alternatives considered
- Delete all old media – breaks the links of eternal runs.
- Leave the script broken – media grows without limit.

## Consequences
The first real run on the server deletes a backlog and cannot be undone. The dry run must happen before the new container starts its daily cron job.

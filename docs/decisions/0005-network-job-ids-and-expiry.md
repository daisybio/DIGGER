# 0005: Unguessable network jobs that expire
Date: 2026-12-22 · Status: accepted · Task: docs/work/audit-improvements

## Context
Network jobs are numbered with `random.randrange(500)`. Users overwrite each other's jobs, and anyone can read a job by guessing its number. Inputs are stored as pickle files under the publicly served media folder.

## Decision
Each job gets a UUID. Its input is stored as JSON outside the media folder. Jobs and their download files are deleted after 31 days. Old numeric links show a page that says the job has expired.

## Alternatives considered
- Keep old numeric links working – they may already show another user's data.
- Keep jobs for 186 days like other media – more storage for results that are quick to recompute.

## Consequences
Anyone who has a link can still open the job, as with NEASE runs. Links in old bookmarks stop working. The cleanup script must cover the new job folder.

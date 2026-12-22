# 0011: Snapshots cover human and mouse equally
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
All snapshots recorded so far are human. The local mouse data differed from Zenodo record 14770005 in four files, and `DDI.pkl` was missing. The server uses the Zenodo data.

## Decision
The local mouse data was replaced with the Zenodo version on 2026-12-22. Every new snapshot is recorded for human and mouse, with the unchanged code and in new files. The files recorded earlier are never regenerated.

Graph items are recognised in the snapshot test by their JavaScript form. When the graphs become JSON, only the reader of the test changes, in a commit of its own that also passes on the code before the change.

## Alternatives considered
- Human snapshots only, with a local comparison for mouse – GitHub would not notice a mouse error.
- Keep the old local mouse data – its snapshots would fail on GitHub and would not describe the server.

## Consequences
Snapshots depend on this Zenodo record. New data files need newly recorded snapshots. The replaced files are kept on the laptop in `.claude/.cache/mouse-data-before-zenodo/`.

# 0012: GitHub Actions test pull requests with the Zenodo data
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
The repository has no continuous integration. Importing the URLs of the app loads the graphs, so nearly every test needs the data files, which are not in git. The archives on Zenodo are public, 151 MB in size and licensed under CC BY 4.0.

## Decision
A workflow runs on every pull request and on nothing else. It downloads both archives, checks their checksums, caches the verified archives, builds the SQLite database and runs `harness.sh`. Mutation testing and the NEASE sweep are not part of it.

## Alternatives considered
- A small data set in git – needs its own snapshots and upkeep.
- Only tests without data – covers almost nothing.
- Runs on every push – not wanted by the user.
- Cache the database as well – it could be out of date after a change to the importer.

## Consequences
GitHub does not share caches between pull requests unless the default branch has one, and no workflow runs there. The first run of each pull request therefore downloads the data again and fails if Zenodo is unavailable. Zenodo returned HTTP 504 once on 2026-12-22, so the download needs retries. Making the workflow a condition for merging is a repository setting that the user controls.

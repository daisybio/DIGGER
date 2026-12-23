# 0015: Browser libraries are pinned on unpkg
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
`vis-network` and `feather-icons` load from unpkg without a version. A new release can break pages or run changed code. The other libraries in `base.html` already have versions and integrity hashes.

## Decision
Both stay on unpkg, with a fixed version and an integrity hash: `vis-network` 10.3.2 and `feather-icons` 4.29.2, the versions that unpkg served on 2026-12-22.

## Alternatives considered
- Serve the files ourselves – removes the dependency on unpkg, but adds library files to maintain in git.

## Consequences
Updates need a deliberate change of version and hash. Pages still need unpkg to be reachable.

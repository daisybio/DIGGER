# 0004: Prefer loading existing pickles unchanged; drop dead pins
Date: 2026-12-13 · Status: accepted · Task: docs/work/dependency-upgrade

## Context
The data archives on Zenodo hold pickles written with networkx 2.4 and pandas 1.3.5. Regenerating them is allowed but unwanted. kaleido, pickle5, biopython and chardet are pinned but unused or Python 3.7-only (pickle5 imports in nease/ are plain pickle on Python 3.8+).

## Decision
The existing pickles should load unchanged. If a package version breaks loading, that package is lowered to the newest working version and the reason is recorded in EVIDENCE.md, before any data is regenerated. kaleido, pickle5, biopython and chardet are removed from requirements, and the three pickle5 imports become pickle.

## Alternatives considered
- Regenerate all data with the new stack – costly and changes published archives.
- Keep the dead pins – keeps open alerts and a Chrome dependency for no use.

## Consequences
The golden NEASE snapshot and the page tests become the compatibility proof. Some pins may end below the newest release.

# 0002: Move the web app to Python 3.12 and Django 5.2 LTS
Date: 2026-12-13 · Status: accepted · Task: docs/work/dependency-upgrade

## Context
About 100 open Dependabot alerts all sit in docker/web/requirements.txt. The fixes need Django 5.2.17 or newer, Pillow 13 (Python 3.11 or newer), urllib3 2.8 and sqlparse 0.6, none of which run on Python 3.7 or Django 2.2. The host already runs Python 3.12.

## Decision
The web image uses python:3.12 and Django 5.2.x (latest patch, 5.2.20 at the time of writing). pandas stays on 2.3.x and SQLAlchemy on 2.0.x. Every other package moves to the newest release that works with this set, as listed in SPEC.md.

## Alternatives considered
- Python 3.11 – supported for less time and gives no benefit over 3.12 here.
- Django 6.x – not an LTS and not needed to close any alert.
- pandas 3.x – forces SQLAlchemy 2 semantics and copy-on-write changes with no alert to fix.
- Staying on Django 4.2 – end of life, and alerts need 5.2.x.

## Consequences
Pinned-stack habits from earlier work (stay on Python 3.7) no longer apply. The verify-repo Docker image must be rebuilt on 3.12, which also unblocks mutmut. Code using removed Django or pandas APIs must be changed.

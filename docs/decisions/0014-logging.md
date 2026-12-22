# 0014: Logging instead of print
Date: 2026-12-22 · Status: accepted · Task: docs/work/code-structure

## Context
The web app and the NEASE library contain about 90 `print` calls. They have no level or source, and some print the gene lists that users submit.

## Decision
The web code and `domain/nease/` use `logging`. Messages from level INFO go to the container log. Errors keep their traceback. Progress messages and everything that contains submitted gene lists are DEBUG. `import_datasets` keeps `print`, because this is its command output.

In production, errors that Django logs itself, such as the traceback of an unhandled page error, also go to the container log (decided by the user on 2026-12-22). Before, Django only tried to mail them to the placeholder address in `ADMINS`; this mail is no longer sent. Django's warnings stay out, because a 404 names the URL, which can contain submitted IDs.

## Alternatives considered
- Leave `domain/nease/` unchanged as a vendored library – it holds half of the calls and was already changed in the audit.

## Consequences
The server log becomes shorter and no longer shows submitted gene lists by default. The text of an exception can still contain a submitted value. To see the DEBUG messages, the level has to be changed in the settings.

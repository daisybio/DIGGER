# 0007: Postgres is reachable from localhost only
Date: 2026-12-22 · Status: accepted · Task: docs/work/audit-improvements

## Context
`docker-compose.yml` publishes Postgres on port 5461 on all network interfaces. The user confirmed that nothing outside the server connects to it.

## Decision
The port is bound to `127.0.0.1`.

## Alternatives considered
- A firewall rule – needs upkeep outside the repository.
- No published port – removes `psql` access from the server itself.

## Consequences
Access from another machine needs an SSH tunnel. The web container is not affected, because it uses the internal Docker network.

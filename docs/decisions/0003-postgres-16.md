# 0003: Upgrade the compose database to PostgreSQL 16
Date: 2026-12-13 · Status: accepted · Task: docs/work/dependency-upgrade

## Context
docker-compose.yml uses postgres:12.0. Django 5.2 supports PostgreSQL 14 and newer only. Postgres data directories are not compatible across major versions.

## Decision
The compose image becomes postgres:16. A runbook in docs/work/dependency-upgrade/ describes dumping the old database and restoring it into the new volume. The user performs the production migration.

## Alternatives considered
- Leave postgres 12 – unsupported by Django 5.2, would break in production.
- postgres 17 – newer than needed, 16 is mature and supported until 2028.

## Consequences
Deployers must run the dump and restore once. Local checks run on SQLite and cannot prove the Postgres path, so a throwaway Postgres 16 container check is needed.

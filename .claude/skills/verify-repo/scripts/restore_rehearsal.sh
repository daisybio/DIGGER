#!/usr/bin/env bash
# Throwaway check for the PostgreSQL 12 to 16 runbook: seed a postgres:12.0 container through the app image,
# dump it with pg_dumpall, restore into a fresh postgres:16 container and read the seeded rows back.
# Uses only its own containers, network and volumes (removed at exit).
set -euo pipefail
root=$(git rev-parse --show-toplevel)
n=digger-rehearsal-$$
trap 'docker rm -f -v $n-old $n-new >/dev/null 2>&1 || true; docker network rm $n >/dev/null 2>&1 || true; rm -rf "$tmp"' EXIT
tmp=$(mktemp -d "$root/.claude/.cache/rehearsal.XXXXXX"); chmod 777 "$tmp"
docker network create $n >/dev/null
wait_db() { docker exec "$1" sh -c 'for i in $(seq 1 60); do pg_isready -h 127.0.0.1 -U postgres && exit 0; sleep 1; done; exit 1' >/dev/null; }
docker run -d --name $n-old --network $n --network-alias db -e POSTGRES_PASSWORD=postgres postgres:12.0 >/dev/null
wait_db $n-old; sleep 3
manage() {
  docker run --rm --network $n -u "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 \
    -e DJANGO_SETTINGS_MODULE=DomainExplorer.settings.production -e DEBUG=False -e BASE_URL=https://example.test \
    -e HIPPIE_HANDOFF_SECRET=rehearsal -v "$root/container:/code:ro" -v "$tmp:/code/run" -w /code \
    --entrypoint python digger-web manage.py "$@"
}
# Django 5.2 refuses PostgreSQL 12 and the Django 2.2 image cannot read the protocol-5 data pickles,
# so the old database is seeded with plain SQL shaped like the app's tables.
docker exec $n-old psql -U postgres -q -c "
CREATE TABLE domain_neasesavedrun (run_id varchar(36) PRIMARY KEY, saved_for_days integer NOT NULL, custom_name varchar(255) NOT NULL);
INSERT INTO domain_neasesavedrun VALUES ('rehearsal-run', 7, 'seeded');
CREATE TABLE ppi_data_rehearsal AS SELECT generate_series(1, 1000) AS id;"
docker exec $n-old pg_dumpall -U postgres > "$tmp/dump.sql"
tail -n 3 "$tmp/dump.sql" | grep -q 'PostgreSQL database cluster dump complete'
docker rm -f -v $n-old >/dev/null
docker run -d --name $n-new --network $n --network-alias db -e POSTGRES_PASSWORD=postgres postgres:16 >/dev/null
wait_db $n-new; sleep 3
docker exec -i $n-new psql -U postgres -q -f - < "$tmp/dump.sql" >/dev/null 2>"$tmp/restore.err" || true
grep -i "error" "$tmp/restore.err" | grep -vi "already exists" && { echo "restore errors above"; exit 1; } || true
# The dump carries the PostgreSQL 12 md5 password hash, which PostgreSQL 16 (scram-sha-256) rejects over TCP.
docker exec $n-new psql -U postgres -q -c "ALTER USER postgres PASSWORD 'postgres'"
docker exec $n-new psql -U postgres -tA -c "SHOW server_version"
[ "$(docker exec $n-new psql -U postgres -tA -c "SELECT run_id, custom_name FROM domain_neasesavedrun")" = "rehearsal-run|seeded" ] || { echo "seeded saved run missing after restore"; exit 1; }
echo "saved run restored"
[ "$(docker exec $n-new psql -U postgres -tA -c "SELECT count(*) FROM ppi_data_rehearsal")" = 1000 ] || { echo "imported table rows missing after restore"; exit 1; }
manage shell --verbosity 0 -c "
from django.db import connection
c = connection.cursor(); c.execute('SELECT count(*) FROM ppi_data_rehearsal'); print('django', connection.vendor, c.fetchone()[0]); c.execute('SELECT custom_name FROM domain_neasesavedrun'); print('django saved run', c.fetchone()[0])"

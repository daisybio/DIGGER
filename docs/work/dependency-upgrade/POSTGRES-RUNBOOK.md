# Runbook: moving the DIGGER database from PostgreSQL 12 to 16

The new `docker-compose.yml` runs `postgres:16` and stores its data in a new volume, `postgres16_data`. The old volume, `postgres_data`, is never opened by PostgreSQL 16 and is never modified by this procedure. That makes the switch reversible until you delete the old volume.

PostgreSQL cannot open a data directory written by another major version, so the data moves as a dump (`pg_dumpall`) and a restore. All commands run in the directory that holds `docker-compose.yml`. The database user and password come from `.env`; the examples use `postgres`.

## When to stop writes

Stop writes before the dump and keep them stopped until the restore has been checked. The web app writes to the database when users save NEASE runs and when an admin edits data, so stop the `web` service first:

```
docker-compose stop web nginx
```

The `db` service stays up for the dump. The biological tables (`ppi_data_*`, `exons_to_domains_data_*` and similar) only change when `import_datasets` runs, so do not run it during the switch.

## Switch to PostgreSQL 16

1. Dump everything from the running PostgreSQL 12 container, with the old compose file still checked out (`git stash` or `git checkout master -- docker-compose.yml`):

   ```
   (umask 077; docker-compose exec -T db pg_dumpall -U postgres > digger-pg12.sql)
   ```

   The dump contains the role password hashes, so keep it readable by you only, never commit it, and delete it in "Clean up".

   Check that the file is not empty and ends with `PostgreSQL database cluster dump complete`.

2. Stop the old stack and restore the new `docker-compose.yml`:

   ```
   docker-compose down
   git checkout dependency-upgrade -- docker-compose.yml
   ```

   `down` without `-v` keeps both volumes.

3. Start only the new database. It creates an empty `postgres16_data` volume:

   ```
   docker-compose up -d db
   ```

4. Restore the dump:

   ```
   docker-compose exec -T db psql -U postgres -f - < digger-pg12.sql
   ```

   Errors saying that the `postgres` role or database already exists are expected and harmless. Any other error means the restore is not usable; follow "Switch back" below.

5. Set the database password again. The dump carries the PostgreSQL 12 md5 password hash, and PostgreSQL 16 uses scram-sha-256, so the web app cannot log in (`password authentication failed`) until the password is written again. Open `psql` and use the `\password` command, which asks for the value of `POSTGRES_PASSWORD` from `.env` without putting it in the shell history or the process list:

   ```
   docker-compose exec db psql -U postgres
   postgres=# \password postgres
   ```

   If `POSTGRES_USER` is not `postgres`, do the same for that role.

6. Check the data before starting the app. A table the app needs must be readable, for example:

   ```
   docker-compose exec db psql -U postgres -c "SELECT count(*) FROM domain_neasesavedrun;"
   docker-compose exec db psql -U postgres -c "SHOW server_version;"
   ```

   The server version must start with 16. Use your database name with `-d` if it is not `postgres`.

7. Start the rest and look at the logs:

   ```
   docker-compose up -d --build
   docker-compose logs --tail=50 web
   ```

   Open the site and one NEASE result page. Run `docker-compose exec web python manage.py migrate --noinput`; it should report that nothing needs to be applied.

## Switch back to PostgreSQL 12

Use this if the restore or the app fails. Django 5.2 refuses PostgreSQL 12 ("PostgreSQL 14 or later is required"), so switching back also means going back to the code and images from `master` (Django 2.2, Python 3.7); the old images are tagged `digger-web:py37` and `digger-verify:py37` on the machine that built the upgrade. Nothing has touched `postgres_data`, so the old data is exactly as it was before step 2, except for writes made after the dump was taken (there should be none, because writes were stopped).

```
docker-compose down
git checkout master
docker-compose up -d --build
```

If the app had run against PostgreSQL 16 for a while and you want to go back, the changes made since the switch are lost; dump the PostgreSQL 16 database first with `pg_dumpall` if you need them, and restore them by hand into the old container.

## Clean up

When PostgreSQL 16 has run without problems for a few days, remove the old volume and the dump:

```
docker volume ls | grep postgres_data
docker volume rm <project>_postgres_data
rm digger-pg12.sql
```

After this the switch back to PostgreSQL 12 is no longer possible.

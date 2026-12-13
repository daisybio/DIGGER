---
name: deploy
description: Deploy this Dockerised Django app to our server. Only when I ask.
disable-model-invocation: true
---
Fill once: HOST=<user@server> · APP_DIR=<path on server> · SERVICE=<compose service name> · URL=<https://…/ and text expected on the page>

1. Preconditions, stop and report if one fails: clean working tree on main; `harness.sh` passes; `docker compose build` succeeds locally; `docker compose run --rm SERVICE python manage.py check --deploy` shows no new warnings; `bash ~/.claude/agent-scripts/codex.sh review docs/work/deploy "$(git describe --tags --abbrev=0 2>/dev/null || echo HEAD~10)" "Focus: secrets in images, DEBUG, exposed ports, migrations that lose data."` has nothing to act on.
2. Show me the commands below and wait for my OK. I run `git push` myself.
3. `ssh HOST "cd APP_DIR && git pull --ff-only && docker compose build && docker compose run --rm SERVICE python manage.py migrate --noinput && docker compose up -d && docker compose ps"`
4. Smoke test: `curl -fsS URL` must contain the expected text; on failure show `docker compose logs --tail 50 SERVICE` from the server.
5. Append date and commit to docs/deploys.md.

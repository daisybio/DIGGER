# <project name>
<One line: what this is and who uses it.>

## Commands
- Environment: `<conda activate env | source .venv/bin/activate>`. The check scripts ignore this line: also set `PYENV` in .claude/skills/verify-repo/scripts/config.sh
- Fast checks (also run automatically when Claude stops): `bash .claude/skills/verify-repo/scripts/fast.sh`
- Full harness: `bash .claude/skills/verify-repo/scripts/harness.sh` (final verify adds `--mutation --base <ref>`)
- Local stack: `docker compose up --build` · Tests in the container: `docker compose run --rm web pytest -q`

## Where it runs
- Development and tests: laptop with Docker. Production: our server via Docker Compose, deployed only with /deploy.
- Secrets live in .env (never read by Claude) and on the server, never in the image or repo.

## Where things are
- `<dir>/`: <what lives there>

## Gotchas
- <Things that look right but are wrong, or are easy to break. Add one whenever a bug surprised you.>

## Work and decisions
- Task files: docs/work/<task>/ · Decisions: docs/decisions/ (ADRs)
- Workflow rules come from ~/.claude/rules (Claude Code) and ~/.codex/AGENTS.md (Codex). Codex reads this file directly. Claude Code reads it directly only when there is no CLAUDE.md (recent builds); otherwise it needs a CLAUDE.md containing the single line `@AGENTS.md`.

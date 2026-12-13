# Running checks: Docker image digger-verify

The host has Python 3.12 and cannot import the pinned stack (Python 3.7, Django 2.2, pandas 1.3.5). All checks run through `scripts/dpython.sh`, which runs `python ARGS` in the image `digger-verify` (built from `docker/Dockerfile` on top of the `digger-web` app image, adding pytest-cov, coverage and radon). It mounts the repo at /repo, runs as your user, and uses the development settings (SQLite).

- If `digger-web` is missing, build it first (`docker-compose build web`).
- `docker compose` (plugin) is not installed on this machine; only `docker-compose` is.
- Coverage on Python 3.7 is per file, not per function, so CRAP scores are coarser than on newer Pythons.
- mutmut is not installed in the image (version 3 probably needs a newer Python than 3.7; not tested), so `harness.sh --mutation` is BLOCKED until the Python upgrade. After that: rebuild the image with `--build-arg BASE=<new app image>`, add mutmut to `docker/Dockerfile`, and re-record the baseline.
- Running `fast.sh` by hand needs `</dev/null` (it reads the hook payload from stdin).
- Files created by containers run as root would break later runs; the wrapper passes `-u` so they do not.

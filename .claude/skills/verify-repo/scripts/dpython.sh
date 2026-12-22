#!/usr/bin/env bash
# Runs `python ARGS` in the digger-verify image (Python 3.12 / Django 5.2, the production pin).
# pytest runs inside container/ because the app opens 'domain/data/...' relative to it; coverage paths are rewritten to repo-relative.
set -e
root=$(git rev-parse --show-toplevel)
IMAGE=${VERIFY_IMAGE:-digger-verify}
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -q -t "$IMAGE" "$root/.claude/skills/verify-repo/docker" >&2
args=(); report=""; wd=/repo
for a in "$@"; do { [ "$a" = pytest ] || [ "$a" = manage.py ]; } && wd=/repo/container; done
for a in "$@"; do
  case "$a" in
    --cov=container/*) [ "$wd" = /repo/container ] && a="--cov=${a#--cov=container/}" ;;
    --cov-report=json:*) report="${a#--cov-report=json:}"; a="--cov-report=json:/repo/$report" ;;
  esac
  args+=("$a")
done
rc=0
docker run --rm --entrypoint "" -u "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONNOUSERSITE=1 -e UPDATE_GOLDEN \
  -e DJANGO_SETTINGS_MODULE=DomainExplorer.settings.development \
  -v "$root:/repo" -w "$wd" "$IMAGE" python "${args[@]}" || rc=$?
if [ -n "$report" ] && [ "$wd" = /repo/container ] && [ -f "$root/$report" ]; then
  python3 - "$root/$report" <<'PY'
import json, sys
p = sys.argv[1]
d = json.load(open(p))
d["files"] = {"container/" + k: v for k, v in d["files"].items()}
json.dump(d, open(p, "w"))
PY
fi
exit $rc

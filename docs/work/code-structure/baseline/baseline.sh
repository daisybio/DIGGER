#!/usr/bin/env bash
# Records how the code of 941c095 behaves, and runs commands against that recording.
#   baseline.sh prepare             export the old code and copy the database (once)
#   baseline.sh old|new COMMAND...  run COMMAND in /code with the old or the current code and the recorded runs
# The database copy, the saved NEASE runs and the network jobs stay in .claude/.cache, outside the checkout's own data.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
state=$PWD/.claude/.cache/baseline-941c095
if [ "$1" = prepare ]; then
  [ -e "$state" ] && { echo "$state exists already" >&2; exit 1; }
  mkdir -p "$state/old" "$state/run" "$state/nease_events"
  git archive 941c095 container | tar -x -C "$state/old"
  mkdir -p "$state/old/container/"{run,nease_events,domain/data,domain/nease/data}
  cp container/run/dev.sqlite3 container/run/SECRET.key "$state/run/"
  exit
fi
code=$state/$1/container
if [ "$1" = new ]; then
  rm -rf "$state/new"
  mkdir -p "$code/"{run,nease_events,domain/data,domain/nease/data}
  git ls-files -z --cached --others --exclude-standard container | tar --null -c -T - | tar -x -C "$state/new"
fi
cp tests/acceptance/test_code_structure.py "$code/"
shift
docker run --rm -i --init --shm-size=1g --entrypoint "" -u "$(id -u):$(id -g)" -e HOME=/tmp -e PYTHONHASHSEED=0 -e PYTHONPATH=/code \
  -e PYTHONDONTWRITEBYTECODE=1 -e DJANGO_SETTINGS_MODULE=DomainExplorer.settings.development -e DIGGER_BASELINE=/baseline/baseline.json \
  -v "$code:/code" -v "$PWD/container/domain/data:/code/domain/data:ro" -v "$PWD/container/domain/nease/data:/code/domain/nease/data:ro" \
  -v "$state/run:/code/run" -v "$state/nease_events:/code/nease_events" -v "$PWD:/repo:ro" \
  -v "$PWD/docs/work/code-structure/baseline:/baseline" -w /code "${IMAGE:-digger-browser}" "$@"

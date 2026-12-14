#!/bin/sh
# Usage: tests/preprocess_smoke/run.sh [--strict]
set -e
REPO=$(cd "$(dirname "$0")/../.." && pwd)
docker run --rm --user "$(id -u):$(id -g)" --entrypoint sh -v "$REPO":/repo -e HOME=/tmp -e MPLCONFIGDIR=/tmp/mpl \
  -e PYTHONPATH=/tmp/x digger-web -c \
  "pip install -q --no-deps --target /tmp/x seaborn pyyaml >/dev/null 2>&1 && cd /repo && python -c \"import pandas, numpy, networkx; print(pandas.__version__, numpy.__version__, networkx.__version__)\" && python tests/preprocess_smoke/run_smoke.py /repo /repo/.claude/.cache/preprocess_smoke $*"

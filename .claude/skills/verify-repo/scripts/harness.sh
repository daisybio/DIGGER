#!/usr/bin/env bash
# Full quality harness. Usage: harness.sh [--base REF] [--mutation] [--baseline]
cd "$(git rev-parse --show-toplevel)" || exit 1
S=.claude/skills/verify-repo/scripts
source "$S/config.sh"
base=""; mutation=0; baseline=0
while [ $# -gt 0 ]; do
  case "$1" in --base) base="$2"; shift ;; --mutation) mutation=1 ;; --baseline) baseline=1 ;; esac; shift
done
mkdir -p .claude/.cache
PYTHONNOUSERSITE=1 "$PY" -c 'import pytest_cov, radon' 2>/dev/null || {
  echo "Missing pytest-cov or radon for $PY. Run: $PY -m pip install pytest pytest-cov radon (or set PYENV in $S/config.sh)." >&2
  exit 1
}
in_source() { for p in $SOURCE_PATHS; do case "$1" in "$p"/*) return 0 ;; esac; done; return 1; }
status=0
step() { printf '%-12s %s\n' "$1" "$2"; }

cov=""; for p in $SOURCE_PATHS; do cov="$cov --cov=$p"; done
if eval "$FULL_TEST_CMD $cov --cov-report=json:.claude/.cache/cov.json" >.claude/.cache/tests.log 2>&1; then
  step tests "PASS ($(tail -n 1 .claude/.cache/tests.log))"
else
  step tests "FAIL – see .claude/.cache/tests.log"; tail -n 20 .claude/.cache/tests.log; status=1
fi

for c in "${EXTRA_CHECKS[@]}"; do
  if eval "$c" >.claude/.cache/extra.log 2>&1; then step check "PASS $c"; else step check "FAIL $c"; tail -n 15 .claude/.cache/extra.log; status=1; fi
done

files=""
[ -n "$base" ] && files=$(git diff --name-only "$base"...HEAD -- '*.py' | grep -Ev '(^|/)tests/' | while read -r f; do in_source "$f" && echo "$f"; done || true)
if [ $baseline -eq 1 ]; then
  PYTHONNOUSERSITE=1 "$PY" "$S/crap.py" --cov .claude/.cache/cov.json --write-baseline "$S/../baseline/crap.json" && step baseline "written to .claude/skills/verify-repo/baseline/crap.json"
else
  if PYTHONNOUSERSITE=1 "$PY" "$S/crap.py" --cov .claude/.cache/cov.json --crap-max "$CRAP_MAX" --cc-max "$CC_MAX" --baseline "$S/../baseline/crap.json" ${files:+--files $files}; then step crap PASS; else step crap FAIL; status=1; fi
fi

if [ $mutation -eq 1 ]; then
  if [ -z "$base" ]; then step mutation "BLOCKED – needs --base <ref>"; status=1
  elif bash "$S/mutation.sh" "$base"; then step mutation PASS; else step mutation "FAIL or BLOCKED – see above"; status=1; fi
fi
exit $status

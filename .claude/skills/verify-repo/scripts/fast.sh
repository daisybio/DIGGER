#!/usr/bin/env bash
# Stop hook. Exit 2 sends Claude back to work with stderr as the reason.
[ -t 0 ] || input=$(timeout 2 cat)
printf '%s' "${input:-}" | grep -Eq '"stop_hook_active"[[:space:]]*:[[:space:]]*true' && exit 0
cd "${CLAUDE_PROJECT_DIR:-$(git rev-parse --show-toplevel)}" || exit 0
S=.claude/skills/verify-repo/scripts
[ -e .claude/.cache/stop-off ] && exit 0
[ -n "$(git status --porcelain --untracked-files=normal -- . ':!docs/' ':!.claude/.cache/')" ] || exit 0
source "$S/config.sh"
mkdir -p .claude/.cache
PYTHONNOUSERSITE=1 "$PY" -c 'import pytest_cov, radon' 2>/dev/null || {
  echo "Missing pytest-cov or radon for $PY. Run: $PY -m pip install pytest pytest-cov radon (or set PYENV in $S/config.sh)." >&2
  exit 2
}
in_source() { for p in $SOURCE_PATHS; do case "$1" in "$p"/*) return 0 ;; esac; done; return 1; }
fail=0
if [ -n "$LINT_CMD" ]; then eval "$LINT_CMD" 1>&2 || fail=1; fi
cov=""; for p in $SOURCE_PATHS; do cov="$cov --cov=$p"; done
rm -f .claude/.cache/cov-fast.json
t0=$SECONDS
eval "$FAST_TEST_CMD $cov --cov-report=json:.claude/.cache/cov-fast.json" >.claude/.cache/fast-tests.log 2>&1
rc=$?
took=$((SECONDS - t0))
if [ $rc -ne 0 ] && [ $rc -ne 5 ]; then tail -n 30 .claude/.cache/fast-tests.log 1>&2; fail=1; fi
if [ "$took" -gt "${FAST_BUDGET_S:-60}" ]; then
  echo "WARNING: fast tests took ${took}s, budget ${FAST_BUDGET_S:-60}s. Mark a smaller set with @pytest.mark.fast." >&2
fi
changed=$( { git diff --name-only HEAD; git ls-files --others --exclude-standard; } | grep '\.py$' | grep -Ev '(^|/)tests/' | sort -u | while read -r f; do in_source "$f" && echo "$f"; done)
if [ -n "$changed" ] && [ -f .claude/.cache/cov-fast.json ]; then
  PYTHONNOUSERSITE=1 "$PY" "$S/crap.py" --cov .claude/.cache/cov-fast.json --crap-max "$CRAP_MAX" --cc-max "$CC_MAX" --files $changed 1>&2 || fail=1
fi
[ $fail -eq 0 ] && exit 0
echo "Fast checks failed (see above). Fix them, or tell the user why they cannot pass yet." >&2
exit 2

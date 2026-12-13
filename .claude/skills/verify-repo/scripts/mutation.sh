#!/usr/bin/env bash
# Mutation testing (mutmut 3) on Python files changed since BASE. Usage: mutation.sh BASE
cd "$(git rev-parse --show-toplevel)" || exit 1
S=.claude/skills/verify-repo/scripts
source "$S/config.sh"
base="${1:?usage: mutation.sh BASE}"
MUTMUT="${PYENV:+$PYENV/bin/}mutmut"
command -v "$MUTMUT" >/dev/null || { echo "BLOCKED: pip install mutmut in the env of config.sh" >&2; exit 3; }
grep -qs '\[tool.mutmut\]\|\[mutmut\]' pyproject.toml setup.cfg || { echo "BLOCKED: add [tool.mutmut] source_paths to pyproject.toml" >&2; exit 3; }
globs=()
for f in $(git diff --name-only "$base"...HEAD -- '*.py' | grep -v '^tests/'); do
  for p in $SOURCE_PATHS; do
    case "$f" in "$p"/*) m="${f%.py}"; m="${m#src/}"; m="${m%/__init__}"; globs+=("${m//\//.}.*") ;; esac
  done
done
[ ${#globs[@]} -gt 0 ] || { echo "mutation: no changed source files since $base"; exit 0; }
rm -rf mutants
"$MUTMUT" run "${globs[@]}" >.claude/.cache/mutmut.log 2>&1
"$MUTMUT" results --all true >.claude/.cache/mutmut-results.txt 2>/dev/null
python3 - "$MUTATION_MIN" "${globs[@]}" <<'PY'
import sys, fnmatch
threshold, globs = float(sys.argv[1]), sys.argv[2:]
counts, survivors = {}, []
for line in open(".claude/.cache/mutmut-results.txt"):
    if ":" not in line:
        continue
    name, status = (s.strip() for s in line.rsplit(":", 1))
    if not any(fnmatch.fnmatch(name, g) for g in globs) or status == "not checked":
        continue
    counts[status] = counts.get(status, 0) + 1
    if status in ("survived", "no tests"):
        survivors.append(f"{name}: {status}")
relevant = counts.get("killed", 0) + counts.get("survived", 0) + counts.get("no tests", 0)
score = counts.get("killed", 0) / relevant if relevant else 1.0
open(".claude/.cache/mutation-survivors.txt", "w").write("\n".join(survivors))
print(f"mutation score {score:.2f} (min {threshold}) {counts}")
if survivors:
    print("survivors (see with: mutmut show <name>) in .claude/.cache/mutation-survivors.txt")
sys.exit(0 if score >= threshold else 1)
PY

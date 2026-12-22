#!/usr/bin/env bash
# Mutation testing (mutmut 3) inside the digger-verify image on Python files changed since BASE. Usage: mutation.sh BASE
# Runs one worker with a 5 GB memory cap, mutates only lines the fast tests cover, and stops after MUTATION_BUDGET_S seconds.
# Fails on tool errors or zero evaluated mutants; the score is informational unless MUTATION_ENFORCE=1.
cd "$(git rev-parse --show-toplevel)" || exit 1
S=.claude/skills/verify-repo/scripts
source "$S/config.sh"
base="${1:?usage: mutation.sh BASE}"
budget="${MUTATION_BUDGET_S:-1200}"
IMAGE=${VERIFY_IMAGE:-digger-verify}
docker image inspect "$IMAGE" >/dev/null 2>&1 || { echo "BLOCKED: build the $IMAGE image (see $S/dpython.sh)" >&2; exit 3; }
files=()
for f in $(git diff --name-only "$base"...HEAD -- 'container/*.py' | grep -Ev '(^|/)(tests?|test_[^/]*|conftest|migrations/[^/]*)\.py$|/tests\.py$|/migrations/'); do
  [ -f "$f" ] && files+=("${f#container/}")
done
[ ${#files[@]} -gt 0 ] || { echo "mutation: no changed source files since $base"; exit 0; }
mkdir -p .claude/.cache
paths=$(printf '"%s", ' "${files[@]}")
cat > container/pyproject.toml <<TOML
[tool.mutmut]
source_paths = [${paths%, }]
also_copy = ["conftest.py", "pytest.ini", "manage.py", "templates/", "run/", "domain/", "DomainExplorer/"]
pytest_add_cli_args = ["-m", "fast", "-p", "no:cacheprovider"]
mutate_only_covered_lines = true
TOML
rm -f .claude/.cache/mutmut.log .claude/.cache/mutmut-results.txt .claude/.cache/mutation-survivors.txt
docker run --rm --entrypoint "" --memory 5g --memory-swap 5g --cpus 4 -u "$(id -u):$(id -g)" \
  -e HOME=/tmp -e PYTHONNOUSERSITE=1 -e PYTHONPATH=/opt/mutmut-coverage -e DJANGO_SETTINGS_MODULE=DomainExplorer.settings.development \
  -v "$PWD:/repo" -w /repo/container "$IMAGE" bash -c "
    rm -rf mutants
    timeout $budget mutmut run --max-children 1 > /repo/.claude/.cache/mutmut.log 2>&1
    echo run-exit \$? >> /repo/.claude/.cache/mutmut.log
    mutmut results --all true > /repo/.claude/.cache/mutmut-results.txt 2>&1
    rm -rf mutants" || { echo "mutation: docker run failed"; exit 1; }
[ -s .claude/.cache/mutmut-results.txt ] || { echo "mutation: no results file; see .claude/.cache/mutmut.log"; exit 1; }
python3 - "$MUTATION_MIN" "${MUTATION_ENFORCE:-0}" <<'PY'
import sys
threshold, enforce = float(sys.argv[1]), sys.argv[2] == "1"
counts, survivors = {}, []
for line in open(".claude/.cache/mutmut-results.txt"):
    if ":" not in line:
        continue
    name, status = (s.strip() for s in line.rsplit(":", 1))
    if status == "not checked":
        continue
    counts[status] = counts.get(status, 0) + 1
    if status in ("survived", "no tests"):
        survivors.append(f"{name}: {status}")
killed, survived = counts.get("killed", 0), counts.get("survived", 0)
evaluated = killed + survived + counts.get("timeout", 0) + counts.get("suspicious", 0)
open(".claude/.cache/mutation-survivors.txt", "w").write("\n".join(survivors))
if not evaluated:
    print("mutation: 0 evaluated mutants; the run failed, see .claude/.cache/mutmut.log")
    sys.exit(1)
score = killed / (killed + survived) if killed + survived else 1.0
print(f"{evaluated} evaluated mutants: {killed} killed, {survived} survived, {counts.get('no tests', 0)} with no covering test")
print(f"mutation score {score:.2f} (min {threshold}, {'enforced' if enforce else 'informational'}); survivors in .claude/.cache/mutation-survivors.txt")
sys.exit(1 if enforce and score < threshold else 0)
PY

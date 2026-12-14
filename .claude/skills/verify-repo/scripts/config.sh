# Sourced by fast.sh, harness.sh and mutation.sh.
# Python runs in the digger-verify Docker image (Python 3.12, Django 5.2) through dpython.sh, because the host cannot run the pinned stack.
# After the Python/Django upgrade: rebuild the image from the new app image (see docker/Dockerfile) and re-record the baseline.
PYENV=""
PY=".claude/skills/verify-repo/scripts/dpython.sh"
FAST_BUDGET_S=60
SOURCE_PATHS="container/domain container/DomainExplorer"
LINT_CMD=""
FAST_TEST_CMD="$PY -m pytest -q -x -m fast -p no:cacheprovider"
# The 6912-test NEASE sweep (domain/tests.py) takes hours and is run on request: $PY -m pytest -q domain/tests.py
FULL_TEST_CMD="$PY -m pytest -q -p no:cacheprovider --ignore=domain/tests.py"
EXTRA_CHECKS=("$PY manage.py check")
CRAP_MAX=30
CC_MAX=10
MUTATION_MIN=0.70

#!/bin/bash
# Deletes old NEASE runs, network jobs and media files. Runs every day at 00:00 as a cron job.
# Usage: auto_clean.sh [--dry-run]   (--dry-run lists the files and deletes nothing)
# DIGGER_ROOT overrides the project root, which is /code in the web container.
set -euo pipefail

DELETE=(-delete)
case "${1:-}" in
    "") ;;
    --dry-run) DELETE=() ;;
    *) echo "Usage: auto_clean.sh [--dry-run]" >&2; exit 2 ;;
esac

ROOT="${DIGGER_ROOT:-/code}"
EVENTS="$ROOT/nease_events"
MEDIA="$ROOT/run/media"

# Without the list of eternal runs, their tables and plots would look like any other old file.
# The slash makes find follow a symlink and fail on a file; otherwise it would report an empty folder.
if ! eternal_runs=$(find "$EVENTS/eternal/" -type f -name '*.pkl' -printf '%f\n'); then
    echo "Cannot read $EVENTS/eternal, nothing was deleted." >&2
    exit 1
fi
KEEP=()
while read -r file; do
    if [ -n "$file" ]; then KEEP+=(-not -name "${file%.pkl}*"); fi
done <<< "$eternal_runs"

# clean FOLDER DAYS [FIND_TESTS...]
clean() {
    local folder=$1 days=$2
    shift 2
    [ -d "$folder" ] || return 0
    echo "Files in $folder older than $days days:"
    find "$folder" -type f -mtime "+$days" "$@" -print "${DELETE[@]}"
}

clean "$EVENTS/zero_days" 0
clean "$EVENTS/seven_days" 7
clean "$EVENTS/thirtyone_days" 31
clean "$EVENTS/onehundredeightysix_days" 186
clean "$ROOT/run/jobs" 31
clean "$MEDIA/jobs" 31
clean "$MEDIA" 186 -not -path "$MEDIA/README" -not -path "$MEDIA/jobs/*" "${KEEP[@]}"

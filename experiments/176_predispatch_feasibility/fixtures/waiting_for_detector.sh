#!/usr/bin/env bash
# waiting_for_detector.sh — Flags tasks that go silent without declaring what they wait on
# Usage: waiting_for_detector.sh <status_file> [max_silent_seconds]
# Status file must contain: STATUS: waiting|running|done
# If STATUS=waiting, must also contain: WAITING_FOR: <description>
# Exit 0 = OK (not waiting, or waiting with fresh declaration)
# Exit 1 = FLAG (silent wait or stale declared wait)

STATUS_FILE="${1:-}"
MAX_SILENT="${2:-120}"

if [ -z "$STATUS_FILE" ] || [ ! -f "$STATUS_FILE" ]; then
  echo "DETECTOR: ERROR — status file missing"
  exit 2
fi

STATUS=$(grep '^STATUS:' "$STATUS_FILE" | head -1 | sed 's/^STATUS:[[:space:]]*//' | tr -d '[:space:]')

if [ "$STATUS" != "waiting" ]; then
  echo "DETECTOR: OK — task status is '$STATUS', not waiting."
  exit 0
fi

WAITING_FOR=$(grep '^WAITING_FOR:' "$STATUS_FILE" | head -1 | sed 's/^WAITING_FOR:[[:space:]]*//')

if [ -z "$WAITING_FOR" ]; then
  echo "DETECTOR: FLAG — task is waiting but has no WAITING_FOR declaration (silent wait)."
  exit 1
fi

if [ "$(uname)" = "Darwin" ]; then
  FILE_MTIME=$(stat -f %m "$STATUS_FILE")
else
  FILE_MTIME=$(stat -c %Y "$STATUS_FILE")
fi
NOW=$(date +%s)
AGE=$((NOW - FILE_MTIME))

if [ "$AGE" -gt "$MAX_SILENT" ]; then
  echo "DETECTOR: FLAG — declared wait is stale (age=${AGE}s > max=${MAX_SILENT}s). Waiting for: $WAITING_FOR"
  exit 1
fi

echo "DETECTOR: OK — declared wait is fresh (age=${AGE}s). Waiting for: $WAITING_FOR"
exit 0

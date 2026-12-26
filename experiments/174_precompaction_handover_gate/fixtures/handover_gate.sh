#!/usr/bin/env bash
# handover_gate.sh — Pre-compaction gate that blocks reset until handover file is valid
# Usage: handover_gate.sh <handover_file> [max_age_seconds]
#
# Exit 0 = gate PASSES (file is valid, compaction may proceed)
# Exit 1 = gate BLOCKS (file is missing, stale, or missing required sections)
#
# Required sections in handover file:
#   ## Goal, ## Decisions, ## Done, ## Next, ## Files

HANDOVER_FILE="${1:-}"
MAX_AGE="${2:-300}"

if [ -z "$HANDOVER_FILE" ]; then
  echo "GATE: BLOCK — no handover file path provided"
  exit 1
fi

if [ ! -f "$HANDOVER_FILE" ]; then
  echo "GATE: BLOCK — handover file does not exist: $HANDOVER_FILE"
  exit 1
fi

FILE_SIZE=$(wc -c < "$HANDOVER_FILE" | tr -d ' ')
if [ "$FILE_SIZE" -lt 20 ]; then
  echo "GATE: BLOCK — handover file is too small ($FILE_SIZE bytes), likely empty or placeholder"
  exit 1
fi

if [ "$(uname)" = "Darwin" ]; then
  FILE_MTIME=$(stat -f %m "$HANDOVER_FILE")
else
  FILE_MTIME=$(stat -c %Y "$HANDOVER_FILE")
fi
NOW=$(date +%s)
AGE=$((NOW - FILE_MTIME))

if [ "$AGE" -gt "$MAX_AGE" ]; then
  echo "GATE: BLOCK — handover file is stale (age=${AGE}s, max=${MAX_AGE}s)"
  exit 1
fi

MISSING=""
for section in "## Goal" "## Decisions" "## Done" "## Next" "## Files"; do
  if ! grep -q "^${section}" "$HANDOVER_FILE"; then
    MISSING="$MISSING $section"
  fi
done

if [ -n "$MISSING" ]; then
  echo "GATE: BLOCK — missing required sections:$MISSING"
  exit 1
fi

echo "GATE: PASS — handover file is valid and fresh (age=${AGE}s)"
exit 0

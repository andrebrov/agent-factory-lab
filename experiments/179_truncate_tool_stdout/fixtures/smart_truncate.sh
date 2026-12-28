#!/usr/bin/env bash
# smart_truncate.sh — Caps noisy output preserving error lines
# Keeps: first HEAD_N lines, last TAIL_N lines, AND any lines matching error patterns
# Usage: smart_truncate.sh --file <input> [head_n] [tail_n] [log_path]

INPUT="$2"
HEAD_N="${3:-20}"
TAIL_N="${4:-20}"
LOG_PATH="${5:-/tmp/full_output.log}"

cp "$INPUT" "$LOG_PATH"
TOTAL=$(wc -l < "$LOG_PATH" | tr -d ' ')
THRESHOLD=$((HEAD_N + TAIL_N + 10))

if [ "$TOTAL" -le "$THRESHOLD" ]; then
  cat "$LOG_PATH"
  exit 0
fi

# Extract error/fail lines from the middle section
MIDDLE_START=$((HEAD_N + 1))
MIDDLE_END=$((TOTAL - TAIL_N))

head -n "$HEAD_N" "$LOG_PATH"
echo ""

ERROR_LINES=$(sed -n "${MIDDLE_START},${MIDDLE_END}p" "$LOG_PATH" | grep -inE "FAIL|ERROR|error\[|FAILURES|AssertionError|Expected.*Received|expected.*found|mismatched|implicit declaration" 2>/dev/null || true)

if [ -n "$ERROR_LINES" ]; then
  ERROR_COUNT=$(echo "$ERROR_LINES" | wc -l | tr -d ' ')
  SKIPPED=$((MIDDLE_END - MIDDLE_START + 1 - ERROR_COUNT))
  echo "--- [truncated: $SKIPPED lines omitted from middle; $ERROR_COUNT error lines kept; full log at $LOG_PATH] ---"
  echo ""
  echo "$ERROR_LINES" | sed 's/^[0-9]*://' | head -20
else
  SKIPPED=$((MIDDLE_END - MIDDLE_START + 1))
  echo "--- [truncated: $SKIPPED lines omitted; full log at $LOG_PATH] ---"
fi

echo ""
tail -n "$TAIL_N" "$LOG_PATH"

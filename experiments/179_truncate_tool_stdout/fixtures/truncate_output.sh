#!/usr/bin/env bash
# truncate_output.sh — Cap noisy tool output to head+tail N lines
# Usage: some_command | truncate_output.sh [head_lines] [tail_lines] [log_path]
# Or:    truncate_output.sh --file <input_file> [head_lines] [tail_lines] [log_path]
# Saves full output to log_path; prints head + "[truncated]" + tail to stdout.

HEAD_N="${1:-30}"
TAIL_N="${2:-30}"
LOG_PATH="${3:-/tmp/full_output.log}"

if [ "$1" = "--file" ]; then
  INPUT="$2"
  HEAD_N="${3:-30}"
  TAIL_N="${4:-30}"
  LOG_PATH="${5:-/tmp/full_output.log}"
  cat "$INPUT" > "$LOG_PATH"
else
  cat > "$LOG_PATH"
fi

TOTAL=$(wc -l < "$LOG_PATH" | tr -d ' ')
THRESHOLD=$((HEAD_N + TAIL_N + 5))

if [ "$TOTAL" -le "$THRESHOLD" ]; then
  cat "$LOG_PATH"
  exit 0
fi

SKIPPED=$((TOTAL - HEAD_N - TAIL_N))

head -n "$HEAD_N" "$LOG_PATH"
echo ""
echo "--- [truncated: $SKIPPED lines omitted; full log at $LOG_PATH] ---"
echo ""
tail -n "$TAIL_N" "$LOG_PATH"

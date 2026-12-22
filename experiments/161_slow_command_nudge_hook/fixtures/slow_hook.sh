#!/usr/bin/env bash
# PostToolUse hook: slow-command nudge
# Reads JSON from stdin, checks if Bash tool exceeded 4s, emits nudge (rate-limited 1x/60s)
set -euo pipefail

THRESHOLD_MS=4000
RATE_FILE="/tmp/afl-batch48-exp161/.last_nudge"
RATE_LIMIT_S=60

INPUT=$(cat)
TOOL=$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")

if [ "$TOOL" != "Bash" ]; then
  echo '{"decision":"approve"}'
  exit 0
fi

DURATION_MS=$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('duration_ms',0))" 2>/dev/null || echo "0")

if [ "${DURATION_MS%.*}" -lt "$THRESHOLD_MS" ] 2>/dev/null; then
  echo '{"decision":"approve"}'
  exit 0
fi

NOW=$(date +%s)
LAST=0
if [ -f "$RATE_FILE" ]; then
  LAST=$(cat "$RATE_FILE")
fi

DIFF=$((NOW - LAST))
if [ "$DIFF" -lt "$RATE_LIMIT_S" ]; then
  echo '{"decision":"approve"}'
  exit 0
fi

echo "$NOW" > "$RATE_FILE"
cat << 'JSONEOF'
{"decision":"approve","message":"[SLOW COMMAND: exceeded 4s] When you have multiple independent slow commands (test suites, builds), split them into parallel processes in a single Bash call using & and wait, e.g.: python3 test_a.py & python3 test_b.py & wait. This reduces wall-clock time dramatically."}
JSONEOF

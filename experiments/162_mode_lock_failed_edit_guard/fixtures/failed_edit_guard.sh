#!/usr/bin/env bash
# PostToolUse hook: failed-edit re-read guardrail
# When an Edit/Write tool fails (tool_error), inject a message telling agent to re-read first
set -euo pipefail

INPUT=$(cat)
TOOL=$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('tool_name',''))" 2>/dev/null || echo "")
IS_ERROR=$(echo "$INPUT" | python3 -c "import json,sys; d=json.load(sys.stdin); print('true' if d.get('tool_error') or 'not found' in str(d.get('tool_result',{}).get('content','')).lower() or 'target text not found' in str(d.get('tool_result',{}).get('content','')).lower() else 'false')" 2>/dev/null || echo "false")

if [ "$TOOL" != "Edit" ] && [ "$TOOL" != "Write" ]; then
  echo '{"decision":"approve"}'
  exit 0
fi

if [ "$IS_ERROR" = "true" ]; then
  cat << 'JSONEOF'
{"decision":"approve","message":"[EDIT FAILED] The file content has changed since you last read it. Before retrying the edit, re-read the specific section of the file (using Read with line range) to get the current content, then construct your edit target from the fresh content."}
JSONEOF
else
  echo '{"decision":"approve"}'
fi

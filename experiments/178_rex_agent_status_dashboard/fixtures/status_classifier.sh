#!/usr/bin/env bash
# status_classifier.sh — Classify a Rex block's status
# Usage: status_classifier.sh <rex_socket> <session_id> <block_id>
# Output: One of: RUNNING | DONE | STUCK | NEEDS_INPUT | UNKNOWN

SOCKET="${1:-}"
SESSION="${2:-}"
BLOCK="${3:-}"

if [ -z "$SOCKET" ] || [ -z "$SESSION" ] || [ -z "$BLOCK" ]; then
  echo "UNKNOWN"
  exit 2
fi

# Step 1: Check if the block's process has exited
PROC=$(rex -S "$SOCKET" api call block.method -s "$SESSION" "{\"block_id\":\"$BLOCK\",\"method\":\"com.superlogical.terminal.process\"}" 2>/dev/null)
EXIT_CODE=$(echo "$PROC" | python3 -c "
import sys, json
try:
    d = json.load(sys.stdin)
    r = d.get('result', d)
    ec = r.get('exit_code')
    if ec is not None:
        print(ec)
    else:
        print('running')
except:
    print('error')
" 2>/dev/null)

if [ "$EXIT_CODE" != "running" ] && [ "$EXIT_CODE" != "error" ]; then
  echo "DONE"
  exit 0
fi

# Step 2: Capture terminal content and check for input prompts
CAPTURE=$(rex -S "$SOCKET" capture -b "$BLOCK" 2>/dev/null || echo "")

for pattern in "allow" "deny" "[y/n]" "[Y/N]" "approve" "Do you want" "Press enter" "waiting for input" "Overwrite?" "permission"; do
  if echo "$CAPTURE" | grep -qi "$pattern" 2>/dev/null; then
    echo "NEEDS_INPUT"
    exit 0
  fi
done

# Step 3: If still running and no prompt, it's RUNNING
echo "RUNNING"
exit 0

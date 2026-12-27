#!/usr/bin/env bash
# predispatch_gate.sh — Pre-dispatch feasibility check
# Blocks dispatch if the task requires modifying protected files
# Usage: predispatch_gate.sh <task_description_file> <protected_files_list>
# Exit 0 = DISPATCH (task is feasible without touching protected files)
# Exit 1 = BLOCK (task requires protected file edits, route to human)

TASK_FILE="${1:-}"
PROTECTED_LIST="${2:-}"

if [ -z "$TASK_FILE" ] || [ ! -f "$TASK_FILE" ]; then
  echo "GATE: ERROR — task file missing: $TASK_FILE"
  exit 2
fi
if [ -z "$PROTECTED_LIST" ] || [ ! -f "$PROTECTED_LIST" ]; then
  echo "GATE: ERROR — protected files list missing: $PROTECTED_LIST"
  exit 2
fi

TASK_TEXT=$(cat "$TASK_FILE")
BLOCKED_FILES=()

while IFS= read -r protected_file; do
  [ -z "$protected_file" ] && continue
  [[ "$protected_file" == \#* ]] && continue
  basename_pf=$(basename "$protected_file")
  dirname_pf=$(dirname "$protected_file")
  if echo "$TASK_TEXT" | grep -qiF "$basename_pf"; then
    BLOCKED_FILES+=("$protected_file")
  fi
  if echo "$TASK_TEXT" | grep -qiF "$protected_file"; then
    if [[ ! " ${BLOCKED_FILES[*]} " =~ " $protected_file " ]]; then
      BLOCKED_FILES+=("$protected_file")
    fi
  fi
done < "$PROTECTED_LIST"

if [ ${#BLOCKED_FILES[@]} -gt 0 ]; then
  echo "GATE: BLOCK — task references protected files:"
  for f in "${BLOCKED_FILES[@]}"; do
    echo "  - $f"
  done
  echo "ACTION: Route to human, do not dispatch agent."
  exit 1
fi

echo "GATE: DISPATCH — no protected files referenced in task."
exit 0

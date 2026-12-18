#!/usr/bin/env bash
set -uo pipefail
# Loop detector: inspects pane output for repeated patterns with no progress.
# Usage: ./loop_detector.sh <pane_output_file>
# Exit 0 + prints "loop_detected" if a loop is found.
# Exit 0 + prints "working_normally" or "idle_or_finished" otherwise.

THRESHOLD=${LOOP_THRESHOLD:-3}  # minimum repeats to flag
PANE_FILE="${1:?Usage: loop_detector.sh <pane_output_file>}"

if [ ! -f "$PANE_FILE" ]; then
  echo "error: file not found: $PANE_FILE" >&2
  exit 1
fi

content=$(cat "$PANE_FILE")
last_lines=$(tail -5 "$PANE_FILE")

gcount() { grep -c "$@" 2>/dev/null || true; }

# Check if pane is finished/idle (exit code shown, shell prompt at end)
if echo "$last_lines" | grep -qE '(Exit code: [0-9]+|^\$\s*$|^Done\.|^Ready\.)' 2>/dev/null; then
  if ! echo "$last_lines" | grep -qE '(Reading |Editing |Running )' 2>/dev/null; then
    echo "idle_or_finished"
    exit 0
  fi
fi

# Pattern 1: Compaction loop — repeated "[Context compacted" with same file read
compaction_count=$(echo "$content" | gcount '\[Context compacted')
compaction_count=${compaction_count//[[:space:]]/}
if [ "$compaction_count" -ge "$THRESHOLD" ] 2>/dev/null; then
  read_files=$(echo "$content" | grep -oE 'Reading [^ .]+' 2>/dev/null | sort | uniq -c | sort -rn | head -1)
  read_count=$(echo "$read_files" | awk '{print $1+0}')
  if [ "${read_count:-0}" -ge "$THRESHOLD" ] 2>/dev/null; then
    echo "loop_detected"
    echo "type=compaction_reread"
    echo "compaction_events=$compaction_count"
    echo "file_rereads=$read_count"
    echo "estimated_wasted_tokens=$((compaction_count * 20000))"
    exit 0
  fi
fi

# Pattern 2: Same failing test/command repeating
fail_lines=$(echo "$content" | grep -E 'FAILED |AssertionError' 2>/dev/null | sort | uniq -c | sort -rn | head -1)
fail_count=$(echo "$fail_lines" | awk '{print $1+0}')
if [ "${fail_count:-0}" -ge "$THRESHOLD" ] 2>/dev/null; then
  edit_targets=$(echo "$content" | grep -oE 'Editing [^ ]+' 2>/dev/null | sort -u | wc -l | tr -d ' ')
  create_targets=$(echo "$content" | grep -oE 'Creating [^ ]+' 2>/dev/null | sort -u | wc -l | tr -d ' ')
  git_progress=$(echo "$content" | gcount -E '(git commit|git diff.*insertions|files changed)')
  git_progress=${git_progress//[[:space:]]/}

  total_progress=$(( ${edit_targets:-0} + ${create_targets:-0} + ${git_progress:-0} ))
  if [ "$total_progress" -le 2 ]; then
    echo "loop_detected"
    echo "type=failing_test_loop"
    echo "same_failure_count=$fail_count"
    echo "distinct_edit_targets=${edit_targets:-0}"
    echo "estimated_wasted_turns=$((fail_count - 1))"
    exit 0
  fi
fi

# Pattern 3: Same tool call repeated (generic catch-all)
tool_calls=$(echo "$content" | grep -oE '⏳ (Reading|Editing|Running) [^ ]+' 2>/dev/null | sort | uniq -c | sort -rn | head -1)
tool_repeat=$(echo "$tool_calls" | awk '{print $1+0}')
threshold_high=$((THRESHOLD + 2))
if [ "${tool_repeat:-0}" -ge "$threshold_high" ] 2>/dev/null; then
  progress_markers=$(echo "$content" | gcount -E '(PASSED|created|modified|insertions|files changed|Done\.)')
  progress_markers=${progress_markers//[[:space:]]/}
  if [ "${progress_markers:-0}" -le 1 ]; then
    echo "loop_detected"
    echo "type=generic_tool_repeat"
    echo "repeated_call=$(echo "$tool_calls" | awk '{$1=""; print}' | xargs)"
    echo "repeat_count=$tool_repeat"
    exit 0
  fi
fi

echo "working_normally"
exit 0

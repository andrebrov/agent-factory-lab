#!/usr/bin/env bash
set -euo pipefail

# Experiment 143: Lean tool set for worker lanes
# Measures token usage with default vs lean (6-tool) Claude Code configuration
# on two seeded-bug fix tasks.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/results"
SAMPLE="$SCRIPT_DIR/../sample_codebase"
WORKSPACE_BASE="/tmp/agent-factory-lab"

mkdir -p "$RESULTS_DIR"

TASKS=("bug1_factorial:test_mathlib.py::test_factorial_basic:Fix the factorial function bug in mathlib.py so test_factorial_basic passes. The range in the for loop starts at 0 instead of 1." \
       "bug2_fibonacci:test_mathlib.py::test_fibonacci_base:Fix the fibonacci function bug in mathlib.py so test_fibonacci_base passes. fib(1) returns 0 instead of 1.")

ARMS=("default:" "lean6:--tools Read,Edit,Write,Bash,Grep,Glob")

call_count=0

for task_spec in "${TASKS[@]}"; do
  IFS=':' read -r task_id test_target prompt <<< "$task_spec"
  for arm_spec in "${ARMS[@]}"; do
    IFS=':' read -r arm_name tool_flag <<< "$arm_spec"
    for run_idx in 1 2; do
      ws="$WORKSPACE_BASE/exp143_run_${task_id}_${arm_name}_${run_idx}"
      rm -rf "$ws"
      mkdir -p "$ws"
      cp "$SAMPLE/mathlib.py" "$ws/"
      cp "$SAMPLE/test_mathlib.py" "$ws/"

      echo "=== Task=$task_id Arm=$arm_name Run=$run_idx ==="
      outfile="$RESULTS_DIR/${task_id}_${arm_name}_run${run_idx}.json"
      start_time=$(date +%s)

      cd "$ws"
      set +e
      if [ -n "$tool_flag" ]; then
        claude -p --output-format json $tool_flag --max-turns 5 \
          "$prompt Run pytest $test_target to verify." \
          > "$outfile" 2>"$RESULTS_DIR/${task_id}_${arm_name}_run${run_idx}.stderr"
      else
        claude -p --output-format json --max-turns 5 \
          "$prompt Run pytest $test_target to verify." \
          > "$outfile" 2>"$RESULTS_DIR/${task_id}_${arm_name}_run${run_idx}.stderr"
      fi
      exit_code=$?
      set -e
      end_time=$(date +%s)
      wall_time=$((end_time - start_time))
      call_count=$((call_count + 1))

      # Check if test passes
      cd "$ws"
      set +e
      python3 -m pytest "$test_target" -x -q 2>&1 > "$RESULTS_DIR/${task_id}_${arm_name}_run${run_idx}.pytest"
      test_pass=$?
      set -e

      echo "  exit=$exit_code test_pass=$test_pass wall=${wall_time}s call#=$call_count"
      echo "{\"task\":\"$task_id\",\"arm\":\"$arm_name\",\"run\":$run_idx,\"exit_code\":$exit_code,\"test_pass\":$test_pass,\"wall_time_s\":$wall_time}" \
        > "$RESULTS_DIR/${task_id}_${arm_name}_run${run_idx}.meta.json"
    done
  done
done

echo "Total Claude Code calls: $call_count"
echo "Results in $RESULTS_DIR"

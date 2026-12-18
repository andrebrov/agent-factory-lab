#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/results"
FIXTURES_DIR="$SCRIPT_DIR/fixtures"
WORKSPACE_BASE="/tmp/agent-factory-lab/exp149"

mkdir -p "$RESULTS_DIR"

SPEC=$(cat "$FIXTURES_DIR/spec.md")
call_count=0

# --- Baseline arm: single-pass Claude Code ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/baseline_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cd "$ws"
  git init -q && git commit --allow-empty -m "init" -q

  PROMPT="Read the following spec and implement text_utils.py exactly as described. Run the included test to verify.

$SPEC

Create text_utils.py with the three functions. Then create a simple test_text_utils.py with basic tests and run pytest to verify."

  echo "=== Baseline Run $run_idx ==="
  set +e
  claude -p --output-format json --dangerously-skip-permissions --max-turns 8 \
    "$PROMPT" \
    > "$RESULTS_DIR/baseline_r${run_idx}.json" 2>"$RESULTS_DIR/baseline_r${run_idx}.stderr"
  set -e
  call_count=$((call_count + 1))

  # Measure diff
  git add -A && git diff --cached --stat > "$RESULTS_DIR/baseline_r${run_idx}.diff_stat"
  git diff --cached > "$RESULTS_DIR/baseline_r${run_idx}.diff"
  wc -l < "$RESULTS_DIR/baseline_r${run_idx}.diff" > "$RESULTS_DIR/baseline_r${run_idx}.diff_lines"

  # Run hidden tests
  cp "$FIXTURES_DIR/test_text_utils_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_text_utils_hidden.py -v 2>&1 > "$RESULTS_DIR/baseline_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/baseline_r${run_idx}.hidden_exit"
  set -e
done

# --- Treatment arm: build + simplify + Codex review ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/treatment_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cd "$ws"
  git init -q && git commit --allow-empty -m "init" -q

  PROMPT="Read the following spec and implement text_utils.py exactly as described. Run the included test to verify.

$SPEC

Create text_utils.py with the three functions. Then create a simple test_text_utils.py with basic tests and run pytest to verify."

  echo "=== Treatment Build Run $run_idx ==="
  set +e
  claude -p --output-format json --dangerously-skip-permissions --max-turns 8 \
    "$PROMPT" \
    > "$RESULTS_DIR/treatment_build_r${run_idx}.json" 2>"$RESULTS_DIR/treatment_build_r${run_idx}.stderr"
  set -e
  call_count=$((call_count + 1))

  # Commit the build
  git add -A && git commit -m "initial build" -q

  # Measure pre-simplification diff
  git diff HEAD~1 --stat > "$RESULTS_DIR/treatment_presimplify_r${run_idx}.diff_stat"
  git diff HEAD~1 > "$RESULTS_DIR/treatment_presimplify_r${run_idx}.diff"
  wc -l < "$RESULTS_DIR/treatment_presimplify_r${run_idx}.diff" > "$RESULTS_DIR/treatment_presimplify_r${run_idx}.diff_lines"

  echo "=== Treatment Simplify Run $run_idx ==="
  set +e
  claude -p --output-format json --dangerously-skip-permissions --max-turns 5 \
    "Review the code in this repo. Is this as simple as it can be? Simplify without breaking behavior. Remove any over-engineering, unnecessary abstractions, or dead code. Keep all functionality intact." \
    > "$RESULTS_DIR/treatment_simplify_r${run_idx}.json" 2>"$RESULTS_DIR/treatment_simplify_r${run_idx}.stderr"
  set -e
  call_count=$((call_count + 1))

  # Measure post-simplification diff
  git add -A
  git diff --cached --stat > "$RESULTS_DIR/treatment_postsimplify_r${run_idx}.diff_stat" 2>/dev/null || true
  git diff --cached > "$RESULTS_DIR/treatment_postsimplify_r${run_idx}.diff" 2>/dev/null || true
  git diff HEAD --stat > "$RESULTS_DIR/treatment_total_r${run_idx}.diff_stat" 2>/dev/null || true
  wc -l < "$RESULTS_DIR/treatment_postsimplify_r${run_idx}.diff" > "$RESULTS_DIR/treatment_postsimplify_r${run_idx}.diff_lines" 2>/dev/null || echo "0"

  # Codex adversarial review
  DIFF_CONTENT=$(git diff HEAD~1 2>/dev/null | head -500)
  echo "=== Treatment Codex Review Run $run_idx ==="
  set +e
  codex exec "Adversarially question every design decision and edge case in this diff. List concrete bugs, bloat, or unhandled cases. Be specific — cite line numbers and explain each issue.

\`\`\`diff
$DIFF_CONTENT
\`\`\`" < /dev/null \
    > "$RESULTS_DIR/treatment_codex_review_r${run_idx}.txt" 2>"$RESULTS_DIR/treatment_codex_review_r${run_idx}.stderr"
  set -e
  call_count=$((call_count + 1))

  # Run hidden tests on treatment
  cp "$FIXTURES_DIR/test_text_utils_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_text_utils_hidden.py -v 2>&1 > "$RESULTS_DIR/treatment_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/treatment_r${run_idx}.hidden_exit"
  set -e
done

echo "Total model calls: $call_count (Claude Code + Codex)"
echo "Results in $RESULTS_DIR"

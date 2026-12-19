#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/results"
FIXTURES_DIR="$SCRIPT_DIR/fixtures"
WORKSPACE_BASE="/tmp/afl-exp-152-$$"

mkdir -p "$RESULTS_DIR"

SPEC=$(cat "$FIXTURES_DIR/shared/spec.md")
call_count=0

TASK_PROMPT="Read spec.md for the full specification, then implement models.py, store.py, and serializer.py as described. Run the included tests (python3 -m pytest test_basic.py -v) to verify your implementation passes."

# --- Bloated arm: Claude Code ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/bloated_cc_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cp "$FIXTURES_DIR/shared/spec.md" "$ws/"
  cp "$FIXTURES_DIR/shared/test_basic.py" "$ws/"
  cp "$FIXTURES_DIR/bloated/CLAUDE.md" "$ws/"
  cd "$ws"
  git init -q && git add -A && git commit -m "init" -q

  echo "=== Exp 152: Bloated + Claude Code Run $run_idx ==="
  set +e
  START_T=$(date +%s)
  claude -p --output-format json --dangerously-skip-permissions --max-turns 12 \
    "$TASK_PROMPT" \
    > "$RESULTS_DIR/bloated_cc_r${run_idx}.json" 2>"$RESULTS_DIR/bloated_cc_r${run_idx}.stderr"
  END_T=$(date +%s)
  set -e
  call_count=$((call_count + 1))
  echo $((END_T - START_T)) > "$RESULTS_DIR/bloated_cc_r${run_idx}.wall_time"

  # Run hidden tests
  cp "$FIXTURES_DIR/shared/test_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_hidden.py -v 2>&1 > "$RESULTS_DIR/bloated_cc_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/bloated_cc_r${run_idx}.hidden_exit"
  set -e
done

# --- Lean arm: Claude Code ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/lean_cc_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cp "$FIXTURES_DIR/shared/spec.md" "$ws/"
  cp "$FIXTURES_DIR/shared/test_basic.py" "$ws/"
  cp "$FIXTURES_DIR/lean/CLAUDE.md" "$ws/"
  mkdir -p "$ws/.skills"
  cp "$FIXTURES_DIR/lean/.skills/tdd_workflow.md" "$ws/.skills/"
  cd "$ws"
  git init -q && git add -A && git commit -m "init" -q

  echo "=== Exp 152: Lean + Claude Code Run $run_idx ==="
  set +e
  START_T=$(date +%s)
  claude -p --output-format json --dangerously-skip-permissions --max-turns 12 \
    "$TASK_PROMPT" \
    > "$RESULTS_DIR/lean_cc_r${run_idx}.json" 2>"$RESULTS_DIR/lean_cc_r${run_idx}.stderr"
  END_T=$(date +%s)
  set -e
  call_count=$((call_count + 1))
  echo $((END_T - START_T)) > "$RESULTS_DIR/lean_cc_r${run_idx}.wall_time"

  # Run hidden tests
  cp "$FIXTURES_DIR/shared/test_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_hidden.py -v 2>&1 > "$RESULTS_DIR/lean_cc_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/lean_cc_r${run_idx}.hidden_exit"
  set -e
done

# --- Bloated arm: Codex ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/bloated_codex_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cp "$FIXTURES_DIR/shared/spec.md" "$ws/"
  cp "$FIXTURES_DIR/shared/test_basic.py" "$ws/"
  cp "$FIXTURES_DIR/bloated/CLAUDE.md" "$ws/"
  cd "$ws"
  git init -q && git add -A && git commit -m "init" -q

  echo "=== Exp 152: Bloated + Codex Run $run_idx ==="
  set +e
  START_T=$(date +%s)
  codex exec --dangerously-auto-approve \
    "$TASK_PROMPT" \
    < /dev/null > "$RESULTS_DIR/bloated_codex_r${run_idx}.txt" 2>"$RESULTS_DIR/bloated_codex_r${run_idx}.stderr"
  END_T=$(date +%s)
  set -e
  call_count=$((call_count + 1))
  echo $((END_T - START_T)) > "$RESULTS_DIR/bloated_codex_r${run_idx}.wall_time"

  # Run hidden tests
  cp "$FIXTURES_DIR/shared/test_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_hidden.py -v 2>&1 > "$RESULTS_DIR/bloated_codex_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/bloated_codex_r${run_idx}.hidden_exit"
  set -e
done

# --- Lean arm: Codex ---
for run_idx in 1 2; do
  ws="$WORKSPACE_BASE/lean_codex_r${run_idx}"
  rm -rf "$ws" && mkdir -p "$ws"
  cp "$FIXTURES_DIR/shared/spec.md" "$ws/"
  cp "$FIXTURES_DIR/shared/test_basic.py" "$ws/"
  cp "$FIXTURES_DIR/lean/CLAUDE.md" "$ws/"
  mkdir -p "$ws/.skills"
  cp "$FIXTURES_DIR/lean/.skills/tdd_workflow.md" "$ws/.skills/"
  cd "$ws"
  git init -q && git add -A && git commit -m "init" -q

  echo "=== Exp 152: Lean + Codex Run $run_idx ==="
  set +e
  START_T=$(date +%s)
  codex exec --dangerously-auto-approve \
    "$TASK_PROMPT" \
    < /dev/null > "$RESULTS_DIR/lean_codex_r${run_idx}.txt" 2>"$RESULTS_DIR/lean_codex_r${run_idx}.stderr"
  END_T=$(date +%s)
  set -e
  call_count=$((call_count + 1))
  echo $((END_T - START_T)) > "$RESULTS_DIR/lean_codex_r${run_idx}.wall_time"

  # Run hidden tests
  cp "$FIXTURES_DIR/shared/test_hidden.py" "$ws/"
  set +e
  python3 -m pytest test_hidden.py -v 2>&1 > "$RESULTS_DIR/lean_codex_r${run_idx}.hidden_tests"
  echo $? > "$RESULTS_DIR/lean_codex_r${run_idx}.hidden_exit"
  set -e
done

echo "Exp 152 total model calls: $call_count"
echo "Cleaning up workspaces..."
rm -rf "$WORKSPACE_BASE"
echo "Done."

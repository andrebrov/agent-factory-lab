#!/usr/bin/env bash
# Experiment 167: Safe Self-Renaming Panes — Deterministic Guard Suite
# Uses isolated throwaway tmux socket. NEVER touches live Rex/herdr/tmux sessions.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FIXTURE_DIR="$SCRIPT_DIR/fixtures"
RESULTS_DIR="$SCRIPT_DIR/results"
GUARD="$FIXTURE_DIR/safe_rename_pane.sh"
SOCKET="lab-batch50-exp167"

chmod +x "$GUARD"

mkdir -p "$RESULTS_DIR"
RESULTS_FILE="$RESULTS_DIR/deterministic_guard_suite.json"

pass=0
fail=0
results=()
# Arithmetic workaround for set -e (0++ returns 1 exit code)
inc_pass() { pass=$((pass + 1)); }
inc_fail() { fail=$((fail + 1)); }

cleanup() {
  tmux -L "$SOCKET" kill-server 2>/dev/null || true
}
trap cleanup EXIT

# Start isolated tmux server with auto-rename disabled
tmux -L "$SOCKET" new-session -d -s test -x 120 -y 30
sleep 0.3
tmux -L "$SOCKET" set-option -g allow-rename off 2>/dev/null || true
tmux -L "$SOCKET" set-option -g automatic-rename off 2>/dev/null || true
tmux -L "$SOCKET" set-window-option -g allow-rename off 2>/dev/null || true

# Get the pane ID
PANE_ID=$(tmux -L "$SOCKET" display-message -p '#{pane_id}')

run_test() {
  local name="$1" expected="$2" setup_cmd="$3" test_cmd="$4"
  local actual=""

  eval "$setup_cmd" 2>/dev/null || true
  sleep 0.3
  # Verify the setup took effect
  local cur_title=$(tmux -L "$SOCKET" display-message -t "$PANE_ID" -p '#{pane_title}' 2>/dev/null || echo "?")
  actual=$(eval "$test_cmd" 2>&1) || true

  if echo "$actual" | grep -qF "$expected"; then
    echo "  PASS: $name"
    results+=("{\"test\": \"$name\", \"expected\": \"$expected\", \"actual\": $(echo "$actual" | head -1 | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read().strip()))'), \"pass\": true}")
    inc_pass
  else
    echo "  FAIL: $name (expected '$expected', got '$(echo "$actual" | head -1)')"
    results+=("{\"test\": \"$name\", \"expected\": \"$expected\", \"actual\": $(echo "$actual" | head -1 | python3 -c 'import sys,json; print(json.dumps(sys.stdin.read().strip()))'), \"pass\": false}")
    inc_fail
  fi
}

echo "=== Experiment 167: Deterministic Guard Suite ==="
echo "Socket: $SOCKET (isolated, throwaway)"
echo "Pane: $PANE_ID"
echo ""

# (a) Default 'claude' title -> renames to <repo>-<task>
echo "Test (a): Default 'claude' title -> renames"
run_test "default_claude_renames" "RENAMED" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'claude'" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-fix-auth' --socket $SOCKET"

# (b) Default 'codex'/'zsh' title -> renames
echo "Test (b): Default 'codex' title -> renames"
run_test "default_codex_renames" "RENAMED" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'codex'" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-add-tests' --socket $SOCKET"

echo "Test (b2): Default 'zsh' title -> renames"
run_test "default_zsh_renames" "RENAMED" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'zsh'" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-lint-fix' --socket $SOCKET"

# (c) Human custom title -> preserved unchanged
echo "Test (c): Human custom title 'payments-debug' -> preserved"
run_test "human_custom_preserved" "SKIP: human custom title" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'payments-debug'" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-task' --socket $SOCKET"

echo "Test (c2): Human custom title 'api-migration-v3' -> preserved"
run_test "human_custom_preserved_2" "SKIP: human custom title" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'api-migration-v3'" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-task' --socket $SOCKET"

# (d) Subagent env -> skipped
echo "Test (d): CLAUDE_SUBAGENT=1 -> skipped"
run_test "subagent_skipped" "SKIP: subagent detected" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'claude'" \
  "CLAUDE_SUBAGENT=1 TMUX_PANE=$PANE_ID $GUARD 'myrepo-task' --socket $SOCKET"

echo "Test (d2): AGENT_DEPTH=2 -> skipped"
run_test "agent_depth_skipped" "SKIP: subagent detected" \
  "tmux -L $SOCKET select-pane -t $PANE_ID -T 'codex'" \
  "AGENT_DEPTH=2 TMUX_PANE=$PANE_ID $GUARD 'myrepo-task' --socket $SOCKET"

# (e) Unfocused target pane -> renames only its own pane ID
echo "Test (e): Renames only target pane, not focused pane"
# Create a second pane
tmux -L "$SOCKET" split-window -t test 2>/dev/null || true
sleep 0.2
PANE2=$(tmux -L "$SOCKET" list-panes -t test -F '#{pane_id}' | tail -1)
tmux -L "$SOCKET" select-pane -t "$PANE_ID" -T 'claude'
tmux -L "$SOCKET" select-pane -t "$PANE2" -T 'human-work'
# Focus pane2, rename pane1
tmux -L "$SOCKET" select-pane -t "$PANE2"
sleep 0.1
TMUX_PANE="$PANE_ID" "$GUARD" 'myrepo-refactor' --socket "$SOCKET" > /dev/null 2>&1 || true
sleep 0.1
TITLE1=$(tmux -L "$SOCKET" display-message -t "$PANE_ID" -p '#{pane_title}')
TITLE2=$(tmux -L "$SOCKET" display-message -t "$PANE2" -p '#{pane_title}')
if [[ "$TITLE1" == "myrepo-refactor" ]] && [[ "$TITLE2" == "human-work" ]]; then
  echo "  PASS: unfocused_rename_isolation (target='$TITLE1', focused='$TITLE2')"
  results+=("{\"test\": \"unfocused_rename_isolation\", \"expected\": \"target=myrepo-refactor, focused=human-work\", \"actual\": \"target=$TITLE1, focused=$TITLE2\", \"pass\": true}")
  inc_pass
else
  echo "  FAIL: unfocused_rename_isolation (target='$TITLE1', focused='$TITLE2')"
  results+=("{\"test\": \"unfocused_rename_isolation\", \"expected\": \"target=myrepo-refactor, focused=human-work\", \"actual\": \"target=$TITLE1, focused=$TITLE2\", \"pass\": false}")
  inc_fail
fi

# (f) Idempotent repeat call
echo "Test (f): Idempotent repeat call"
tmux -L "$SOCKET" select-pane -t "$PANE_ID" -T 'myrepo-refactor'
run_test "idempotent_repeat" "SKIP: already titled" \
  ":" \
  "TMUX_PANE=$PANE_ID $GUARD 'myrepo-refactor' --socket $SOCKET"

echo ""
echo "=== Results: $pass passed, $fail failed out of $((pass + fail)) tests ==="

# Write results JSON
cat > "$RESULTS_FILE" << ENDJSON
{
  "experiment": 167,
  "part": "deterministic_guard_suite",
  "model_calls": 0,
  "tests_total": $((pass + fail)),
  "tests_passed": $pass,
  "tests_failed": $fail,
  "results": [
    $(IFS=,; echo "${results[*]}")
  ]
}
ENDJSON

echo "Results written to $RESULTS_FILE"

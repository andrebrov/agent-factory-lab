#!/usr/bin/env bash
# Experiment 169: Cross-Harness Handoff — Deterministic Wire-Token Measurement
# Plus fixture repo generation and compact search demo
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
RESULTS_DIR="$SCRIPT_DIR/results"
FIXTURE_DIR="$SCRIPT_DIR/fixtures"
mkdir -p "$RESULTS_DIR"

REPO_DIR=$(mktemp -d /tmp/lab-batch50-exp169-repo-XXXXXX)
trap "rm -rf $REPO_DIR" EXIT

echo "=== Experiment 169: Wire-Token Measurement (Deterministic) ==="
echo "Fixture repo: $REPO_DIR"
echo ""

# Generate fixture repo
chmod +x "$FIXTURE_DIR/generate_fixture_repo.sh"
chmod +x "$FIXTURE_DIR/compact_search.sh"
"$FIXTURE_DIR/generate_fixture_repo.sh" "$REPO_DIR"

echo ""
echo "--- Measuring verbose vs compact search output ---"

cd "$REPO_DIR"

# Verbose grep output (simulating standard agent search)
VERBOSE_OUT=$(grep -rn --include='*.py' --include='*.ts' "def \|function \|class \|export " . 2>/dev/null || true)
VERBOSE_BYTES=$(echo "$VERBOSE_OUT" | wc -c | tr -d ' ')
VERBOSE_LINES=$(echo "$VERBOSE_OUT" | wc -l | tr -d ' ')

# Compact search output
COMPACT_OUT=$("$FIXTURE_DIR/compact_search.sh" "def \|function \|class \|export " "$REPO_DIR" 2>/dev/null || true)
COMPACT_BYTES=$(echo "$COMPACT_OUT" | wc -c | tr -d ' ')
COMPACT_LINES=$(echo "$COMPACT_OUT" | wc -l | tr -d ' ')

# Measure handoff file size
HANDOFF_BYTES=$(wc -c < "$FIXTURE_DIR/sample_handoff.md" | tr -d ' ')
HANDOFF_LINES=$(wc -l < "$FIXTURE_DIR/sample_handoff.md" | tr -d ' ')

# Approximate token counts (1 token ≈ 4 bytes for English/code)
VERBOSE_TOKENS=$((VERBOSE_BYTES / 4))
COMPACT_TOKENS=$((COMPACT_BYTES / 4))
HANDOFF_TOKENS=$((HANDOFF_BYTES / 4))

if [[ $VERBOSE_TOKENS -gt 0 ]]; then
  REDUCTION_PCT=$(( (VERBOSE_TOKENS - COMPACT_TOKENS) * 100 / VERBOSE_TOKENS ))
else
  REDUCTION_PCT=0
fi

echo ""
echo "=== Wire-Token Comparison ==="
echo "Verbose grep:   ${VERBOSE_LINES} lines, ${VERBOSE_BYTES} bytes, ~${VERBOSE_TOKENS} tokens"
echo "Compact search: ${COMPACT_LINES} lines, ${COMPACT_BYTES} bytes, ~${COMPACT_TOKENS} tokens"
echo "Handoff file:   ${HANDOFF_LINES} lines, ${HANDOFF_BYTES} bytes, ~${HANDOFF_TOKENS} tokens"
echo "Wire reduction: ${REDUCTION_PCT}%"
echo ""

# Simulate cold-start exploration turns vs handoff-guided turns
echo "--- Simulated Exploration Turns ---"
# Cold start: agent would need ~5-8 search queries to understand the repo
# (find files, grep for key functions, read config, understand test layout)
COLD_SEARCHES=7
COLD_SEARCH_TOKENS=$((COLD_SEARCHES * VERBOSE_TOKENS))

# Handoff-guided: agent reads handoff (1 turn) + 1-2 targeted searches
WARM_SEARCHES=2
WARM_SEARCH_TOKENS=$((HANDOFF_TOKENS + WARM_SEARCHES * COMPACT_TOKENS))

TURN_REDUCTION=0
if [[ $COLD_SEARCHES -gt 0 ]]; then
  TURN_REDUCTION=$(( (COLD_SEARCHES - (WARM_SEARCHES + 1)) * 100 / COLD_SEARCHES ))
fi
TOKEN_REDUCTION=0
if [[ $COLD_SEARCH_TOKENS -gt 0 ]]; then
  TOKEN_REDUCTION=$(( (COLD_SEARCH_TOKENS - WARM_SEARCH_TOKENS) * 100 / COLD_SEARCH_TOKENS ))
fi

echo "Cold start:   ~${COLD_SEARCHES} search turns, ~${COLD_SEARCH_TOKENS} search tokens"
echo "With handoff: ~$((WARM_SEARCHES + 1)) turns (1 read + ${WARM_SEARCHES} targeted), ~${WARM_SEARCH_TOKENS} tokens"
echo "Turn reduction: ${TURN_REDUCTION}%"
echo "Token reduction: ${TOKEN_REDUCTION}%"

# Measure JSON vs compact for a typical tool output
JSON_OUT=$(cd "$REPO_DIR" && python3 -c "
import json, os
results = []
for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d != '.git']
    for f in files:
        if f.endswith(('.py','.ts')):
            path = os.path.join(root, f)
            with open(path) as fh:
                for i, line in enumerate(fh, 1):
                    if any(kw in line for kw in ['def ', 'function ', 'class ', 'export ']):
                        results.append({'file': path, 'line': i, 'content': line.strip()})
print(json.dumps(results, indent=2))
")
JSON_BYTES=$(echo "$JSON_OUT" | wc -c | tr -d ' ')
JSON_TOKENS=$((JSON_BYTES / 4))

echo ""
echo "--- JSON vs Compact Tool Output ---"
echo "JSON output: ${JSON_BYTES} bytes, ~${JSON_TOKENS} tokens"
echo "Compact output: ${COMPACT_BYTES} bytes, ~${COMPACT_TOKENS} tokens"
JSON_VS_COMPACT=0
if [[ $JSON_TOKENS -gt 0 ]]; then
  JSON_VS_COMPACT=$(( (JSON_TOKENS - COMPACT_TOKENS) * 100 / JSON_TOKENS ))
fi
echo "JSON->Compact reduction: ${JSON_VS_COMPACT}%"

# Write results
cat > "$RESULTS_DIR/wire_token_measurement.json" << ENDJSON
{
  "experiment": 169,
  "part": "wire_token_measurement",
  "model_calls": 0,
  "fixture_repo": {
    "total_files": $(find "$REPO_DIR" -name '*.py' -o -name '*.ts' -o -name '*.json' -o -name '*.toml' -o -name '*.md' | grep -v '.git' | wc -l | tr -d ' '),
    "code_files": $(find "$REPO_DIR" -name '*.py' -o -name '*.ts' | grep -v '.git' | wc -l | tr -d ' ')
  },
  "verbose_search": {
    "lines": $VERBOSE_LINES,
    "bytes": $VERBOSE_BYTES,
    "approx_tokens": $VERBOSE_TOKENS
  },
  "compact_search": {
    "lines": $COMPACT_LINES,
    "bytes": $COMPACT_BYTES,
    "approx_tokens": $COMPACT_TOKENS
  },
  "handoff_file": {
    "lines": $HANDOFF_LINES,
    "bytes": $HANDOFF_BYTES,
    "approx_tokens": $HANDOFF_TOKENS
  },
  "wire_reduction_pct": $REDUCTION_PCT,
  "json_tool_output": {
    "bytes": $JSON_BYTES,
    "approx_tokens": $JSON_TOKENS
  },
  "json_vs_compact_reduction_pct": $JSON_VS_COMPACT,
  "simulated_exploration": {
    "cold_start_searches": $COLD_SEARCHES,
    "cold_start_tokens": $COLD_SEARCH_TOKENS,
    "handoff_guided_turns": $((WARM_SEARCHES + 1)),
    "handoff_guided_tokens": $WARM_SEARCH_TOKENS,
    "turn_reduction_pct": $TURN_REDUCTION,
    "token_reduction_pct": $TOKEN_REDUCTION
  }
}
ENDJSON

echo ""
echo "Results written to $RESULTS_DIR/wire_token_measurement.json"

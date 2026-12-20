#!/usr/bin/env bash
set -euo pipefail
# Experiment 155 Part A: Deterministic novelty-window evaluation
# 0 model calls — evaluates monitor against pre-declared JSONL corpus.
cd "$(dirname "$0")"

echo "=== Experiment 155 Part A: Novelty-Window Monitor Evaluation ==="
echo "Running novelty monitor on 6 pre-declared traces..."
echo ""

python3 novelty_monitor.py --batch fixtures/ --json > results/part_a_raw.json

echo "Part A raw results saved to results/part_a_raw.json"
echo ""
python3 novelty_monitor.py --batch fixtures/
echo ""
echo "=== Part A Complete ==="

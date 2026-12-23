#!/usr/bin/env bash
set -euo pipefail
# Experiment 164: Warm Thread Reuse vs Fresh Reset vs Forced Compaction
# 9 model calls: 3 tasks × 3 arms (Warm Reuse, Fresh Reset, Compaction)
echo "Experiment 164: 9 total Claude Code calls (Sonnet 5.5)"
echo "See fixtures/ for mathlib.py, test_mathlib.py"
echo "See results.json for compiled results from all 9 runs"

#!/usr/bin/env bash
set -euo pipefail
# Experiment 174: Pre-Compaction Handover Gate
# Part A: Deterministic gate tests (0 model calls)
# Part B: Real Claude Code constraint retention test (3 model calls)
echo "=== Experiment 174 ==="
echo "Part A: Run fixtures/handover_gate.sh against 4 test cases."
echo "Part B: Requires Claude Code. Compare constraint retention"
echo "        with vs without handover file after simulated compaction."
echo "See results.json for complete outcomes."

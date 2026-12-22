#!/usr/bin/env bash
set -euo pipefail
# Experiment 162: Mid-Run Mode-Lock & Failed-Edit Re-Read Guardrail
# Part A: 0 model calls (cache audit of existing session JSONLs)
# Part B: 5 model calls (3 baseline + 2 guard runs)
echo "Experiment 162: 0 + 5 = 5 total model calls"
echo "Part A: Parse session JSONL for per-turn cache stability"
echo "Part B: Compare baseline vs PostToolUse failed-edit guardrail"

#!/usr/bin/env bash
set -euo pipefail
# Experiment 175: Cross-Family Review (Claude Code + Codex) + Deterministic Script
# Part A: Deterministic edge-case checker (0 model calls)
# Part B: Real Claude Code + Codex reviews (7 model calls total)
echo "=== Experiment 175 ==="
echo "Part A: Run fixtures/edge_case_checker.sh against 4 fixture diffs."
echo "Part B: Requires Claude Code + Codex CLI."
echo "  Claude Code reviews all 4 diffs, Codex reviews diffs 1 and 3."
echo "See results.json for complete bug detection matrix."

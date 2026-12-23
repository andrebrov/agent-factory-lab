#!/usr/bin/env bash
set -euo pipefail
# Experiment 166: Silent Handoff Stall Watchdog & Git Worktree Hygiene Gate
# 0 model calls — fully deterministic
echo "Experiment 166: 0 model calls (deterministic harness)"
echo "Part A: Handoff Watchdog + Poll Deduplication (6 scenarios)"
echo "Part B: Worktree Hygiene Gate (8 tests, 4 synthetic worktrees)"
echo "See results.json for compiled results"

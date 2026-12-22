#!/usr/bin/env bash
set -euo pipefail
# Experiment 163: Git Worktree Isolation Pre-Flight & Path-Leak Guard
# 8 deterministic tests (0 model calls) + 2 real Claude Code verification runs
echo "Experiment 163: 0 + 2 = 2 total model calls"
echo "Deterministic suite: 8 tests (4 leak + 4 legitimate)"
echo "Real CC verification: 1 baseline (no guard) + 1 with guard"

#!/usr/bin/env bash
set -euo pipefail
# Experiment 165: Root-Model Cache Stickiness + Sidecar Outside-Model Critic
# 4 real model calls: 2 CC calls for Arm A (1 success + 1 timeout), 2 CC calls for Arm B
echo "Experiment 165: 4 total Claude Code calls (Sonnet 5.5 + Opus 4.6 attempt)"
echo "See fixtures/ for taskqueue.py with planted bugs"
echo "See results.json for compiled results"

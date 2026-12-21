#!/usr/bin/env bash
set -euo pipefail
# Experiment 160: Compaction-Loop Governor & Prompt-Cache Pause Audit
# Part A: 0 model calls (deterministic governor on 10 synthetic traces)
# Part B: 2 model calls (throwaway Claude Code sessions for cache audit)
echo "Experiment 160: 0 + 2 = 2 total model calls"
echo "Run governor.py on traces/ for Part A; cache_auditor.py on session JSON for Part B"

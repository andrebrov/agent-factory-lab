#!/usr/bin/env bash
set -euo pipefail
# Experiment 161: Runtime Slow-Command Nudge Hook vs Static Prompt Instruction
# 6 model calls: 2 tasks × 3 arms (Baseline, Static CLAUDE.md, PostToolUse hook)
echo "Experiment 161: 6 total Claude Code calls"
echo "See fixtures/ for slow_hook.sh, CLAUDE_static.md, settings files"
echo "See results.json for compiled results from all 6 runs"

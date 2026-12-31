#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 185: Usage-Limit Handoff (Claude Code → Codex) ==="
echo "Step 1: Claude Code generates handoff file (1 call)."
echo "Step 2: Codex continues from raw task (1 call)."
echo "See results.json for complete outcomes."

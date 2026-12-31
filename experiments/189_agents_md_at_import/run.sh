#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 189: AGENTS.md Rules via @-Import ==="
echo "2 Claude Code calls. Canary rule only in AGENTS.md."
echo "Arm A: CLAUDE.md without @import. Arm B: CLAUDE.md with @AGENTS.md."
echo "See results.json for complete outcomes."

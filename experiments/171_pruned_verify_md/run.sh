#!/usr/bin/env bash
set -euo pipefail
# Experiment 171: Pruned verify.md vs Bloated CLAUDE.md
# Arm A: ~464-line bloated CLAUDE.md
# Arm B: 4-line CLAUDE.md + 19-line verify.md

echo "=== Experiment 171 ==="
echo "Requires manual setup of arm_a and arm_b workspaces under /tmp/lab-batch51-exp171/"
echo "See experiment.json for design and fixtures/ for the toy repo."
echo "Run Claude Code in each arm directory and compare results."

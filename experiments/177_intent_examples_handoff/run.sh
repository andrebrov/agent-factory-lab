#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 177: Intent + Examples Handoff vs Bare Task ==="
echo "Arm A: Short teammate-style request (1 Claude Code call)."
echo "Arm B: Same + intent paragraph + 2 worked examples (1 Claude Code call)."
echo "Both arms work on a planted repo with 3 hidden edge cases."
echo "See results.json for complete comparison."

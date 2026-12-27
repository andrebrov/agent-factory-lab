#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 176: Pre-Dispatch Feasibility Check + Waiting-For Detector ==="
echo "Part A: Run fixtures/predispatch_gate.sh against task files + protected list."
echo "Part B: Run fixtures/waiting_for_detector.sh against 4 status file cases."
echo "Arm A real agent: 1 Claude Code call on the planted protected-test task."
echo "See results.json for complete outcomes."

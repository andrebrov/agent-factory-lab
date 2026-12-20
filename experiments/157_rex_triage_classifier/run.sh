#!/usr/bin/env bash
set -euo pipefail
# Experiment 157: Rex Session Triage Classifier
# 0 model calls — creates throwaway Rex sessions, classifies them, cleans up.
cd "$(dirname "$0")"

echo "=== Experiment 157: Rex Triage Classifier ==="
echo "SAFETY: Only targets sessions with prefix 'lab-exp157'"
echo ""

# This script is a record of the procedure.
# The actual experiment was run interactively with the following steps:
# 1. Created 5 throwaway Rex sessions (lab-exp157-{needs-you,failed,working,done,snoozed})
# 2. Created 5 throwaway git repos in /tmp/afl-exp-157/
# 3. Sent simulated terminal output to each session
# 4. Ran triage_classifier.py with --prefix lab-exp157
# 5. Verified 5/5 classification accuracy
# 6. Killed all 5 lab-exp157-* sessions
# 7. Removed /tmp/afl-exp-157
# See results.json for full results.

echo "To re-run: follow the steps in experiment.json and results.json"
echo "=== Done ==="

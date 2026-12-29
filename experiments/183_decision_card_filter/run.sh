#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 183: Decision-Card Escalation Filter ==="
echo "0 model calls. 12 labelled messages, decision filter + card validator."
echo "Run: python3 fixtures/decision_filter.py fixtures/test_messages.jsonl"
echo "See results.json for precision, recall, pings saved, card validation."

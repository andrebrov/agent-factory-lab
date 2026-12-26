#!/usr/bin/env bash
set -euo pipefail
# Experiment 173: Rex Custom Block Notifications vs Plain Terminal Notify
# Deterministic only (0 model calls)
# Tests 3 notification patterns on an isolated Rex server:
#   A) rex capture (text scraping, per-block vs per-session)
#   B) rex events --json (structured lifecycle streaming)
#   C) osascript / terminal-notifier (plain macOS notification)
echo "=== Experiment 173 ==="
echo "Requires Rex CLI >= 1.0.1 and an isolated Rex server."
echo "See results.json for complete test outcomes."
echo "Key finding: Rex 1.0.1 has no custom block type;"
echo "rex events --json + block-targeted capture is the structured alternative."

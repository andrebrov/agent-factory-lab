#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 187: Rex Remote Control Audit ==="
echo "0 model calls. Read-only inspection of Rex server config."
echo "Checks: listeners, pairing, Tailscale, anonymous, write API, clients."
echo "See results.json for full audit and proposed allowlist."

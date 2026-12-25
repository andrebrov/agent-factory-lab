#!/usr/bin/env bash
set -euo pipefail
# Experiment 170: Stdio Meta-Tool MCP Proxy (mcp-slim) vs Direct 50-Tool MCP Server
# Part A: deterministic schema measurement + routing tests
# Part B: real Claude Code calls comparing direct vs proxy MCP

SCRATCH="/tmp/lab-batch51-exp170"
mkdir -p "$SCRATCH/workspace"
EXPDIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Part A: Deterministic schema + routing ==="
python3 "$EXPDIR/fixtures/generate_50_tools.py" "$SCRATCH"

echo ""
echo "=== Part B: Real agent calls ==="
echo "See results/ for arm_a_no_mcp.json, arm_b_mcp50.json, arm_c_proxy.json"
echo "Run manually — requires Claude Code CLI and MCP server configs"

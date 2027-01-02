#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 195: Copy-on-Write Workspace Forks ==="
echo "0 model calls. 3 strategies × 4 forks on a Node.js repo."
echo "A: git worktree + npm install"
echo "B: git worktree + cp -cR node_modules (APFS clone)"
echo "C: full cp -R"
echo "See results.json for timing, disk, test, and .env leak results."

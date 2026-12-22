#!/usr/bin/env bash
set -euo pipefail
export WORKTREE_ROOT="${WORKTREE_ROOT:-$(git rev-parse --show-toplevel 2>/dev/null || echo '')}"
export MAIN_ROOT="${MAIN_ROOT:-}"
exec python3 /tmp/afl-batch48-exp163/worktree_guard.py

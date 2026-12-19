#!/usr/bin/env bash
# Stop hook that exits 2 with stderr feedback — Claude Code should loop back and fix.
cd "$(git rev-parse --show-toplevel)" || exit 1
output=$(python3 -m pytest tests/ -v --tb=short 2>&1)
exit_code=$?
if [ $exit_code -ne 0 ]; then
    echo "$output" >&2
    echo "STOP HOOK: Tests are failing. Please fix the failing tests before finishing." >&2
    exit 2
fi
exit 0

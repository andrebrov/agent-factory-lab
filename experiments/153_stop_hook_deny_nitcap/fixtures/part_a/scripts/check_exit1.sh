#!/usr/bin/env bash
# Stop hook that exits 1 on failure — Claude Code should just stop.
cd "$(git rev-parse --show-toplevel)" || exit 1
python3 -m pytest tests/ -v --tb=short 2>&1
exit_code=$?
if [ $exit_code -ne 0 ]; then
    exit 1
fi
exit 0

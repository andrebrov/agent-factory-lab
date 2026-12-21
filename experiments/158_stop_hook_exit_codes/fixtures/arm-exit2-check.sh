#!/usr/bin/env bash
cd "$(dirname "$0")"
output=$(python3 test_search.py 2>&1)
status=$?
if [ $status -ne 0 ]; then
  echo "$output" >&2
  exit 2
fi
exit 0

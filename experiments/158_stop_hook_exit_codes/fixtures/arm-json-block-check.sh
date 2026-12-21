#!/usr/bin/env bash
cd "$(dirname "$0")"
output=$(python3 test_search.py 2>&1)
status=$?
if [ $status -ne 0 ]; then
  echo "{\"decision\":\"block\",\"reason\":\"Tests failed: $output\"}"
  exit 0
fi
echo "{\"decision\":\"continue\",\"reason\":\"All tests pass\"}"
exit 0

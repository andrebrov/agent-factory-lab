#!/usr/bin/env bash
cd "$(dirname "$0")"
# Deliberate syntax error:
if [[ ; then
  echo "this will never run"
fi

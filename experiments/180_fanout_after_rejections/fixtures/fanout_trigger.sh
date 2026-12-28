#!/usr/bin/env bash
# fanout_trigger.sh — Trigger fan-out after N consecutive rejections
# Usage: fanout_trigger.sh <state_dir> <event> [--threshold N] [--max-helpers N] [--is-helper]
#
# Events: "rejection", "approval", "query"
# State: state_dir/consecutive_rejections (counter), state_dir/fanout_fired (lock)
#
# Output:
#   CONTINUE    — no fan-out needed
#   FANOUT:N    — spawn N helpers (capped at max)
#   ALREADY_FIRED — fan-out already triggered for this sequence
#   BLOCKED     — this is a helper; recursive fan-out not allowed
#   STATUS:N    — query mode: report current consecutive count

STATE_DIR="${1:-}"
EVENT="${2:-}"
THRESHOLD=2
MAX_HELPERS=3
IS_HELPER=false

shift 2 2>/dev/null || true
while [ $# -gt 0 ]; do
  case "$1" in
    --threshold) THRESHOLD="$2"; shift 2 ;;
    --max-helpers) MAX_HELPERS="$2"; shift 2 ;;
    --is-helper) IS_HELPER=true; shift ;;
    *) shift ;;
  esac
done

if [ -z "$STATE_DIR" ] || [ -z "$EVENT" ]; then
  echo "ERROR: usage: fanout_trigger.sh <state_dir> <event> [options]"
  exit 2
fi

mkdir -p "$STATE_DIR"
COUNTER_FILE="$STATE_DIR/consecutive_rejections"
LOCK_FILE="$STATE_DIR/fanout_fired"

[ -f "$COUNTER_FILE" ] || echo "0" > "$COUNTER_FILE"
COUNT=$(cat "$COUNTER_FILE")

case "$EVENT" in
  query)
    echo "STATUS:$COUNT"
    exit 0
    ;;
  approval)
    echo "0" > "$COUNTER_FILE"
    rm -f "$LOCK_FILE"
    echo "CONTINUE"
    exit 0
    ;;
  rejection)
    if [ "$IS_HELPER" = "true" ]; then
      echo "BLOCKED"
      exit 0
    fi
    COUNT=$((COUNT + 1))
    echo "$COUNT" > "$COUNTER_FILE"
    if [ "$COUNT" -ge "$THRESHOLD" ]; then
      if [ -f "$LOCK_FILE" ]; then
        echo "ALREADY_FIRED"
        exit 0
      fi
      HELPERS=$MAX_HELPERS
      touch "$LOCK_FILE"
      echo "FANOUT:$HELPERS"
      exit 0
    fi
    echo "CONTINUE"
    exit 0
    ;;
  *)
    echo "ERROR: unknown event '$EVENT'"
    exit 2
    ;;
esac

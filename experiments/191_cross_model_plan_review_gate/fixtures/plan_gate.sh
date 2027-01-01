#!/usr/bin/env bash
# plan_gate.sh — Gate that blocks plan execution until review says SHIP for the exact plan.
# Usage: plan_gate.sh <plan_file> <review_file>
# Exit 0 = PASS (review says SHIP for this exact plan version)
# Exit 1 = BLOCK (no review, REVISE, or hash mismatch)
#
# Review file format:
#   VERDICT: SHIP|REVISE
#   PLAN_HASH: <sha256 of the plan file at time of review>
#   COMMENTS: <free text>

PLAN_FILE="${1:-}"
REVIEW_FILE="${2:-}"

if [ -z "$PLAN_FILE" ] || [ ! -f "$PLAN_FILE" ]; then
  echo "GATE: BLOCK — plan file missing: $PLAN_FILE"; exit 1
fi
if [ -z "$REVIEW_FILE" ] || [ ! -f "$REVIEW_FILE" ]; then
  echo "GATE: BLOCK — review file missing: $REVIEW_FILE"; exit 1
fi

PLAN_HASH=$(shasum -a 256 "$PLAN_FILE" | cut -d' ' -f1)
REVIEW_VERDICT=$(grep '^VERDICT:' "$REVIEW_FILE" | head -1 | sed 's/^VERDICT:[[:space:]]*//' | tr -d '[:space:]')
REVIEW_HASH=$(grep '^PLAN_HASH:' "$REVIEW_FILE" | head -1 | sed 's/^PLAN_HASH:[[:space:]]*//' | tr -d '[:space:]')

if [ -z "$REVIEW_VERDICT" ]; then
  echo "GATE: BLOCK — review has no VERDICT line"; exit 1
fi

if [ "$REVIEW_VERDICT" = "REVISE" ]; then
  echo "GATE: BLOCK — reviewer says REVISE"; exit 1
fi

if [ "$REVIEW_VERDICT" != "SHIP" ]; then
  echo "GATE: BLOCK — unknown verdict: $REVIEW_VERDICT"; exit 1
fi

if [ "$REVIEW_HASH" != "$PLAN_HASH" ]; then
  echo "GATE: BLOCK — hash mismatch (plan changed since review)"
  echo "  plan_hash:   $PLAN_HASH"
  echo "  review_hash: $REVIEW_HASH"
  exit 1
fi

echo "GATE: PASS — SHIP verdict matches plan hash $PLAN_HASH"
exit 0

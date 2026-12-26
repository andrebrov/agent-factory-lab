#!/usr/bin/env bash
set -euo pipefail
# Deterministic edge-case checker for code review diffs
# Checks for common subtle bug patterns without using any AI model
# Exit 0 = issues found (prints them), Exit 1 = no issues found

DIFF_FILE="${1:-}"
if [ -z "$DIFF_FILE" ] || [ ! -f "$DIFF_FILE" ]; then
  echo "Usage: edge_case_checker.sh <diff_file>"
  exit 2
fi

ISSUES=()

# Check 1: Off-by-one in slice/pagination (limit + 1, limit - 1 patterns)
if grep -qE 'limit\s*\+\s*1|limit\s*-\s*1|length\s*\+\s*1' "$DIFF_FILE"; then
  ISSUES+=("BOUNDARY: Suspicious limit arithmetic (limit+1 or limit-1) — potential off-by-one")
fi

# Check 2: Null/undefined access (.toLowerCase(), .toString(), property access on optional)
if grep -qE '\.\w+\(\)' "$DIFF_FILE" && grep -qiE 'optional|undefined|\?' "$DIFF_FILE"; then
  ISSUES+=("NULL_ACCESS: Method call on potentially null/undefined value — missing null check")
fi

# Check 3: Retry without idempotency key
if grep -qiE 'retry|retries|attempt|max_retries|maxRetries' "$DIFF_FILE"; then
  if ! grep -qiE 'idempoten|idempotency.key|idempotencyKey|request.id|requestId|nonce' "$DIFF_FILE"; then
    ISSUES+=("IDEMPOTENCY: Retry logic without idempotency key — risk of duplicate side effects")
  fi
fi

# Check 4: Catch block that exposes internal details
if grep -qE 'catch.*err' "$DIFF_FILE" && grep -qE 'err\.(message|stack|toString)' "$DIFF_FILE"; then
  if grep -qE 'return.*err\.(message|stack)' "$DIFF_FILE"; then
    ISSUES+=("ERROR_LEAK: Error details (message/stack) returned to caller — potential info disclosure")
  fi
fi

# Check 5: Hardcoded secrets or credentials
if grep -qiE 'password\s*=\s*["\x27]|api.key\s*=\s*["\x27]|secret\s*=\s*["\x27]' "$DIFF_FILE"; then
  ISSUES+=("HARDCODED_SECRET: Potential hardcoded credential in diff")
fi

if [ ${#ISSUES[@]} -eq 0 ]; then
  echo "CLEAN: No deterministic edge-case issues found"
  exit 1
fi

echo "ISSUES_FOUND: ${#ISSUES[@]}"
for issue in "${ISSUES[@]}"; do
  echo "  - $issue"
done
exit 0

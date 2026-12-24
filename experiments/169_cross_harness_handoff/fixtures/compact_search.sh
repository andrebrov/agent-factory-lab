#!/usr/bin/env bash
# Compact file:line:snippet search wrapper
# Outputs: file:line:snippet (one line per match, max 80 chars per snippet)
# vs standard grep/JSON which outputs full context blocks
set -euo pipefail

PATTERN="${1:?Usage: compact_search.sh <pattern> [dir]}"
DIR="${2:-.}"

grep -rn --include='*.py' --include='*.ts' --include='*.js' "$PATTERN" "$DIR" 2>/dev/null | \
  sed 's|^\./||' | \
  awk -F: '{
    file=$1; line=$2;
    $1=""; $2="";
    snippet=substr($0, 3);
    gsub(/^[[:space:]]+/, "", snippet);
    if (length(snippet) > 80) snippet = substr(snippet, 1, 77) "...";
    printf "%s:%s:%s\n", file, line, snippet
  }' | head -30

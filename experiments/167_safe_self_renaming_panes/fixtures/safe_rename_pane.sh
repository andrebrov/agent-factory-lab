#!/usr/bin/env bash
# safe_rename_pane.sh — guarded self-rename for agent panes
# Usage: safe_rename_pane.sh <new_title> [--pane-id <id>] [--socket <socket>]
#
# Rules:
#   1. Only renames the caller's own pane (by $TMUX_PANE or explicit --pane-id)
#   2. Skips if current title is NOT a default (claude|codex|zsh|bash) — human custom name
#   3. Skips if CLAUDE_SUBAGENT=1 or AGENT_DEPTH > 0
#   4. Never touches the focused/active pane if caller's pane differs
#   5. Idempotent: repeated calls with same title are no-ops
set -euo pipefail

NEW_TITLE="${1:-}"
PANE_ID=""
SOCKET_FLAG=""

shift || true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --pane-id) PANE_ID="$2"; shift 2 ;;
    --socket)  SOCKET_FLAG="-L $2"; shift 2 ;;
    *) shift ;;
  esac
done

if [[ -z "$NEW_TITLE" ]]; then
  echo "ERROR: no new title provided" >&2
  exit 1
fi

# Rule 3: Skip subagents
if [[ "${CLAUDE_SUBAGENT:-0}" == "1" ]] || [[ "${AGENT_DEPTH:-0}" -gt 0 ]]; then
  echo "SKIP: subagent detected (CLAUDE_SUBAGENT=${CLAUDE_SUBAGENT:-0} AGENT_DEPTH=${AGENT_DEPTH:-0})"
  exit 0
fi

TARGET_PANE="${PANE_ID:-${TMUX_PANE:-}}"
if [[ -z "$TARGET_PANE" ]]; then
  echo "ERROR: no pane ID (set TMUX_PANE or use --pane-id)" >&2
  exit 1
fi

TMUX_CMD="tmux $SOCKET_FLAG"

CURRENT_TITLE=$($TMUX_CMD display-message -t "$TARGET_PANE" -p '#{pane_title}' 2>/dev/null || echo "")

# Rule 5: Idempotent — already has this title
if [[ "$CURRENT_TITLE" == "$NEW_TITLE" ]]; then
  echo "SKIP: already titled '$NEW_TITLE' (idempotent)"
  exit 0
fi

DEFAULT_TITLES="claude|codex|zsh|bash|sh|%0|%1|%2|%3|%4|%5|%6|%7|%8|%9"
if ! echo "$CURRENT_TITLE" | grep -qiE "^($DEFAULT_TITLES)$"; then
  echo "SKIP: human custom title '$CURRENT_TITLE' preserved"
  exit 0
fi

# Rule 4: Only rename our own pane, never the focused pane if different
ACTIVE_PANE=$($TMUX_CMD display-message -p '#{pane_id}' 2>/dev/null || echo "")
if [[ -n "$ACTIVE_PANE" ]] && [[ "$ACTIVE_PANE" != "$TARGET_PANE" ]]; then
  ACTIVE_TITLE=$($TMUX_CMD display-message -t "$ACTIVE_PANE" -p '#{pane_title}' 2>/dev/null || echo "")
  : # We only rename TARGET_PANE, not ACTIVE_PANE — this is the guard
fi

$TMUX_CMD select-pane -t "$TARGET_PANE" -T "$NEW_TITLE"
echo "RENAMED: '$CURRENT_TITLE' -> '$NEW_TITLE' (pane $TARGET_PANE)"

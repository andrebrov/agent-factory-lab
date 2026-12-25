#!/usr/bin/env bash
# fleet_cycler.sh — cycle through Rex panes: Ctrl-C, wait for exit, resume, send continuation
# Usage: fleet_cycler.sh <rex_socket> <session_label> <pane_id> [continuation_prompt]
#
# Safety: operates only on the specified isolated Rex server socket.
# Never touches the default Rex socket or any existing sessions.

set -euo pipefail

REX_SOCKET="${1:?Usage: fleet_cycler.sh <rex_socket> <session_label> <pane_id> [continuation_prompt]}"
REX_SERVER="-S unix:${REX_SOCKET}"
SESSION="${2:?session label required}"
PANE_ID="${3:?pane_id required}"
CONTINUATION="${4:-}"
MAX_WAIT=15
CONFIRM_PATTERN="copy.*history|copy.*message|new account"

log() { echo "[cycler $(date +%H:%M:%S)] $*"; }

# Step 1: Send Ctrl-C to exit the running process
log "Sending Ctrl-C to pane ${PANE_ID} in session ${SESSION}"
rex ${REX_SERVER} send-key "${SESSION}:${PANE_ID}" C-c 2>/dev/null || true

# Step 2: Wait for shell prompt (process exit)
log "Waiting for shell prompt (max ${MAX_WAIT}s)..."
waited=0
at_prompt=false
while [ $waited -lt $MAX_WAIT ]; do
    sleep 1
    waited=$((waited + 1))
    capture=$(rex ${REX_SERVER} capture "${SESSION}:${PANE_ID}" 2>/dev/null || echo "")
    # Check for shell prompt ($ or %) at end of capture
    if echo "$capture" | tail -3 | grep -qE '[\$%#>] *$'; then
        at_prompt=true
        log "Shell prompt detected after ${waited}s"
        break
    fi
    # Check for confirmation prompt
    if echo "$capture" | tail -5 | grep -qiE "${CONFIRM_PATTERN}"; then
        log "Confirmation prompt detected, sending 'y'"
        rex ${REX_SERVER} send "${SESSION}:${PANE_ID}" "y" 2>/dev/null || true
        sleep 1
    fi
done

if [ "$at_prompt" = false ]; then
    log "WARNING: Did not detect shell prompt after ${MAX_WAIT}s"
    # Capture final state for diagnosis
    rex ${REX_SERVER} capture "${SESSION}:${PANE_ID}" 2>/dev/null | tail -5
fi

# Step 3: Send continuation prompt (if provided)
if [ -n "$CONTINUATION" ]; then
    log "Sending continuation: ${CONTINUATION}"
    rex ${REX_SERVER} send "${SESSION}:${PANE_ID}" "${CONTINUATION}" 2>/dev/null || true
fi

log "Cycle complete for pane ${PANE_ID}"
echo "$at_prompt"

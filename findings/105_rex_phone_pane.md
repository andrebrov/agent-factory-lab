# Finding 105: Rex from the Phone + One Pane per Unrelated Task

## Idea
omarchy-spaces v0.4 puts every terminal into a Rex session. `rex server
install`, then `rex server tailscale on` + `rex server tailscale pair`
(scan QR in Rex phone app) lets long runs be checked from a walk.

Separate tip: when an unrelated problem B comes up mid-task, start B in
a new Rex pane so A's session stays focused.

## What can be tested
Process stand-in dispatcher (NOT Rex panes). Baseline: pile both tasks
into one session and show context pollution. Rex, phone, Tailscale,
omarchy-spaces: COULD NOT RUN.

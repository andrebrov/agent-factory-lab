# Finding 112: Save Session IDs so Jobs Survive a Reboot

## Idea
Rex server reboot can lose agent sessions (workspaces come back, sessions
don't). Workaround: save and restore session IDs. This is the Rex version
of the herdr reopen-record idea; related to experiment 109 (restore
registry).

## What can be tested
Extend exp 109 stand-in: persist session IDs (not just resume commands).
After simulated restart, resume sessions whose IDs + commands exist, and
report missing. Rex, Claude Code, Codex: COULD NOT RUN.

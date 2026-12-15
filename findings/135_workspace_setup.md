# Finding 135: One-Action Workspace Setup vs Step-by-Step

## Idea
A single script creates a full multi-pane layout vs issuing each step
separately. Rex Lua actions cannot run here.

## What can be tested
Single script vs sequential commands using tmux (which is installed).
Count steps, injected errors, timing. tmux is NOT Rex.

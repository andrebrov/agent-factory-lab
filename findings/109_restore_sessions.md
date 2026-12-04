# Finding 109: Restore Agent Sessions After Reboot + Lead Opens Helpers

## Idea
Rex "Restore Agent Sessions" Lua action resumes each Claude Code / Codex
session in its old pane after reboot. Says plainly when a CLI has no
resume hook. "Install Rex for Agents" lets the lead agent open helper
panes itself.

## What can be tested
Process stand-in restore registry: record sessions and resume commands,
simulate restart, resume available sessions, report missing hooks.
Baseline: lose all records on restart. Rex, Claude Code, Codex: COULD
NOT RUN.

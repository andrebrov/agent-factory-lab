# Finding 119: Main Session Marked Idle While Subagents Still Work

## Idea
herdr marks the main session idle while its subagents are still working.
Rex it2 shim opens Claude Code teammate agents as native Rex panes;
nobody said whether those panes close when teammates exit.

## What can be tested
Fixture process trees / event logs: parent state + child states. Compare
parent-only status (baseline) vs parent+children composite status. Rex,
herdr: COULD NOT RUN.

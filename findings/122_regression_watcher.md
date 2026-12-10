# Finding 122: Regression Watcher

## Idea
A herdr user runs a separate clean-context regression agent that reads
terminals and briefs and reports when a change undoes an earlier fix.

## What can be tested
Deterministic watcher script (NOT an agent) on a local git repo with
pre-declared fix→revert→unrelated commit sequence. Compare diff-based
detection vs test-only baseline. herdr: COULD NOT RUN.

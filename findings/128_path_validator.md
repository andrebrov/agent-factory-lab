# Finding 128: Pre-Run AGENTS.md / CLAUDE.md Path and Command Validator

## Idea
Check that file paths, scripts, and CLI commands referenced in
AGENTS.md/CLAUDE.md actually exist before an agent starts. Georgia Tech /
CU Boulder 90% / 20-of-80 numbers are X post claims.

## What can be tested
Deterministic validator on fixture repos with stale paths, renamed
scripts, removed targets, and tricky negatives. No model behavior test.

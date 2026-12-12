# Finding 126: 90% Usage-Limit Alert + notes/handoff.md Across Compaction

## Idea
Multi-account usage counters with 90% warning to pause/switch before
overshoot. Structured handoff.md survives compaction/restarts better than
chat history. The ~400K compaction figure is an X post claim.

## What can be tested
Scripted usage simulation (not Kairo). Fixture session handoff: lossy
compaction vs structured notes/handoff.md. Token counts.

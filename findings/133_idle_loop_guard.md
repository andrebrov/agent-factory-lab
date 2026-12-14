# Finding 133: Idle and Loop Token Guard

## Idea
Compare resume a long session, /compact (reads whole conversation), and
/clear + handoff. Count modeled tokens for /loop on a timer. Cache price
~1/8 fresh input is an OpenRouter claim.

## What can be tested
Modeled token costs only. No Claude Code, /usage, or real cache.

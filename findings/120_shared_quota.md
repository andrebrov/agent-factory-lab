# Finding 120: Shared Quota — Written Priority Rule vs Per-Call Price

## Idea
Anthropic simulation (external claim): 50 agents, 200 requests/hour
budget, quota gone in ~10 min, ~20% of urgent merges landed, $1/call
changed nothing, one written rule got all urgent merges through.

## What can be tested
Scripted simulation (NOT LLM agents): workers share a fixed budget,
seeded RNG. Compare FCFS, per-call price, and written priority rule.
Cannot run Anthropic's simulation.

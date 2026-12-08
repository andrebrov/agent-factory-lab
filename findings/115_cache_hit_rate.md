# Finding 115: Prompt-Cache Hit-Rate Accounting + Offloading Long Output

## Idea
Anthropic's input_tokens reportedly excludes cached tokens, so the hit
rate must add cache_read and cache_creation. Model switches, tool-list
edits, timestamps in system prompt, and compaction break the cache.
Separately, cheap read-only subagents can run search/tests so long output
stays out of main context.

## What can be tested
Hit-rate calculator on fixture usage records. Cache-break detector via
prefix hashing. Worker-offload token comparison on a real repo (Flask).
No Anthropic API, no Haiku.

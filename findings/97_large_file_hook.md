# Finding 97: Hook for Large Files

## Idea
Block direct reads of files >350 lines; send to a cheap model for summary.
The source claims ~90% fewer tokens across 4 tasks — UNVERIFIED.

## Experiment
Gate + retrieval quality comparison on Flask. No cheap model available —
uses a deterministic extractive summary (labeled as such).

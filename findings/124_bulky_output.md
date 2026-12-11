# Finding 124: Bulky Tool Output Out of Context + AGENTS.md Hygiene

## Idea
Keeping large tool output out of the main context by storing on disk and
returning a summary. AGENTS.md hygiene: flag duplicates, contradictions,
oversized files. Codex's real doc size limit is unknown here.

## What can be tested
Fixture logs: raw in context vs disk+summary. Token counts. AGENTS.md
hygiene script on fixture files with pre-declared labels.

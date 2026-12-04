# Finding 110: Fresh-Context Review Against AGENTS.md / CLAUDE.md

## Idea
"abide" tool makers claim agents break an AGENTS.md rule about every 13th
turn (93 replayed sessions). Suggested fix: a reviewer with no memory of
the chat checks the diff against AGENTS.md / CLAUDE.md ("the agent that
didn't write the code reviews it"). Before handoff, a separate pane with
no chat history checks the diff.

## What can be tested
Mechanical check that a "fresh" reviewer sees only diff + rules, not
author chat. Fixture diffs with pre-declared pass/fail expectations.
Whether a model actually catches more drift: COULD NOT RUN.

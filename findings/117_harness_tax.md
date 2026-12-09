# Finding 117: Harness Tax — Tool Definitions, MCP Schemas, System Prompt

## Idea
HarnessTax (Berkeley): harness barely changes success but changes cost.
Claude Code 2.1x a minimal 4-tool harness (Pi). Never called 18 of 23
tools; definitions were 31% of cost. 10-agent setup went from ~58k to
~10k tokens/cold turn by moving always-on MCPs to on-demand CLIs.

## What can be tested
Token counter over fixture tool catalogs (full 23+ vs minimal 4 vs
on-demand trimmed). Usage log fixture for never-called tool share.
No Claude Code, Pi, Codex, or real sessions.

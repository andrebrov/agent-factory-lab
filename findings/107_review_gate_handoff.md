# Finding 107: Skeptical Review Gate + Hook Re-Check + Session Titles

## Idea
REVIEW.md at repo root reportedly followed by Claude Code's /code-review.
Forked agent chats keep rules but lose hooks and MCP servers; hook checks
should be re-run at handoff. herdr tip: put session title alone on first
line of prompt for exact naming.

## What can be tested
Review gate on fixture diffs + REVIEW.md. Handoff hook re-check gate.
Session title parsing. No Claude Code /code-review, no herdr.

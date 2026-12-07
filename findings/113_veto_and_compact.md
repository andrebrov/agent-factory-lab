# Finding 113: Veto Check When Agent Says Done + Set Compaction

## Idea
A factory needs a check that doesn't take the agent's word: rerun tests
when it says it's done, send it back on failure. Claude Code 2.1.334
lowered auto-compact from ~1M to ~400K (fires ~367K);
CLAUDE_CODE_AUTO_COMPACT_WINDOW=1m changes it back. Advice: choose the
window for long factory runs, start fresh sessions rather than --resume.

## What can be tested
Veto gate: "agent says done" snapshots with real tests (some pass, some
fail). Real pytest run, reject/accept. Compaction window, --resume:
COULD NOT RUN.

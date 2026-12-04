# Finding 108: Cap Tool Output at ~2,000 Tokens

## Idea
HarnessTax (UC Berkeley + Arena, 11,887 runs) reports that trimming tool
outputs to ~2,000 tokens cut Codex spend 14–26% with no accuracy loss.
Post author noted the cap was tested only on Codex. A reply warned that
a first-N cap on test output can drop a failing assertion at the bottom;
head-and-tail is the safer default.

## What can be tested
Fixture tasks with long test/log output: compare uncapped, first-2K, and
head+tail-2K. Measure content tokens returned and whether the needed
detail survives. No Codex, no Claude Code; cannot reproduce the 14–26%.

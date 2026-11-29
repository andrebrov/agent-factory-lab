# Finding 93: Second-Model Reviewer Pane

## Source
<https://x.com/MarkHolton/status/2126717929324716160>

## Idea
After the writer finishes, a second model (e.g., Codex) writes its review
to a file. The task can't close without a passing review file.

## What can be tested
File-based handoff and gate: missing file, malformed, fail verdict, pass.

## What cannot run
Whether a second model catches more bugs. No second model available.
Differs from exp 88 (which tested the process rule; this tests the file gate).

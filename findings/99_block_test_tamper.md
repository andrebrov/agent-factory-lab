# Finding 99: Block Test Tampering

## Idea
Reject diffs that delete tests, remove asserts, or add skip/xfail, unless
the task explicitly allows it. Sits next to exp 98's check gate.

## Experiment
Diff gate on real git. Fair fixture: should-reject + should-allow, fixed
before gate code. Did NOT run on Rex or herdr.

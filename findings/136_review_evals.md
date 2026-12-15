# Finding 136: Review Evals from Past PRs with Known Bugs

## Idea
Build evals from past PRs with planted bugs, run review against them,
keep REVIEW.md changes that catch more bugs.

## What can be tested
Fixture diffs with planted bugs + clean diffs. Deterministic checker,
not a model. No /eval-builder, no /code-review, no real merged PRs.

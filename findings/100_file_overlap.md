# Finding 100: File-Overlap Check Across Lanes

## Idea
Each lane declares files it will touch. At merge time, flag overlap with
other open lanes. Catch conflicts before review.

## Experiment
Declaration + overlap detection. Fixture: no-overlap, same-file, folder
coverage, undeclared changes, closed lane. Did NOT run on herdr worktrees.

# Finding 96: Resource Limit for Heavy Jobs

## Idea
Lanes send heavy jobs (test, build, dev-server) through a fixed-slot queue
instead of starting them freely. Show per-worktree memory/CPU.

## Experiment
Job queue with configurable slots, tested with concurrent submissions.
Resource display tested on fixture metrics (not real worktrees).

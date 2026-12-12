# Finding 127: Per-Worktree Isolation vs Shared Workspace

## Idea
Parallel workers on the same repo can collide on git index, ports, and
DB files. Per-worktree + unique port + temp DB avoids this.

## What can be tested
Real local git worktrees, SQLite, and TCP sockets with 3 concurrent
worker processes. Not Rex or real coding agents.

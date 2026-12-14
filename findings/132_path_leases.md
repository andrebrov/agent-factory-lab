# Finding 132: Path Leases + Fail-Closed Resume

## Idea
Concurrent tasks declare owned_paths in a lease file. Overlapping tasks
queue; non-overlapping start. Fail-closed resume: halt if declared files
drifted or dirty files are outside owned_paths.

## What can be tested
Real local git repo with file locks and SHA-256 hashes. Not herdr or Sulu.

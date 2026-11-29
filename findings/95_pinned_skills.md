# Finding 95: Pinned Skills Against Trojaned Forks

## Source
<https://x.com/bigrkg/status/2126662401286095288>

## Idea
Install skills only from pinned official repos at a fixed commit or content
hash. Reject forks. Show every change for review before loading.

## Experiment
Lockfile with URL + commit/sha256. Test with real git: pinned original,
trojaned fork, upstream update, added file, renamed source. Baseline:
naive keyword scanner. Cases written before both checkers.

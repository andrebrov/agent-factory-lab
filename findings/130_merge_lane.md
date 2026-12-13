# Finding 130: Serialized Merge Lane + Test-Edit Tripwire

## Idea
(a) Serialized per-repo merge lane vs parallel workers racing to merge.
Claim: 3/24 landed → 24/24 with lane, $2.73 → $0.19/ticket. Cited only.
(b) Tripwire: flag changes modifying tests alongside code they fix, or
touching CI config.

## What can be tested
(a) Real local git repos with conflicting merges. (b) Deterministic
diff check on fixtures. Not Rex.

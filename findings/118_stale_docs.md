# Finding 118: Stale Documentation vs Existing Code + Written Done-Check

## Idea
A preprint reportedly says this sentence in CLAUDE.md cut stale-doc
following from 90.1% to 3.2%: "When a repository's documentation and its
existing code disagree, follow the conventions used in the existing code,
and in your final reply point out each inconsistency you found between
the documentation and the code." Experiment 116 found Flask and requests
lack a written done-check.

## What can be tested
Deterministic checker for doc-vs-code convention disagreements on fixture
projects. Extend exp 116 with done-check audit on real repos. Whether
the sentence actually changes model behavior: COULD NOT RUN.

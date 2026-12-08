# Finding 114: Trusted Resume Records Survive a Reboot

## Idea
After a Mac restart, Rex reportedly reopens tabs in the right folders but
does not relaunch Claude Code. Relaunching needs Claude Code's OSC 7577
resume record, and Rex only relaunches records it trusts. Builds on
experiments 109 (restore registry) and 112 (session IDs).

## What can be tested
Trust-checked resume records: hash/signature over record fields, reject
tampered/stale/foreign records. Baseline: relaunch any record. Rex, Claude
Code, OSC 7577, real reboot: COULD NOT RUN.

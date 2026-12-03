# Finding 106: Survive Auto-Compaction + Log Cost per Merged PR

## Idea
Claude Code auto-compacts at ~400K tokens. Advice: before a long run, put
decisions in CLAUDE.md, keep a TODO file, run one task per session. The
16–29% savings claims are unverified. didit reports ~$5 per merged PR
(6,745 PRs/month from 4 engineers) as a factory metric.

## What can be tested
"Survive compaction" protocol on fixtures: write decisions to durable
files, discard transcript, recover. Per-merged-PR usage log on fixture
records. No real Claude Code compaction, no factory billing data.

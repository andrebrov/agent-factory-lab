# Finding 125: Review Triage — SHIP or HUMAN

## Idea
Deterministic rule-based triage that labels diffs SHIP or HUMAN, always
HUMAN for billing, user data, security, login, secrets, and when unsure.
Anthropic's one-third/two-thirds figures are claims from a promo post.

## What can be tested
Rule-based triage on pre-declared fixture diffs. Report risky→SHIP
(costly error) and safe→HUMAN. A real triage would use a model.

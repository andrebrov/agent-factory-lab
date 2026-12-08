# Finding 116: Repo Harness Audit

## Idea
Software factory has three layers: agent harness, human harness, repo
harness (lint, tests, CI). Most teams underinvest in the repo harness.

## What can be tested
Repo-harness checker: lint config, runnable tests, CI, done-check,
protected paths. Run on 2-3 real repos (Flask, requests) and a weak
fixture. herdr core + Tailscale, herdr Projects: COULD NOT RUN.

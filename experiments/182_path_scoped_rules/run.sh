#!/usr/bin/env bash
set -euo pipefail
echo "=== Experiment 182: Path-Scoped Rules vs One Long CLAUDE.md ==="
echo "2 Claude Code calls. Fixture repo with src/api (3 rules) + src/ui (3 rules)."
echo "Arm A: all in CLAUDE.md. Arm B: .claude/rules/ with paths frontmatter."
echo "See results.json for cache_creation tokens and rule adherence."

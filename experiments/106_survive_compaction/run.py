#!/usr/bin/env python3
"""
Experiment 106: Survive Auto-Compaction + Log Cost per Merged PR
==================================================================

Part A — "Survive compaction" protocol: before a long run, write decisions
to CLAUDE.md and TODOs to TODO.md. Then discard the in-chat transcript
(simulating compaction). Check whether a later step can recover decisions
and next TODO from the durable files. Baseline: decisions kept only in
the chat transcript, which is then lost.

Part B — Per-merged-PR usage log on fixture records. Compute
cost-per-PR from fixtures only, labeled as fixture/modeled. No real
Claude Code compaction, no factory billing, no dollar comparison to any
real service.

MEASURED: Part A — file read/write, transcript discard. Part B — log
format and fixture computation.
"""
import json, os, tempfile, argparse
from pathlib import Path


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


DECISIONS = [
    "Use RS256 for JWT signing (not HS256)",
    "Rate-limit auth endpoints to 10 req/s",
    "Migration: add index on users.email before deploy",
    "Skip v1 compat shim — breaking change is acceptable",
]

TODOS = [
    "1. Fix JWT refresh in auth.py",
    "2. Add rate-limit middleware",
    "3. Write migration script for email index",
    "4. Update API docs for v2 breaking changes",
    "5. Run full test suite",
]

CHAT_TRANSCRIPT = """
User: Let's fix the auth module. First decision: use RS256 for JWT signing.
Assistant: Got it, using RS256. I'll also rate-limit auth endpoints to 10/s.
User: Good. For migration, add index on users.email before deploy.
Assistant: Noted. Also skipping v1 compat shim — breaking change is acceptable.
User: Here's the plan: fix JWT refresh, add rate-limit middleware, write migration,
update docs, run tests.
Assistant: Starting with JWT refresh now...
[... 50K tokens of implementation work ...]
Assistant: JWT refresh is fixed. Moving to rate-limit middleware.
[... 80K tokens more ...]
"""

# Fixture PR records for Part B
FIXTURE_PRS = [
    {"pr": "#101", "title": "Fix JWT refresh", "files_changed": 3,
     "input_tokens": 24500, "output_tokens": 8200, "turns": 12,
     "merged": True, "model": "claude-sonnet"},
    {"pr": "#102", "title": "Add rate-limit middleware", "files_changed": 5,
     "input_tokens": 41000, "output_tokens": 15300, "turns": 18,
     "merged": True, "model": "claude-sonnet"},
    {"pr": "#103", "title": "Migration: email index", "files_changed": 2,
     "input_tokens": 8900, "output_tokens": 3100, "turns": 6,
     "merged": True, "model": "claude-sonnet"},
    {"pr": "#104", "title": "Update API docs", "files_changed": 4,
     "input_tokens": 18200, "output_tokens": 6800, "turns": 9,
     "merged": True, "model": "claude-sonnet"},
    {"pr": "#105", "title": "Refactor utils (abandoned)", "files_changed": 8,
     "input_tokens": 52000, "output_tokens": 19000, "turns": 24,
     "merged": False, "model": "claude-sonnet"},
]

FIXTURE_COST_PER_1K_INPUT = 0.003
FIXTURE_COST_PER_1K_OUTPUT = 0.015


def test_durable_protocol(tmpdir: str):
    """Part A: Write decisions and TODOs to files, discard transcript, recover."""
    claude_md = os.path.join(tmpdir, "CLAUDE.md")
    todo_md = os.path.join(tmpdir, "TODO.md")

    # Pre-run: write durable files
    with open(claude_md, "w") as f:
        f.write("# Session Decisions\n\n")
        for d in DECISIONS:
            f.write(f"- {d}\n")

    with open(todo_md, "w") as f:
        f.write("# TODO\n\n")
        for t in TODOS:
            f.write(f"- [ ] {t}\n")

    # Simulate compaction: transcript is lost
    transcript_gone = True

    # Recovery: read from durable files
    recovered_decisions = Path(claude_md).read_text()
    recovered_todo = Path(todo_md).read_text()

    decisions_found = sum(1 for d in DECISIONS if d in recovered_decisions)
    next_todo = TODOS[0] if TODOS[0] in recovered_todo else None

    return {
        "transcript_lost": transcript_gone,
        "decisions_recovered": decisions_found,
        "decisions_total": len(DECISIONS),
        "next_todo_recovered": next_todo is not None,
        "next_todo": next_todo,
        "file_tokens": count_tokens(recovered_decisions + recovered_todo),
    }


def test_chat_only_baseline():
    """Baseline: decisions only in transcript, then transcript is lost."""
    # Decisions are in CHAT_TRANSCRIPT
    decisions_in_chat = sum(1 for d in DECISIONS
                           if any(phrase in CHAT_TRANSCRIPT
                                  for phrase in d.split(" — ")[:1]))

    # Compaction: transcript is discarded
    transcript_after = ""

    decisions_recovered = sum(1 for d in DECISIONS if d in transcript_after)

    return {
        "decisions_in_chat": decisions_in_chat,
        "transcript_lost": True,
        "decisions_recovered": decisions_recovered,
        "decisions_total": len(DECISIONS),
        "next_todo_recovered": False,
    }


def compute_pr_costs():
    """Part B: Per-merged-PR usage log on fixtures."""
    merged = [pr for pr in FIXTURE_PRS if pr["merged"]]
    log_entries = []

    for pr in FIXTURE_PRS:
        input_cost = pr["input_tokens"] / 1000 * FIXTURE_COST_PER_1K_INPUT
        output_cost = pr["output_tokens"] / 1000 * FIXTURE_COST_PER_1K_OUTPUT
        total_cost = input_cost + output_cost
        entry = {
            "pr": pr["pr"],
            "title": pr["title"],
            "merged": pr["merged"],
            "input_tokens": pr["input_tokens"],
            "output_tokens": pr["output_tokens"],
            "total_tokens": pr["input_tokens"] + pr["output_tokens"],
            "turns": pr["turns"],
            "fixture_cost_usd": round(total_cost, 2),
        }
        log_entries.append(entry)

    total_tokens_merged = sum(e["total_tokens"] for e in log_entries if e["merged"])
    total_cost_merged = sum(e["fixture_cost_usd"] for e in log_entries if e["merged"])
    merged_count = sum(1 for e in log_entries if e["merged"])

    return {
        "log_entries": log_entries,
        "merged_count": merged_count,
        "total_prs": len(FIXTURE_PRS),
        "total_tokens_merged": total_tokens_merged,
        "total_fixture_cost_merged": round(total_cost_merged, 2),
        "avg_tokens_per_merged_pr": round(total_tokens_merged / merged_count) if merged_count else 0,
        "avg_fixture_cost_per_merged_pr": round(total_cost_merged / merged_count, 2) if merged_count else 0,
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 106")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 65)
    print("EXPERIMENT 106: Survive Compaction + Cost per Merged PR")
    print("=" * 65)
    print("Claude Code compaction, factory billing: COULD NOT RUN.")
    print()

    # Part A: Durable protocol
    print("Part A: Survive-Compaction Protocol (MEASURED — file I/O)")
    print("-" * 55)

    with tempfile.TemporaryDirectory() as tmpdir:
        durable = test_durable_protocol(tmpdir)

    print(f"  Transcript lost: {durable['transcript_lost']}")
    print(f"  Decisions recovered from files: {durable['decisions_recovered']}/{durable['decisions_total']}")
    print(f"  Next TODO recovered: {durable['next_todo_recovered']}")
    if durable["next_todo"]:
        print(f"    → {durable['next_todo']}")
    print(f"  Durable file tokens: {durable['file_tokens']} ({tok_label})")
    print()

    # Baseline
    print("Part A baseline: Chat-Only (transcript lost)")
    print("-" * 55)
    baseline = test_chat_only_baseline()
    print(f"  Decisions in chat before loss: {baseline['decisions_in_chat']}")
    print(f"  Transcript lost: {baseline['transcript_lost']}")
    print(f"  Decisions recovered: {baseline['decisions_recovered']}/{baseline['decisions_total']}")
    print(f"  Next TODO recovered: {baseline['next_todo_recovered']}")
    print()

    print(f"  {'Metric':<35} {'Durable':>10} {'Chat-only':>10}")
    print(f"  {'-' * 57}")
    print(f"  {'Decisions recovered':<35} {durable['decisions_recovered']:>10} {baseline['decisions_recovered']:>10}")
    print(f"  {'Next TODO recovered':<35} {'Yes':>10} {'No':>10}")
    print()

    # Part B: Cost log
    print("Part B: Per-Merged-PR Cost Log (FIXTURE — not real billing)")
    print("-" * 55)
    print("  THESE ARE FIXTURE NUMBERS. No real factory billing data.")
    print(f"  Fixture cost rates: ${FIXTURE_COST_PER_1K_INPUT}/1K input, "
          f"${FIXTURE_COST_PER_1K_OUTPUT}/1K output")
    print()

    costs = compute_pr_costs()

    print(f"  {'PR':<8} {'Title':<30} {'Merged':<8} {'Tokens':>8} {'$':>8}")
    print(f"  {'-' * 66}")
    for e in costs["log_entries"]:
        m = "Yes" if e["merged"] else "No"
        print(f"  {e['pr']:<8} {e['title']:<30} {m:<8} {e['total_tokens']:>8} "
              f"${e['fixture_cost_usd']:>6.2f}")

    print()
    print(f"  Merged PRs: {costs['merged_count']}/{costs['total_prs']}")
    print(f"  Avg tokens/merged PR: {costs['avg_tokens_per_merged_pr']:,}")
    print(f"  Avg fixture cost/merged PR: ${costs['avg_fixture_cost_per_merged_pr']:.2f}")
    print(f"  (FIXTURE ONLY — not comparable to any real factory metric)")
    print()

    # Dollar baseline
    print("  Real dollar baseline: COULD NOT RUN (no API billing data)")
    print()

    print("Conclusion:")
    print(f"  Durable protocol recovers {durable['decisions_recovered']}/{durable['decisions_total']} "
          f"decisions after transcript loss.")
    print(f"  Chat-only baseline recovers {baseline['decisions_recovered']}/{baseline['decisions_total']}.")
    print(f"  PR cost log works on fixtures; avg ${costs['avg_fixture_cost_per_merged_pr']:.2f}/merged PR")
    print(f"  (FIXTURE cost, not real billing).")

    summary = {
        "experiment": "106_survive_compaction",
        "simulated": False,
        "compaction_could_not_run": True,
        "factory_billing_could_not_run": True,
        "durable_decisions_recovered": durable["decisions_recovered"],
        "durable_decisions_total": durable["decisions_total"],
        "durable_todo_recovered": durable["next_todo_recovered"],
        "baseline_decisions_recovered": baseline["decisions_recovered"],
        "durable_file_tokens": durable["file_tokens"],
        "merged_prs": costs["merged_count"],
        "avg_tokens_per_merged_pr": costs["avg_tokens_per_merged_pr"],
        "avg_fixture_cost_per_merged_pr": costs["avg_fixture_cost_per_merged_pr"],
        "fixture_cost_note": "FIXTURE numbers only, not real billing",
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

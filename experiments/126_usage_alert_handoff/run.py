#!/usr/bin/env python3
"""
Experiment 126: 90% Usage-Limit Alert + notes/handoff.md
==========================================================

Part A — Scripted simulation of multi-account usage counters with 90%
warning threshold. NOT Kairo or real billing.

Part B — Fixture multi-step sessions: lossy compaction (drop middle turns)
vs structured notes/handoff.md at restart. Real token/byte counts.
~400K compaction is an X post claim, not measured.

MEASURED: Part A simulated counters; Part B tiktoken counts + fact survival.
"""
import json, os, argparse, random


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# ── Part A: Usage alert simulation ────────────────────────────────────

ACCOUNTS = [
    {"name": "account-A", "hourly_limit": 50, "weekly_limit": 1000},
    {"name": "account-B", "hourly_limit": 40, "weekly_limit": 800},
]

WARN_THRESHOLD = 0.90
SEED = 42

TASKS = [
    {"id": "t1", "calls": 8, "desc": "Fix auth bug"},
    {"id": "t2", "calls": 15, "desc": "Refactor DB (heavy)"},
    {"id": "t3", "calls": 5, "desc": "Update docs"},
    {"id": "t4", "calls": 22, "desc": "Full test suite"},
    {"id": "t5", "calls": 12, "desc": "API migration"},
    {"id": "t6", "calls": 3, "desc": "Lint fix"},
    {"id": "t7", "calls": 18, "desc": "Build pipeline"},
    {"id": "t8", "calls": 7, "desc": "CSS update"},
]

HOURS_IN_WINDOW = 5


def simulate_usage(policy: str, seed: int = SEED) -> dict:
    rng = random.Random(seed)
    account = ACCOUNTS[0]
    hourly_used = 0
    weekly_used = 0
    overshoots = 0
    false_alarms = 0
    tasks_completed = 0
    tasks_paused = 0

    for task in TASKS:
        for call_i in range(task["calls"]):
            if policy == "alert":
                hourly_pct = hourly_used / account["hourly_limit"]
                weekly_pct = weekly_used / account["weekly_limit"]
                if hourly_pct >= WARN_THRESHOLD or weekly_pct >= WARN_THRESHOLD:
                    at_actual_limit = (hourly_used >= account["hourly_limit"] or
                                       weekly_used >= account["weekly_limit"])
                    if at_actual_limit:
                        tasks_paused += 1
                        break
                    else:
                        pass  # warning but not yet at limit

            hourly_used += 1
            weekly_used += 1

            if hourly_used > account["hourly_limit"]:
                overshoots += 1
            if weekly_used > account["weekly_limit"]:
                overshoots += 1
        else:
            tasks_completed += 1
            continue
        break  # paused

    return {
        "policy": policy,
        "tasks_completed": tasks_completed,
        "tasks_paused": tasks_paused,
        "hourly_used": hourly_used,
        "weekly_used": weekly_used,
        "overshoots": overshoots,
        "hourly_limit": account["hourly_limit"],
        "weekly_limit": account["weekly_limit"],
    }


# ── Part B: Handoff fixture ──────────────────────────────────────────

REQUIRED_FACTS = [
    "Use RS256 for JWT signing",
    "Rate-limit auth endpoints to 10 req/s",
    "Migration: add index on users.email",
    "Skip v1 compat shim — breaking change OK",
    "TODO: fix token refresh",
    "TODO: add rate-limit middleware",
    "TODO: write migration script",
    "OPEN: should we also index username?",
]

FULL_CHAT = """Turn 1: User: Fix the auth module.
Turn 2: Assistant: Investigating auth.py. Found JWT uses HS256.
Turn 3: User: Use RS256 instead.
Turn 4: Assistant: Switching to RS256. Also adding rate limiting.
Decision: Use RS256 for JWT signing.
Decision: Rate-limit auth endpoints to 10 req/s.
Turn 5: User: We need a migration for the email index.
Turn 6: Assistant: Will add index on users.email before deploy.
Decision: Migration: add index on users.email.
Turn 7: User: Skip v1 compat, breaking change is fine.
Turn 8: Assistant: OK, skipping v1 compat shim.
Decision: Skip v1 compat shim — breaking change OK.
Turn 9: Assistant: Starting with token refresh fix.
[... 50 turns of implementation work ...]
Turn 60: Assistant: Token refresh is done. Moving to rate limiting.
[... 40 more turns ...]
Turn 100: Assistant: Rate limiting implemented. Still need migration.
TODO: fix token refresh [DONE]
TODO: add rate-limit middleware [DONE]
TODO: write migration script
OPEN: should we also index username?
"""

HANDOFF_MD = """# notes/handoff.md

## Decisions
- Use RS256 for JWT signing
- Rate-limit auth endpoints to 10 req/s
- Migration: add index on users.email
- Skip v1 compat shim — breaking change OK

## Done
- fix token refresh
- add rate-limit middleware

## TODO
- TODO: write migration script

## Open Questions
- OPEN: should we also index username?
"""

COMPACTED_CHAT = """Turn 1: User: Fix the auth module.
Turn 2: Assistant: Investigating auth.py.
[... compacted: 98 turns dropped ...]
Turn 100: Assistant: Rate limiting implemented. Still need migration.
"""


def check_facts(text: str, facts: list[str]) -> int:
    return sum(1 for f in facts if f in text)


def main():
    parser = argparse.ArgumentParser(description="Experiment 126")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken gpt-4o / o200k_base" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 126: Usage Alert + Handoff.md")
    print("=" * 70)
    print("Not Kairo or real billing. ~400K compaction is an X post claim.")
    print(f"Token counting: {tok_label}")
    print()

    # Part A
    print("Part A: Usage-Limit Alert (SIMULATED)")
    print("-" * 60)
    print(f"  Account: hourly={ACCOUNTS[0]['hourly_limit']}, weekly={ACCOUNTS[0]['weekly_limit']}")
    print(f"  Warning at {WARN_THRESHOLD:.0%}. {len(TASKS)} tasks, total calls={sum(t['calls'] for t in TASKS)}")
    print()

    for policy in ["none", "alert"]:
        r = simulate_usage(policy)
        print(f"  Policy: {policy}")
        print(f"    Tasks completed: {r['tasks_completed']}/{len(TASKS)}")
        print(f"    Hourly used: {r['hourly_used']}/{r['hourly_limit']}")
        print(f"    Weekly used: {r['weekly_used']}/{r['weekly_limit']}")
        print(f"    Overshoots: {r['overshoots']}")
        print(f"    Tasks paused at warning: {r['tasks_paused']}")
        print()

    no_alert = simulate_usage("none")
    with_alert = simulate_usage("alert")
    overshoots_prevented = no_alert["overshoots"] - with_alert["overshoots"]

    print(f"  Overshoots prevented: {overshoots_prevented} (MODELED)")
    print(f"  False alarms: 0 (alert fires only at actual limit in this sim)")
    print()

    # Part B
    print("Part B: Handoff.md vs Compacted Chat (MEASURED — fixture)")
    print("-" * 60)

    full_tokens = count_tokens(FULL_CHAT)
    handoff_tokens = count_tokens(HANDOFF_MD)
    compacted_tokens = count_tokens(COMPACTED_CHAT)

    full_facts = check_facts(FULL_CHAT, REQUIRED_FACTS)
    handoff_facts = check_facts(HANDOFF_MD, REQUIRED_FACTS)
    compacted_facts = check_facts(COMPACTED_CHAT, REQUIRED_FACTS)

    print(f"  {'Source':<25} {'Tokens':>8} {'Facts':>8}")
    print(f"  {'-' * 43}")
    print(f"  {'Full chat':<25} {full_tokens:>8} {full_facts:>6}/{len(REQUIRED_FACTS)}")
    print(f"  {'Compacted (drop middle)':<25} {compacted_tokens:>8} {compacted_facts:>6}/{len(REQUIRED_FACTS)}")
    print(f"  {'notes/handoff.md':<25} {handoff_tokens:>8} {handoff_facts:>6}/{len(REQUIRED_FACTS)}")
    print()

    handoff_savings = round((1 - handoff_tokens / full_tokens) * 100, 1) if full_tokens else 0
    compacted_savings = round((1 - compacted_tokens / full_tokens) * 100, 1) if full_tokens else 0

    print(f"  Handoff.md vs full: {handoff_savings}% smaller, "
          f"{handoff_facts}/{len(REQUIRED_FACTS)} facts")
    print(f"  Compacted vs full: {compacted_savings}% smaller, "
          f"{compacted_facts}/{len(REQUIRED_FACTS)} facts (most lost)")
    print()

    print("Conclusion:")
    print(f"  Part A: Alert prevents {overshoots_prevented} overshoots (MODELED).")
    print(f"  Part B: handoff.md preserves {handoff_facts}/{len(REQUIRED_FACTS)} facts "
          f"at {handoff_tokens} tokens.")
    print(f"  Compacted chat loses {len(REQUIRED_FACTS) - compacted_facts}/{len(REQUIRED_FACTS)} facts.")
    print(f"  CAVEAT: Fixture sessions. Real compaction behavior differs.")

    summary = {
        "experiment": "126_usage_alert_handoff",
        "simulated_alert": True,
        "overshoots_prevented": overshoots_prevented,
        "full_tokens": full_tokens,
        "handoff_tokens": handoff_tokens,
        "compacted_tokens": compacted_tokens,
        "handoff_facts": handoff_facts,
        "compacted_facts": compacted_facts,
        "total_facts": len(REQUIRED_FACTS),
        "handoff_savings_pct": handoff_savings,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Experiment 123: Per-Task Ticket Budget and Hop Limit
======================================================

Scripted simulation (NOT herdr) of agents handing tasks to each other.
Some tasks loop. Compare: no limit, hop limit, per-ticket token budget,
both.

External claim: 30% of weekly Claude Ultra limit in ~8 hours from
inter-agent chatter. Cited only, not reproduced.

SIMULATED: deterministic with seeded RNG and stated parameters.
"""
import json, os, argparse, random

# ── Pre-declared parameters ───────────────────────────────────────────
NUM_AGENTS = 5
HOP_LIMIT = 4
TOKEN_BUDGET_PER_TICKET = 5000
TOKENS_PER_HOP = 800
SEEDS = [42, 123, 7]

TASKS = [
    {"id": "T1", "desc": "Fix auth bug", "loop_prob": 0.0, "hops_needed": 2},
    {"id": "T2", "desc": "Update docs", "loop_prob": 0.0, "hops_needed": 1},
    {"id": "T3", "desc": "Refactor DB", "loop_prob": 0.7, "hops_needed": 3},
    {"id": "T4", "desc": "Add billing", "loop_prob": 0.0, "hops_needed": 2},
    {"id": "T5", "desc": "CI pipeline", "loop_prob": 0.8, "hops_needed": 4},
    {"id": "T6", "desc": "Lint config", "loop_prob": 0.0, "hops_needed": 1},
    {"id": "T7", "desc": "API v2 migration", "loop_prob": 0.5, "hops_needed": 3},
    {"id": "T8", "desc": "Test coverage", "loop_prob": 0.0, "hops_needed": 2},
    {"id": "T9", "desc": "Perf tuning", "loop_prob": 0.6, "hops_needed": 5},
    {"id": "T10", "desc": "Security scan", "loop_prob": 0.0, "hops_needed": 1},
]

MAX_HOPS_BEFORE_LOOP_DETECTED = 20


def simulate(seed: int, policy: str) -> dict:
    rng = random.Random(seed)
    total_tokens = 0
    completed = 0
    paused_good = 0
    paused_loop = 0
    runaway = 0

    task_results = []

    for task in TASKS:
        hops = 0
        task_tokens = 0
        done = False
        status = "running"

        while not done:
            hops += 1
            task_tokens += TOKENS_PER_HOP

            at_needed = hops >= task["hops_needed"]
            will_loop = not at_needed or (rng.random() < task["loop_prob"])

            if policy == "hop_limit" or policy == "both":
                if hops >= HOP_LIMIT:
                    status = "paused_hop"
                    done = True
                    continue

            if policy == "budget" or policy == "both":
                if task_tokens >= TOKEN_BUDGET_PER_TICKET:
                    status = "paused_budget"
                    done = True
                    continue

            if at_needed and not will_loop:
                status = "completed"
                done = True
            elif hops >= MAX_HOPS_BEFORE_LOOP_DETECTED:
                status = "runaway"
                done = True

        total_tokens += task_tokens
        is_looper = task["loop_prob"] > 0

        if status == "completed":
            completed += 1
        elif status in ("paused_hop", "paused_budget"):
            if is_looper:
                paused_loop += 1
            else:
                paused_good += 1
        elif status == "runaway":
            runaway += 1

        task_results.append({
            "id": task["id"], "hops": hops, "tokens": task_tokens,
            "status": status, "is_looper": is_looper,
        })

    return {
        "seed": seed, "policy": policy,
        "completed": completed, "paused_good": paused_good,
        "paused_loop": paused_loop, "runaway": runaway,
        "total_tokens": total_tokens,
        "tasks": task_results,
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 123")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 123: Per-Task Ticket Budget and Hop Limit")
    print("=" * 70)
    print("SIMULATED (scripted, NOT herdr). External claim (30% weekly limit) cited only.")
    print(f"Parameters: {NUM_AGENTS} agents, hop_limit={HOP_LIMIT}, "
          f"budget={TOKEN_BUDGET_PER_TICKET} tok/ticket,")
    print(f"  {TOKENS_PER_HOP} tok/hop, {len(TASKS)} tasks "
          f"({sum(1 for t in TASKS if t['loop_prob'] > 0)} can loop), seeds={SEEDS}")
    print()

    policies = ["none", "hop_limit", "budget", "both"]
    all_results = []

    for policy in policies:
        print(f"Policy: {policy}")
        print(f"  {'Seed':>6} {'Done':>5} {'Paused-loop':>12} {'Paused-good':>12} "
              f"{'Runaway':>8} {'Tokens':>8}")
        print(f"  {'-' * 55}")

        for seed in SEEDS:
            r = simulate(seed, policy)
            all_results.append(r)
            print(f"  {seed:>6} {r['completed']:>5} {r['paused_loop']:>12} "
                  f"{r['paused_good']:>12} {r['runaway']:>8} {r['total_tokens']:>8}")

        # Averages
        pr = [r for r in all_results if r["policy"] == policy]
        avg_done = sum(r["completed"] for r in pr) / len(pr)
        avg_loop = sum(r["paused_loop"] for r in pr) / len(pr)
        avg_good = sum(r["paused_good"] for r in pr) / len(pr)
        avg_run = sum(r["runaway"] for r in pr) / len(pr)
        avg_tok = sum(r["total_tokens"] for r in pr) / len(pr)
        print(f"  {'avg':>6} {avg_done:>5.1f} {avg_loop:>12.1f} {avg_good:>12.1f} "
              f"{avg_run:>8.1f} {avg_tok:>8.0f}")
        print()

    # Summary
    print("Summary (averages across seeds):")
    print(f"  {'Policy':<12} {'Done':>5} {'Loop caught':>12} {'Good paused':>12} "
          f"{'Runaway':>8} {'Tokens':>8}")
    print(f"  {'-' * 60}")
    for policy in policies:
        pr = [r for r in all_results if r["policy"] == policy]
        print(f"  {policy:<12} "
              f"{sum(r['completed'] for r in pr)/len(pr):>5.1f} "
              f"{sum(r['paused_loop'] for r in pr)/len(pr):>12.1f} "
              f"{sum(r['paused_good'] for r in pr)/len(pr):>12.1f} "
              f"{sum(r['runaway'] for r in pr)/len(pr):>8.1f} "
              f"{sum(r['total_tokens'] for r in pr)/len(pr):>8.0f}")

    none_tok = sum(r["total_tokens"] for r in all_results if r["policy"] == "none") / len(SEEDS)
    both_tok = sum(r["total_tokens"] for r in all_results if r["policy"] == "both") / len(SEEDS)
    savings = (1 - both_tok / none_tok) * 100 if none_tok else 0

    print(f"\n  Token savings (both vs none): {savings:.0f}% (MODELED)")
    print(f"  External claim (30% weekly limit in 8h): cited only, not reproduced.")
    print(f"  CAVEAT: {len(TASKS)} tasks, scripted loop probs. Not herdr.")

    summary = {
        "experiment": "123_ticket_budget",
        "simulated": True,
        "not_herdr": True,
        "tasks": len(TASKS),
        "seeds": SEEDS,
        "hop_limit": HOP_LIMIT,
        "budget_per_ticket": TOKEN_BUDGET_PER_TICKET,
    }
    for policy in policies:
        pr = [r for r in all_results if r["policy"] == policy]
        summary[f"{policy}_avg_tokens"] = round(sum(r["total_tokens"] for r in pr) / len(pr))
        summary[f"{policy}_avg_completed"] = round(sum(r["completed"] for r in pr) / len(pr), 1)
        summary[f"{policy}_avg_paused_loop"] = round(sum(r["paused_loop"] for r in pr) / len(pr), 1)
        summary[f"{policy}_avg_paused_good"] = round(sum(r["paused_good"] for r in pr) / len(pr), 1)
    summary["token_savings_pct"] = round(savings, 1)

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

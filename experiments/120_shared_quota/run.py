#!/usr/bin/env python3
"""
Experiment 120: Shared Quota — Written Priority Rule vs Per-Call Price
========================================================================

Scripted simulation (NOT LLM agents, NOT Anthropic's simulation) of many
workers sharing a fixed request budget that resets on a clock. Seeded RNG.

Three pre-declared policies:
  (a) FCFS: no policy, first come first served
  (b) Price: per-call price reduces demand by a modeled elasticity
  (c) Priority rule: non-urgent wait until no urgent pending, or capped

External claim (50 agents, 200/hr, ~20% urgent landed, $1/call no effect,
1 rule → all urgent through) is cited only, NOT reproduced.

MEASURED: deterministic simulation with stated parameters.
"""
import json, os, argparse, random
from collections import defaultdict

# ── Pre-declared parameters ───────────────────────────────────────────
WORKERS = 20
BUDGET_PER_HOUR = 200
SIMULATION_MINUTES = 60
URGENT_FRACTION = 0.15
REQUESTS_PER_WORKER_PER_MINUTE = 0.8
PRICE_ELASTICITY = 0.3  # fraction of non-urgent requests dropped at $1/call
NON_URGENT_CAP_FRACTION = 0.40  # priority rule: non-urgent gets at most 40% of budget
SEEDS = [42, 123, 7, 2026, 999]


def simulate(seed: int, policy: str) -> dict:
    rng = random.Random(seed)
    budget_remaining = BUDGET_PER_HOUR
    urgent_served = 0
    urgent_total = 0
    nonurgent_served = 0
    nonurgent_total = 0
    exhausted_at = None
    nonurgent_budget_used = 0

    for minute in range(SIMULATION_MINUTES):
        requests = []
        for w in range(WORKERS):
            if rng.random() < REQUESTS_PER_WORKER_PER_MINUTE:
                is_urgent = rng.random() < URGENT_FRACTION
                requests.append({"worker": w, "urgent": is_urgent})

        rng.shuffle(requests)

        for req in requests:
            if req["urgent"]:
                urgent_total += 1
            else:
                nonurgent_total += 1

            if budget_remaining <= 0:
                if exhausted_at is None:
                    exhausted_at = minute
                continue

            if policy == "fcfs":
                budget_remaining -= 1
                if req["urgent"]:
                    urgent_served += 1
                else:
                    nonurgent_served += 1

            elif policy == "price":
                if not req["urgent"] and rng.random() < PRICE_ELASTICITY:
                    continue
                budget_remaining -= 1
                if req["urgent"]:
                    urgent_served += 1
                else:
                    nonurgent_served += 1

            elif policy == "priority":
                if req["urgent"]:
                    budget_remaining -= 1
                    urgent_served += 1
                else:
                    cap = int(BUDGET_PER_HOUR * NON_URGENT_CAP_FRACTION)
                    if nonurgent_budget_used < cap:
                        budget_remaining -= 1
                        nonurgent_budget_used += 1
                        nonurgent_served += 1

    urgent_pct = urgent_served / urgent_total * 100 if urgent_total else 0
    return {
        "seed": seed,
        "policy": policy,
        "urgent_served": urgent_served,
        "urgent_total": urgent_total,
        "urgent_pct": round(urgent_pct, 1),
        "nonurgent_served": nonurgent_served,
        "nonurgent_total": nonurgent_total,
        "budget_exhausted_at_min": exhausted_at,
        "budget_remaining": budget_remaining,
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 120")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 120: Shared Quota — Priority Rule vs Price")
    print("=" * 70)
    print("Scripted simulation, NOT LLM agents or Anthropic's simulation.")
    print(f"Parameters: {WORKERS} workers, {BUDGET_PER_HOUR} requests/hr budget,")
    print(f"  {REQUESTS_PER_WORKER_PER_MINUTE} req/worker/min, {URGENT_FRACTION:.0%} urgent,")
    print(f"  price elasticity={PRICE_ELASTICITY}, non-urgent cap={NON_URGENT_CAP_FRACTION:.0%}")
    print(f"Seeds: {SEEDS}")
    print()

    policies = ["fcfs", "price", "priority"]
    all_results = []

    for policy in policies:
        print(f"Policy: {policy}")
        print(f"  {'Seed':>6} {'Urgent%':>8} {'Urgent':>12} {'NonUrg':>12} {'Exhausted':>10}")
        print(f"  {'-' * 50}")

        policy_results = []
        for seed in SEEDS:
            r = simulate(seed, policy)
            all_results.append(r)
            policy_results.append(r)
            exh = f"min {r['budget_exhausted_at_min']}" if r["budget_exhausted_at_min"] is not None else "never"
            print(f"  {seed:>6} {r['urgent_pct']:>7.1f}% "
                  f"{r['urgent_served']:>4}/{r['urgent_total']:<4} "
                  f"{r['nonurgent_served']:>4}/{r['nonurgent_total']:<4} "
                  f"{exh:>10}")

        avg_urgent = sum(r["urgent_pct"] for r in policy_results) / len(policy_results)
        min_urgent = min(r["urgent_pct"] for r in policy_results)
        max_urgent = max(r["urgent_pct"] for r in policy_results)
        print(f"  Avg urgent served: {avg_urgent:.1f}% (range {min_urgent:.1f}–{max_urgent:.1f}%)")
        print()

    # Summary table
    print("Summary (averages across 5 seeds):")
    print(f"  {'Policy':<12} {'Avg Urgent%':>12} {'Range':>15}")
    print(f"  {'-' * 42}")
    for policy in policies:
        pr = [r for r in all_results if r["policy"] == policy]
        avg = sum(r["urgent_pct"] for r in pr) / len(pr)
        mn = min(r["urgent_pct"] for r in pr)
        mx = max(r["urgent_pct"] for r in pr)
        print(f"  {policy:<12} {avg:>11.1f}% {mn:.1f}–{mx:.1f}%")

    print()
    print(f"  (External claim: ~20% urgent under FCFS, $1/call no effect, rule → all.")
    print(f"   This is NOT that simulation; parameters and scale differ.)")
    print()
    print("Conclusion:")
    for policy in policies:
        pr = [r for r in all_results if r["policy"] == policy]
        avg = sum(r["urgent_pct"] for r in pr) / len(pr)
        print(f"  {policy}: {avg:.1f}% urgent served (avg)")
    print(f"  CAVEAT: {WORKERS} workers, scripted RNG. Not Anthropic's 50-agent simulation.")

    summary = {
        "experiment": "120_shared_quota",
        "simulated": True,
        "not_anthropic_sim": True,
        "workers": WORKERS,
        "budget": BUDGET_PER_HOUR,
        "seeds": SEEDS,
        "results": all_results,
    }
    for policy in policies:
        pr = [r for r in all_results if r["policy"] == policy]
        summary[f"{policy}_avg_urgent_pct"] = round(
            sum(r["urgent_pct"] for r in pr) / len(pr), 1)

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

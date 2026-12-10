#!/usr/bin/env python3
"""
Experiment 121: Rulebook Growth and Caps
==========================================

Simulate an AGENTS.md-like rulebook where rules are appended and rarely
deleted. Pre-declared add and delete probabilities (stated, not copied
from external claims).

Compare: (a) uncapped, (b) cap of 15, oldest dropped, (c) 7-day expiry
unless marked 'kept', (d) cap + expiry.

SIMULATION of rule counts, NOT a measure of agent behavior.
tiktoken gpt-4o / o200k_base.
"""
import json, os, argparse, random


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# Pre-declared parameters
ADD_PROB_PER_DAY = 0.25     # probability of adding a rule each day
DELETE_PROB_PER_DAY = 0.02  # probability of deleting a random rule each day
KEEP_PROB = 0.15            # probability that a new rule is marked 'kept'
DAYS = 90
SEED = 42
RULE_CAP = 15
EXPIRY_DAYS = 7

RULE_TEMPLATES = [
    "Always run tests before marking done.",
    "Use conventional commits for all messages.",
    "Never commit directly to main; use feature branches.",
    "All new functions must have type hints.",
    "Do not add print statements in production code.",
    "Keep files under 300 lines; split if larger.",
    "Run npm run lint before pushing.",
    "Do not modify the migrations/ directory.",
    "Check for broken links before merging docs changes.",
    "Use parameterized queries; no string concatenation in SQL.",
    "Pin all dependency versions in requirements.txt.",
    "Add docstrings to all public classes and functions.",
    "Do not store secrets in code; use environment variables.",
    "Run the full test suite, not just changed tests.",
    "Update CHANGELOG.md for every user-facing change.",
    "Use ISO 8601 for all date formats.",
    "Compress images before committing to the repo.",
    "Do not use wildcard imports.",
    "Add error handling for all external API calls.",
    "Keep CSS in module files, not inline styles.",
]


def simulate_rulebook(policy: str, seed: int = SEED) -> list[dict]:
    """Simulate rulebook growth over DAYS days. Returns daily snapshots."""
    rng = random.Random(seed)
    rules = []
    next_id = 1
    snapshots = []

    for day in range(1, DAYS + 1):
        # Add a rule
        if rng.random() < ADD_PROB_PER_DAY:
            template = rng.choice(RULE_TEMPLATES)
            rule_text = f"Rule {next_id}: {template}"
            kept = rng.random() < KEEP_PROB
            rules.append({"id": next_id, "text": rule_text, "day_added": day,
                           "kept": kept})
            next_id += 1

        # Delete a random rule
        if rules and rng.random() < DELETE_PROB_PER_DAY:
            idx = rng.randint(0, len(rules) - 1)
            rules.pop(idx)

        # Apply policy
        if policy == "cap":
            while len(rules) > RULE_CAP:
                # Drop oldest non-kept, or oldest if all kept
                non_kept = [r for r in rules if not r["kept"]]
                if non_kept:
                    rules.remove(min(non_kept, key=lambda r: r["day_added"]))
                else:
                    rules.remove(min(rules, key=lambda r: r["day_added"]))

        elif policy == "expiry":
            rules = [r for r in rules
                     if r["kept"] or (day - r["day_added"]) <= EXPIRY_DAYS]

        elif policy == "cap_expiry":
            rules = [r for r in rules
                     if r["kept"] or (day - r["day_added"]) <= EXPIRY_DAYS]
            while len(rules) > RULE_CAP:
                non_kept = [r for r in rules if not r["kept"]]
                if non_kept:
                    rules.remove(min(non_kept, key=lambda r: r["day_added"]))
                else:
                    rules.remove(min(rules, key=lambda r: r["day_added"]))

        rulebook_text = "\n".join(r["text"] for r in rules)
        tokens = count_tokens(rulebook_text) if rules else 0
        kept_count = sum(1 for r in rules if r["kept"])

        snapshots.append({
            "day": day,
            "rule_count": len(rules),
            "kept_count": kept_count,
            "tokens": tokens,
        })

    return snapshots


def main():
    parser = argparse.ArgumentParser(description="Experiment 121")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken gpt-4o / o200k_base" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 121: Rulebook Growth and Caps")
    print("=" * 70)
    print("SIMULATION of rule counts, NOT a measure of agent behavior.")
    print(f"Parameters: add_prob={ADD_PROB_PER_DAY}, delete_prob={DELETE_PROB_PER_DAY},")
    print(f"  keep_prob={KEEP_PROB}, cap={RULE_CAP}, expiry={EXPIRY_DAYS} days,")
    print(f"  days={DAYS}, seed={SEED}")
    print(f"Token counting: {tok_label}")
    print(f"(External claim: added >1/5 sessions, deleted ~1/100; NOT our parameters.)")
    print()

    policies = ["uncapped", "cap", "expiry", "cap_expiry"]
    all_results = {}

    print(f"{'Policy':<14} {'Day 30':>8} {'Day 60':>8} {'Day 90':>8} "
          f"{'Tokens@90':>10} {'Kept@90':>8}")
    print("-" * 60)

    for policy in policies:
        snapshots = simulate_rulebook(policy)
        all_results[policy] = snapshots

        d30 = snapshots[29] if len(snapshots) >= 30 else snapshots[-1]
        d60 = snapshots[59] if len(snapshots) >= 60 else snapshots[-1]
        d90 = snapshots[-1]

        print(f"  {policy:<12} {d30['rule_count']:>6} {d60['rule_count']:>8} "
              f"{d90['rule_count']:>8} {d90['tokens']:>10} {d90['kept_count']:>8}")

    print()

    # Detailed day-by-day for key milestones
    print("Growth over time (rule count):")
    print(f"  {'Day':>4}", end="")
    for p in policies:
        print(f"  {p:>12}", end="")
    print()
    for day_idx in [0, 9, 19, 29, 44, 59, 74, 89]:
        if day_idx < DAYS:
            print(f"  {day_idx+1:>4}", end="")
            for p in policies:
                s = all_results[p][day_idx]
                print(f"  {s['rule_count']:>12}", end="")
            print()
    print()

    # Token comparison at day 90
    print("Tokens at day 90:")
    uncapped_tokens = all_results["uncapped"][-1]["tokens"]
    for p in policies:
        t = all_results[p][-1]["tokens"]
        savings = (1 - t / uncapped_tokens) * 100 if uncapped_tokens else 0
        print(f"  {p:<14} {t:>6} tokens ({savings:>5.1f}% vs uncapped)")
    print()

    # Kept rules survival
    print("'Kept' rules surviving at day 90:")
    for p in policies:
        kept = all_results[p][-1]["kept_count"]
        total = all_results[p][-1]["rule_count"]
        print(f"  {p:<14} {kept}/{total}")
    print()

    print("Conclusion:")
    for p in policies:
        s = all_results[p][-1]
        print(f"  {p}: {s['rule_count']} rules, {s['tokens']} tokens at day 90")
    print(f"  CAVEAT: Simulated add/delete probs, not real session data.")
    print(f"  External claim (>1/5 add, ~1/100 delete) differs from our parameters.")

    summary = {
        "experiment": "121_rulebook_growth",
        "simulated": True,
        "add_prob": ADD_PROB_PER_DAY,
        "delete_prob": DELETE_PROB_PER_DAY,
        "keep_prob": KEEP_PROB,
        "cap": RULE_CAP,
        "expiry_days": EXPIRY_DAYS,
        "days": DAYS,
        "seed": SEED,
    }
    for p in policies:
        s = all_results[p][-1]
        summary[f"{p}_rules_day90"] = s["rule_count"]
        summary[f"{p}_tokens_day90"] = s["tokens"]
        summary[f"{p}_kept_day90"] = s["kept_count"]

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

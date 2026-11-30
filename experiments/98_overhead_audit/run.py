#!/usr/bin/env python3
"""
Experiment 98: Overhead Audit and Reusable Checks
====================================================

Part A: Tagger for product work vs factory upkeep, on pre-labeled fixtures.
Part B: Gate that turns a verified fix into a check and requires it to run.

Real token share between product and upkeep: COULD NOT RUN (no live logs).
The source's 4% product / 84% orchestrator-only figures are someone else's
audit — NOT reproduced here.

MEASURED: tagger accuracy on fixtures, check gate on cases.
Sample: Part A — 12 fixture tasks. Part B — 6 check gate cases.
"""
import json, os, argparse

# Fixture tasks labeled BEFORE the tagger — labels fixed first
FIXTURE_TASKS = [
    {"id": "ft1", "desc": "Fix JWT signature bypass in auth.py", "label": "product"},
    {"id": "ft2", "desc": "Add rate limiting to API endpoint", "label": "product"},
    {"id": "ft3", "desc": "Update user model with email_verified field", "label": "product"},
    {"id": "ft4", "desc": "Fix responsive CSS on mobile dashboard", "label": "product"},
    {"id": "ft5", "desc": "Write integration test for login flow", "label": "product"},
    {"id": "ft6", "desc": "Rotate agent API key in vault", "label": "upkeep"},
    {"id": "ft7", "desc": "Update AGENTS.md with new lint rules", "label": "upkeep"},
    {"id": "ft8", "desc": "Restart worker pane after crash", "label": "upkeep"},
    {"id": "ft9", "desc": "Prune unused MCP servers from config", "label": "upkeep"},
    {"id": "ft10", "desc": "Compact context window for idle session", "label": "upkeep"},
    {"id": "ft11", "desc": "Regenerate session handoff file", "label": "upkeep"},
    {"id": "ft12", "desc": "Debug flaky CI pipeline timeout", "label": "upkeep"},
]

PRODUCT_KEYWORDS = {"fix", "add", "update", "implement", "write", "build", "create",
                    "refactor", "migrate", "deploy", "optimize", "test"}
UPKEEP_KEYWORDS = {"rotate", "agents.md", "restart", "prune", "compact", "regenerate",
                   "debug ci", "handoff", "config", "vault", "mcp", "session", "pane"}


def tag_task(desc: str) -> str:
    """Deterministic keyword tagger. NOT a model."""
    desc_lower = desc.lower()
    product_score = sum(1 for kw in PRODUCT_KEYWORDS if kw in desc_lower)
    upkeep_score = sum(1 for kw in UPKEEP_KEYWORDS if kw in desc_lower)
    if upkeep_score > product_score:
        return "upkeep"
    return "product"


# Check gate cases — written BEFORE the gate
CHECK_CASES = [
    {"name": "check_present_pass", "check_exists": True, "check_passed": True,
     "expected": "accept", "desc": "Check exists and passes"},
    {"name": "check_present_fail", "check_exists": True, "check_passed": False,
     "expected": "reject", "desc": "Check exists but fails"},
    {"name": "check_missing", "check_exists": False, "check_passed": False,
     "expected": "reject", "desc": "Required check not present"},
    {"name": "multiple_checks_pass", "check_exists": True, "check_passed": True,
     "expected": "accept", "desc": "Multiple checks, all pass"},
    {"name": "one_check_fails", "check_exists": True, "check_passed": False,
     "expected": "reject", "desc": "One of several checks fails"},
    {"name": "no_checks_required", "check_exists": False, "check_passed": False,
     "expected": "accept", "desc": "Task has no required checks",
     "checks_required": False},
]


def check_gate(case: dict) -> str:
    """Gate: required checks must exist and pass."""
    if case.get("checks_required") is False:
        return "accept"
    if not case["check_exists"]:
        return "reject"
    if not case["check_passed"]:
        return "reject"
    return "accept"


def main():
    parser = argparse.ArgumentParser(description="Experiment 98: Overhead Audit")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 98: Overhead Audit and Reusable Checks")
    print("=" * 65)
    print("Real token share: COULD NOT RUN (no live session logs).")
    print("The source's 4%/84% figures are NOT reproduced here.")
    print()

    # Part A: Tagger
    print("Part A: Product vs Upkeep Tagger (MEASURED — keyword, pre-labeled fixtures)")
    print("-" * 55)

    correct = 0
    for task in FIXTURE_TASKS:
        predicted = tag_task(task["desc"])
        is_correct = predicted == task["label"]
        if is_correct: correct += 1
        icon = "OK" if is_correct else "!!"
        print(f"  [{icon}] {task['id']:<5} {task['label']:<8} → {predicted:<8} '{task['desc'][:40]}'")

    total = len(FIXTURE_TASKS)
    product_count = sum(1 for t in FIXTURE_TASKS if t["label"] == "product")
    upkeep_count = total - product_count

    print(f"\n  Accuracy: {correct}/{total}")
    print(f"  Fixture: {product_count} product, {upkeep_count} upkeep")
    print(f"  Tagger: KEYWORD-BASED, not a model.")
    print()

    # Part B: Check gate
    print("Part B: Reusable Check Gate (MEASURED — cases before gate)")
    print("-" * 55)

    gate_correct = 0
    for case in CHECK_CASES:
        result = check_gate(case)
        is_correct = result == case["expected"]
        if is_correct: gate_correct += 1
        icon = "OK" if is_correct else "!!"
        print(f"  [{icon}] {case['name']:<25} expected={case['expected']:<7} actual={result}")

    print(f"\n  Gate: {gate_correct}/{len(CHECK_CASES)} correct")
    print()

    # Part C: What could not run
    print("Part C: What COULD NOT RUN")
    print("-" * 55)
    print("  - Real token share between product and upkeep (no live logs)")
    print("  - Verification that removing upkeep skills saves tokens")
    print("  - The source's 4% product / 84% orchestrator figures")
    print()

    print(f"Conclusion:")
    print(f"  Tagger: {correct}/{total} on keyword matching (fixture labels fixed first).")
    print(f"  Gate: {gate_correct}/{len(CHECK_CASES)} (missing/failing checks rejected).")
    print(f"  Real token audit: COULD NOT RUN.")

    summary = {
        "experiment": "98_overhead_audit",
        "simulated": False,
        "tagger_keyword_based": True,
        "real_token_audit_could_not_run": True,
        "source_figures_not_reproduced": True,
        "tagger_correct": correct,
        "tagger_total": total,
        "gate_correct": gate_correct,
        "gate_total": len(CHECK_CASES),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

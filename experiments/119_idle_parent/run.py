#!/usr/bin/env python3
"""
Experiment 119: Main Session Marked Idle While Subagents Still Work
=====================================================================

Fixture process trees / event logs: parent state + child states.
Compare two rules:
  (a) parent-only: status = parent state (baseline, reported herdr behavior)
  (b) composite: done only if parent idle AND no child still running

Pre-declared cases. Rex, herdr: COULD NOT RUN.

MEASURED: logic evaluation on pre-declared fixture event logs.
"""
import json, os, argparse


# Pre-declared cases. Expected ground truth written BEFORE rules were coded.
CASES = [
    {"id": "s1",
     "desc": "Parent idle, 2 children still running",
     "parent": "idle",
     "children": [
         {"name": "lint-worker", "state": "running"},
         {"name": "test-worker", "state": "running"},
     ],
     "expected_status": "working",
     "note": "Reported herdr behavior: would show idle (wrong)"},
    {"id": "s2",
     "desc": "Parent idle, all children done",
     "parent": "idle",
     "children": [
         {"name": "lint-worker", "state": "done"},
         {"name": "test-worker", "state": "done"},
     ],
     "expected_status": "done",
     "note": "Truly done"},
    {"id": "s3",
     "desc": "Parent busy, children running",
     "parent": "busy",
     "children": [
         {"name": "lint-worker", "state": "running"},
     ],
     "expected_status": "working",
     "note": "Still working"},
    {"id": "s4",
     "desc": "Parent busy, no children",
     "parent": "busy",
     "children": [],
     "expected_status": "working",
     "note": "Parent is doing work alone"},
    {"id": "s5",
     "desc": "Parent idle, one child orphaned (no exit event)",
     "parent": "idle",
     "children": [
         {"name": "build-worker", "state": "running"},
         {"name": "orphan-worker", "state": "unknown"},
     ],
     "expected_status": "working",
     "note": "Orphaned child: should not be ignored"},
    {"id": "s6",
     "desc": "Parent idle, child exited without close event",
     "parent": "idle",
     "children": [
         {"name": "deploy-worker", "state": "exited_no_close"},
     ],
     "expected_status": "unknown",
     "note": "Ambiguous: child exited but no close event"},
    {"id": "s7",
     "desc": "Parent idle, one child done, one still running",
     "parent": "idle",
     "children": [
         {"name": "lint-worker", "state": "done"},
         {"name": "test-worker", "state": "running"},
     ],
     "expected_status": "working",
     "note": "Not all children finished"},
    {"id": "s8",
     "desc": "Parent idle, no children ever spawned",
     "parent": "idle",
     "children": [],
     "expected_status": "done",
     "note": "Solo session, nothing else running"},
]


def rule_parent_only(case: dict) -> str:
    """Baseline: status = parent state only."""
    if case["parent"] == "idle":
        return "done"
    return "working"


def rule_composite(case: dict) -> str:
    """Composite: done only if parent idle AND no child still running."""
    if case["parent"] == "busy":
        return "working"

    children = case["children"]
    if not children:
        return "done" if case["parent"] == "idle" else "working"

    for child in children:
        if child["state"] in ("running", "unknown"):
            return "working"
        if child["state"] == "exited_no_close":
            return "unknown"

    return "done"


def main():
    parser = argparse.ArgumentParser(description="Experiment 119")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 119: Idle Parent While Subagents Work")
    print("=" * 70)
    print("Rex, herdr: COULD NOT RUN. Fixture event logs, not real sessions.")
    print()

    print("Cases (MEASURED — logic on pre-declared fixtures)")
    print("-" * 60)

    parent_correct = 0
    composite_correct = 0

    for case in CASES:
        p_status = rule_parent_only(case)
        c_status = rule_composite(case)

        p_ok = p_status == case["expected_status"]
        c_ok = c_status == case["expected_status"]
        if p_ok: parent_correct += 1
        if c_ok: composite_correct += 1

        c_icon = "OK" if c_ok else "!!"
        p_icon = "ok" if p_ok else "!!"

        children_str = ", ".join(f"{ch['name']}={ch['state']}" for ch in case["children"])
        if not children_str:
            children_str = "(none)"

        print(f"  [{c_icon}] {case['id']}: {case['desc'][:50]}")
        print(f"       parent={case['parent']}, children=[{children_str}]")
        print(f"       expected={case['expected_status']:<9} composite={c_status:<9} "
              f"parent-only={p_status:<9} [{p_icon}]")
        if case["note"]:
            print(f"       {case['note']}")
        print()

    print(f"  Composite rule:    {composite_correct}/{len(CASES)}")
    print(f"  Parent-only rule:  {parent_correct}/{len(CASES)} (baseline)")
    print()

    # Breakdown
    false_idle = sum(1 for c in CASES
                     if rule_parent_only(c) == "done" and c["expected_status"] != "done")
    print(f"  False-idle from parent-only: {false_idle} cases")
    print(f"  (Cases where parent is idle but children are still working)")
    print()

    print("  herdr, Rex: COULD NOT RUN.")
    print("  Rex it2 pane close behavior: COULD NOT RUN (nobody reported).")
    print()

    print("Conclusion:")
    print(f"  Composite: {composite_correct}/{len(CASES)} vs "
          f"parent-only {parent_correct}/{len(CASES)}.")
    print(f"  Parent-only gives {false_idle} false-idle decisions.")
    print(f"  CAVEAT: 8 fixture cases, logic evaluation. Real herdr/Rex status")
    print(f"  depends on IPC, event delivery, and process management details.")

    summary = {
        "experiment": "119_idle_parent",
        "simulated": False,
        "herdr_could_not_run": True,
        "rex_could_not_run": True,
        "composite_correct": composite_correct,
        "parent_only_correct": parent_correct,
        "total_cases": len(CASES),
        "false_idle_from_parent_only": false_idle,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

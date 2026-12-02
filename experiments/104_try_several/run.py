#!/usr/bin/env python3
"""
Experiment 104: Try Several, Keep the Winner + Fix Exp 100 Bug
================================================================

Part A: Fix the folder-overlap prefix bug from exp 100 and rerun.
Part B: Run a task as 2–3 isolated attempts on a real fixture repo,
test each, keep the passing one.

MEASURED: real git for overlap fix, real pytest for multi-attempt.
NOT herdr worktrees — labeled as separate temp checkouts.
"""
import json, os, sys, subprocess, shutil, tempfile, argparse
from pathlib import Path

SAMPLE_DIR = Path(__file__).parent.parent / "sample_codebase"


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True, check=check)


# ── Part A: Fix exp 100's folder-overlap bug ──────────────────────────

class FixedLaneRegistry:
    """Fixed version: uses path.startswith(dir + '/') for folder containment,
    not bare string prefix matching."""

    def __init__(self):
        self.lanes = {}

    def register(self, lane_id, declared_files, status="open"):
        self.lanes[lane_id] = {"files": set(declared_files), "status": status}

    def close(self, lane_id):
        if lane_id in self.lanes:
            self.lanes[lane_id]["status"] = "closed"

    def check_overlap(self, lane_id, actual_changed=None):
        if lane_id not in self.lanes:
            return {"overlap": False}

        my_files = set(actual_changed) if actual_changed else self.lanes[lane_id]["files"]
        undeclared = my_files - self.lanes[lane_id]["files"] if actual_changed else set()

        overlaps = []
        for other_id, other in self.lanes.items():
            if other_id == lane_id or other["status"] != "open":
                continue
            # File-level overlap
            common = my_files & other["files"]
            if common:
                overlaps.append({"lane": other_id, "files": sorted(common)})
                continue
            # Folder-level: only if one path is a DIRECTORY containing the other
            for my_f in my_files:
                for other_f in other["files"]:
                    if other_f.endswith("/") and my_f.startswith(other_f):
                        overlaps.append({"lane": other_id, "files": [f"{my_f} in {other_f}"]})
                    elif my_f.endswith("/") and other_f.startswith(my_f):
                        overlaps.append({"lane": other_id, "files": [f"{other_f} in {my_f}"]})

        return {
            "overlap": len(overlaps) > 0,
            "overlaps": overlaps,
            "has_undeclared": len(undeclared) > 0,
            "undeclared": sorted(undeclared),
        }


# Pairwise prefix-bug regression checks (each test sets up only 2 lanes)
EXP100_CHECKS = [
    {"name": "same_file_overlap",
     "lanes": [{"id": "X", "files": ["src/auth.py"]},
               {"id": "Y", "files": ["src/auth.py", "src/models.py"]}],
     "check_lane": "X", "expected_overlap": True,
     "desc": "Same file → overlap"},
    {"name": "different_files_same_dir",
     "lanes": [{"id": "X", "files": ["src/auth.py"]},
               {"id": "Y", "files": ["src/api.py"]}],
     "check_lane": "X", "expected_overlap": False,
     "desc": "Different files in src/ → NO overlap (prefix bug)"},
    {"name": "file_inside_declared_dir",
     "lanes": [{"id": "X", "files": ["src/auth.py"]},
               {"id": "Y", "files": ["src/"]}],
     "check_lane": "X", "expected_overlap": True,
     "desc": "File inside declared dir/ → overlap"},
    {"name": "dir_contains_file",
     "lanes": [{"id": "X", "files": ["src/"]},
               {"id": "Y", "files": ["src/api.py"]}],
     "check_lane": "X", "expected_overlap": True,
     "desc": "Dir contains other's file → overlap"},
    {"name": "completely_separate",
     "lanes": [{"id": "X", "files": ["src/auth.py"]},
               {"id": "Y", "files": ["tests/test_api.py"]}],
     "check_lane": "X", "expected_overlap": False,
     "desc": "Completely different paths → no overlap"},
    {"name": "closed_lane_ignored",
     "lanes": [{"id": "X", "files": ["src/auth.py"]},
               {"id": "Y", "files": ["src/auth.py"], "status": "closed"}],
     "check_lane": "X", "expected_overlap": False,
     "desc": "Closed lane ignored"},
]


# ── Part B: Multi-attempt on fixture repo ─────────────────────────────

ATTEMPTS = [
    {"name": "attempt-correct", "desc": "Apply the right fix",
     "fix": ("range(0, n + 1)", "range(1, n + 1)")},
    {"name": "attempt-wrong-1", "desc": "Wrong fix: range(2, n+1)",
     "fix": ("range(0, n + 1)", "range(2, n + 1)")},
    {"name": "attempt-wrong-2", "desc": "Wrong fix: range(0, n)",
     "fix": ("range(0, n + 1)", "range(0, n)")},
]

TASK = {"test": "test_factorial_basic", "desc": "Fix the factorial bug"}


def run_attempt(tmpdir, attempt, attempt_idx):
    """Run one attempt in an isolated temp checkout. NOT a herdr worktree."""
    checkout = os.path.join(tmpdir, f"checkout-{attempt_idx}")
    os.makedirs(checkout)
    shutil.copy(SAMPLE_DIR / "mathlib.py", os.path.join(checkout, "mathlib.py"))
    shutil.copy(SAMPLE_DIR / "test_mathlib.py", checkout)

    # Apply fix
    code = Path(os.path.join(checkout, "mathlib.py")).read_text()
    old, new = attempt["fix"]
    code = code.replace(old, new, 1)
    Path(os.path.join(checkout, "mathlib.py")).write_text(code)

    # Run test
    r = subprocess.run(
        [sys.executable, "-m", "pytest", f"test_mathlib.py::{TASK['test']}", "-x", "--tb=no", "-q"],
        capture_output=True, text=True, cwd=checkout)

    return {
        "name": attempt["name"],
        "desc": attempt["desc"],
        "passed": r.returncode == 0,
        "output": r.stdout.strip()[-100:],
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 104: Try Several")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 104: Try Several + Fix Exp 100 Bug")
    print("=" * 65)
    print()

    # Part A: Fix and rerun exp 100
    print("Part A: Fix Exp 100 Folder-Overlap Bug (MEASURED)")
    print("-" * 55)

    a_correct = 0
    for check in EXP100_CHECKS:
        registry = FixedLaneRegistry()
        for lane in check["lanes"]:
            registry.register(lane["id"], lane["files"], lane.get("status", "open"))
        result = registry.check_overlap(check["check_lane"])
        ok = result["overlap"] == check["expected_overlap"]
        if ok: a_correct += 1
        icon = "OK" if ok else "!!"
        flag = "OVERLAP" if result["overlap"] else "clean"
        print(f"  [{icon}] {check['name']:<30} → {flag:<8} {check['desc'][:45]}")

    print(f"\n  Fixed overlap check: {a_correct}/{len(EXP100_CHECKS)}")
    print(f"  (Exp 100 had a false positive on shared src/ prefix)")
    print()

    # Part B: Multi-attempt
    print("Part B: Multi-Attempt Task Execution (MEASURED — real pytest)")
    print("-" * 55)
    print("  Isolated temp checkouts, NOT herdr worktrees.")
    print(f"  Task: {TASK['desc']}")
    print(f"  Attempts: {len(ATTEMPTS)}")
    print()

    with tempfile.TemporaryDirectory() as tmpdir:
        attempt_results = []
        winner = None

        for i, attempt in enumerate(ATTEMPTS):
            r = run_attempt(tmpdir, attempt, i)
            attempt_results.append(r)
            icon = "PASS" if r["passed"] else "FAIL"
            print(f"  [{icon}] {r['name']:<20} {r['desc']}")
            if r["passed"] and winner is None:
                winner = r["name"]

    # Single-attempt baseline (just the first attempt)
    baseline = attempt_results[0]

    # Failure notes
    failed = [r for r in attempt_results if not r["passed"]]
    print()
    if winner:
        print(f"  Winner: {winner}")
    else:
        print(f"  No winner (all failed)")

    print(f"  Failed attempts: {len(failed)}")
    for f in failed:
        print(f"    {f['name']}: {f['desc']}")

    # Compare
    any_passed = any(r["passed"] for r in attempt_results)
    baseline_passed = baseline["passed"]

    print()
    print(f"  {'Metric':<35} {'Single (1st)':>12} {'Multi (3)':>12}")
    print(f"  {'-' * 61}")
    print(f"  {'Task passed':<35} {str(baseline_passed):>12} {str(any_passed):>12}")
    print(f"  {'Attempts run':<35} {'1':>12} {len(ATTEMPTS):>12}")
    print(f"  {'Winner selected':<35} {'n/a':>12} {winner or 'none':>12}")
    print()

    multi_better = any_passed and not baseline_passed

    print(f"Conclusion:")
    print(f"  Part A: Overlap fix {a_correct}/{len(EXP100_CHECKS)} (was 7/8 in exp 100).")
    print(f"  Part B: Multi-attempt finds a passing solution: {any_passed}.")
    print(f"  Baseline (single attempt): {baseline_passed}.")
    print(f"  Multi-attempt better than single: {multi_better}.")
    print(f"  CAVEAT: 3 attempts on 1 task. NOT herdr worktrees.")
    print(f"  A toy script that always passes would not be evidence.")

    summary = {
        "experiment": "104_try_several",
        "simulated": False,
        "not_herdr": True,
        "overlap_fix_correct": a_correct,
        "overlap_fix_total": len(EXP100_CHECKS),
        "attempts": len(ATTEMPTS),
        "any_passed": any_passed,
        "baseline_passed": baseline_passed,
        "winner": winner,
        "multi_better": multi_better,
        "failed_notes": [{"name": f["name"], "desc": f["desc"]} for f in failed],
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

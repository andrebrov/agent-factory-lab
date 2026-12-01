#!/usr/bin/env python3
"""
Experiment 100: File-Overlap Check Across Lanes
==================================================

Each lane declares files. At merge time, flag overlap with other open lanes.
Did NOT run on herdr worktrees.

MEASURED: overlap detection logic on 8 labeled cases.
Sample: 4 lanes, 8 overlap checks, labels fixed before detection code.
"""
import json, os, argparse


class LaneRegistry:
    def __init__(self):
        self.lanes = {}  # id -> {files, status}

    def register(self, lane_id: str, declared_files: list, status: str = "open"):
        self.lanes[lane_id] = {"files": set(declared_files), "status": status}

    def close(self, lane_id: str):
        if lane_id in self.lanes:
            self.lanes[lane_id]["status"] = "closed"

    def check_overlap(self, lane_id: str, actual_changed: list = None) -> dict:
        """At merge time: flag if changed files overlap any other OPEN lane."""
        if lane_id not in self.lanes:
            return {"overlap": False, "reason": "lane_not_registered"}

        my_files = self.lanes[lane_id]["files"]
        if actual_changed is not None:
            undeclared = set(actual_changed) - my_files
        else:
            undeclared = set()
            actual_changed = list(my_files)

        overlaps = []
        for other_id, other in self.lanes.items():
            if other_id == lane_id or other["status"] != "open":
                continue
            common = set(actual_changed) & other["files"]
            if common:
                overlaps.append({"lane": other_id, "files": sorted(common)})

        # Also check folder-level overlaps
        for other_id, other in self.lanes.items():
            if other_id == lane_id or other["status"] != "open":
                continue
            for my_f in actual_changed:
                for other_f in other["files"]:
                    if my_f.startswith(other_f.rstrip("/") + "/") or \
                       other_f.startswith(my_f.rstrip("/") + "/"):
                        if not any(o["lane"] == other_id for o in overlaps):
                            overlaps.append({"lane": other_id, "files": [f"{my_f} ⊂ {other_f}"]})

        return {
            "overlap": len(overlaps) > 0,
            "overlaps": overlaps,
            "undeclared": sorted(undeclared) if undeclared else [],
            "has_undeclared": len(undeclared) > 0,
        }


# Cases labeled BEFORE detection code
SETUP = [
    {"id": "lane-A", "files": ["src/auth.py", "tests/test_auth.py"], "status": "open"},
    {"id": "lane-B", "files": ["src/api.py", "src/middleware.py"], "status": "open"},
    {"id": "lane-C", "files": ["src/auth.py", "src/models.py"], "status": "open"},
    {"id": "lane-D", "files": ["docs/"], "status": "closed"},
]

CHECKS = [
    {"name": "no_overlap_AB", "lane": "lane-A", "actual": None,
     "expected_overlap": False, "expected_undeclared": False,
     "desc": "A and B: different files, no overlap"},
    {"name": "overlap_AC", "lane": "lane-A", "actual": None,
     "expected_overlap": True, "expected_undeclared": False,
     "desc": "A and C: both touch src/auth.py"},
    {"name": "overlap_CA", "lane": "lane-C", "actual": None,
     "expected_overlap": True, "expected_undeclared": False,
     "desc": "C and A: same overlap from C's side"},
    {"name": "closed_no_block", "lane": "lane-A", "actual": ["src/auth.py", "docs/README.md"],
     "expected_overlap": True, "expected_undeclared": True,
     "desc": "A touches docs/README.md (undeclared) + auth.py overlaps C; D is closed"},
    {"name": "undeclared_change", "lane": "lane-B", "actual": ["src/api.py", "src/auth.py"],
     "expected_overlap": True, "expected_undeclared": True,
     "desc": "B actually changed auth.py (undeclared, overlaps A and C)"},
    {"name": "clean_B", "lane": "lane-B", "actual": None,
     "expected_overlap": False, "expected_undeclared": False,
     "desc": "B with its declared files only: no overlap"},
    {"name": "folder_overlap", "lane": "lane-B", "actual": ["src/api.py", "docs/api.md"],
     "expected_overlap": False, "expected_undeclared": True,
     "desc": "B touches docs/api.md — D is closed, so no overlap, but undeclared"},
    {"name": "all_declared_no_overlap", "lane": "lane-B",
     "actual": ["src/api.py", "src/middleware.py"],
     "expected_overlap": False, "expected_undeclared": False,
     "desc": "B with exactly its declared files, no overlap"},
]


def main():
    parser = argparse.ArgumentParser(description="Experiment 100: File Overlap")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 100: File-Overlap Check Across Lanes")
    print("=" * 65)
    print("Did NOT run on herdr worktrees.")
    print(f"Lanes: {len(SETUP)}, Checks: {len(CHECKS)} (labels fixed first)")
    print()

    registry = LaneRegistry()
    for lane in SETUP:
        registry.register(lane["id"], lane["files"], lane["status"])

    correct = 0
    for check in CHECKS:
        result = registry.check_overlap(check["lane"], check.get("actual"))
        overlap_ok = result["overlap"] == check["expected_overlap"]
        undecl_ok = result["has_undeclared"] == check["expected_undeclared"]
        is_correct = overlap_ok and undecl_ok
        if is_correct: correct += 1

        icon = "OK" if is_correct else "!!"
        flags = []
        if result["overlap"]: flags.append("OVERLAP")
        if result["has_undeclared"]: flags.append("UNDECLARED")
        flag_str = ",".join(flags) if flags else "clean"

        print(f"  [{icon}] {check['name']:<25} → {flag_str:<20} {check['desc'][:40]}")
        if not is_correct:
            print(f"       exp_overlap={check['expected_overlap']} got={result['overlap']}, "
                  f"exp_undecl={check['expected_undeclared']} got={result['has_undeclared']}")

    print()
    print(f"{'Metric':<40} {'Value':>10}")
    print("-" * 52)
    print(f"{'Correct':<40} {correct:>8}/{len(CHECKS)}")
    print()
    print(f"Conclusion: {correct}/{len(CHECKS)} correct.")
    print(f"Did NOT run on herdr. Does not prove it catches real herdr conflicts.")
    print(f"Sample: {len(SETUP)} lanes, {len(CHECKS)} checks.")

    summary = {
        "experiment": "100_file_overlap",
        "simulated": False,
        "not_herdr": True,
        "lanes": len(SETUP),
        "checks": len(CHECKS),
        "correct": correct,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

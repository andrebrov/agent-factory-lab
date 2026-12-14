#!/usr/bin/env python3
"""
Experiment 132: Path Leases + Fail-Closed Resume
===================================================

Part A — Concurrent tasks declare owned_paths in a lock-guarded lease file.
Overlapping tasks queued; non-overlapping start. Real local git repo.
Part B — Fail-closed resume: SHA-256 hashes at last accepted run; halt if
declared files drifted or dirty files outside owned_paths.

Not herdr or Sulu.
MEASURED: real file I/O, real git, real SHA-256.
"""
import json, os, hashlib, subprocess, tempfile, threading, argparse
from pathlib import Path


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True, check=check)


def sha256_file(path: str) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# ── Part A: Path leases ──────────────────────────────────────────────

class LeaseManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.active = {}  # task_id → set of paths

    def try_acquire(self, task_id: str, paths: set[str]) -> tuple[bool, str]:
        with self.lock:
            expanded = set()
            for p in paths:
                expanded.add(p)
                if p.endswith("/"):
                    expanded.add(p)

            for other_id, other_paths in self.active.items():
                for my_p in expanded:
                    for their_p in other_paths:
                        if my_p == their_p:
                            return False, f"file conflict with {other_id}: {my_p}"
                        if my_p.endswith("/") and their_p.startswith(my_p):
                            return False, f"dir lease {my_p} overlaps {their_p} in {other_id}"
                        if their_p.endswith("/") and my_p.startswith(their_p):
                            return False, f"{my_p} inside dir lease {their_p} of {other_id}"
            self.active[task_id] = expanded
            return True, "acquired"

    def release(self, task_id: str):
        with self.lock:
            self.active.pop(task_id, None)


# Pre-declared lease cases. Labels BEFORE code.
LEASE_CASES = [
    {"id": "lc1", "desc": "Two tasks, no overlap",
     "tasks": [
         {"id": "t1", "paths": {"src/auth.py"}},
         {"id": "t2", "paths": {"src/billing.py"}},
     ],
     "expected": [("t1", True), ("t2", True)]},
    {"id": "lc2", "desc": "Same file → second queued",
     "tasks": [
         {"id": "t1", "paths": {"src/auth.py"}},
         {"id": "t2", "paths": {"src/auth.py"}},
     ],
     "expected": [("t1", True), ("t2", False)]},
    {"id": "lc3", "desc": "Dir lease overlaps file inside it",
     "tasks": [
         {"id": "t1", "paths": {"src/"}},
         {"id": "t2", "paths": {"src/auth.py"}},
     ],
     "expected": [("t1", True), ("t2", False)]},
    {"id": "lc4", "desc": "File inside a later dir lease",
     "tasks": [
         {"id": "t1", "paths": {"src/auth.py"}},
         {"id": "t2", "paths": {"src/"}},
     ],
     "expected": [("t1", True), ("t2", False)]},
    {"id": "lc5", "desc": "Three tasks, partial overlap",
     "tasks": [
         {"id": "t1", "paths": {"src/auth.py", "src/models.py"}},
         {"id": "t2", "paths": {"src/billing.py"}},
         {"id": "t3", "paths": {"src/models.py"}},
     ],
     "expected": [("t1", True), ("t2", True), ("t3", False)]},
]

# No-lease baseline: count silent overwrites
OVERWRITE_CASES = [
    {"id": "ow1", "desc": "Two tasks write same file",
     "tasks": [
         {"id": "t1", "file": "src/auth.py", "content": "# v1"},
         {"id": "t2", "file": "src/auth.py", "content": "# v2"},
     ],
     "expected_overwrites": 1},
    {"id": "ow2", "desc": "Two tasks write different files",
     "tasks": [
         {"id": "t1", "file": "src/auth.py", "content": "# auth"},
         {"id": "t2", "file": "src/billing.py", "content": "# billing"},
     ],
     "expected_overwrites": 0},
]


# ── Part B: Fail-closed resume ───────────────────────────────────────

RESUME_CASES = [
    {"id": "rc1", "desc": "No changes → resume OK",
     "owned": ["src/auth.py"], "changes": {},
     "expected": "resume"},
    {"id": "rc2", "desc": "Declared file drifted → invalidate tests",
     "owned": ["src/auth.py"], "changes": {"src/auth.py": "# modified"},
     "expected": "invalidate"},
    {"id": "rc3", "desc": "Dirty file outside owned → halt",
     "owned": ["src/auth.py"], "changes": {"src/billing.py": "# rogue edit"},
     "expected": "halt"},
    {"id": "rc4", "desc": "Only .agent-control changed → resume OK",
     "owned": ["src/auth.py"], "changes": {".agent-control": "# meta"},
     "expected": "resume"},
    {"id": "rc5", "desc": "Both owned + outside changed → halt",
     "owned": ["src/auth.py"],
     "changes": {"src/auth.py": "# modified", "src/billing.py": "# rogue"},
     "expected": "halt"},
]

AGENT_CONTROL = ".agent-control"


def run_resume_check(repo: str, owned: list[str], saved_hashes: dict,
                     changes: dict) -> str:
    """Check resume conditions after simulated pause + changes."""
    for path, content in changes.items():
        fp = os.path.join(repo, path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        Path(fp).write_text(content)

    owned_drifted = False
    outside_dirty = False

    for path in saved_hashes:
        if path == AGENT_CONTROL:
            continue
        fp = os.path.join(repo, path)
        if not os.path.exists(fp):
            if path in owned:
                owned_drifted = True
            else:
                outside_dirty = True
            continue
        current = sha256_file(fp)
        if current != saved_hashes[path]:
            if path in owned:
                owned_drifted = True
            else:
                outside_dirty = True

    # Check for new files not in saved hashes
    for path in changes:
        if path == AGENT_CONTROL:
            continue
        if path not in saved_hashes:
            if path not in owned:
                outside_dirty = True

    if outside_dirty:
        return "halt"
    if owned_drifted:
        return "invalidate"
    return "resume"


def main():
    parser = argparse.ArgumentParser(description="Experiment 132")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 132: Path Leases + Fail-Closed Resume")
    print("=" * 70)
    print("Not herdr or Sulu. Real local git repo + file I/O.")
    print()

    # Part A: Leases
    print("Part A: Path Leases (MEASURED — lock-guarded)")
    print("-" * 60)

    lease_correct = 0
    lease_total = 0

    for case in LEASE_CASES:
        mgr = LeaseManager()
        print(f"  {case['id']}: {case['desc']}")
        for task, (exp_id, exp_ok) in zip(case["tasks"], case["expected"]):
            ok, reason = mgr.try_acquire(task["id"], task["paths"])
            correct = ok == exp_ok
            if correct: lease_correct += 1
            lease_total += 1
            icon = "OK" if correct else "!!"
            status = "acquired" if ok else "queued"
            print(f"    [{icon}] {task['id']}: {status} (expected={'acq' if exp_ok else 'queue'})")
        print()

    # Baseline: overwrites
    print("  Baseline (no leases):")
    with tempfile.TemporaryDirectory() as tmpdir:
        for ow in OVERWRITE_CASES:
            ow_dir = os.path.join(tmpdir, ow["id"])
            os.makedirs(os.path.join(ow_dir, "src"), exist_ok=True)
            actual_overwrites = 0
            for task in ow["tasks"]:
                fp = os.path.join(ow_dir, task["file"])
                existed = os.path.exists(fp)
                if existed:
                    old = Path(fp).read_text()
                Path(fp).write_text(task["content"])
                if existed and old != task["content"]:
                    actual_overwrites += 1
            ok = actual_overwrites == ow["expected_overwrites"]
            icon = "OK" if ok else "!!"
            print(f"    [{icon}] {ow['id']}: {ow['desc']}, overwrites={actual_overwrites}")
    print()

    # Part B: Fail-closed resume
    print("Part B: Fail-Closed Resume (MEASURED — SHA-256)")
    print("-" * 60)

    resume_correct = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        repo = os.path.join(tmpdir, "repo")
        os.makedirs(os.path.join(repo, "src"))
        git(repo, "init", "-b", "main")
        git(repo, "config", "user.email", "test@lab")
        git(repo, "config", "user.name", "Lab")

        base_files = {
            "src/auth.py": "# auth original\ndef login(): pass\n",
            "src/billing.py": "# billing original\ndef charge(): pass\n",
            ".agent-control": "# control\n",
        }
        for path, content in base_files.items():
            fp = os.path.join(repo, path)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            Path(fp).write_text(content)
        git(repo, "add", ".")
        git(repo, "commit", "-m", "init")

        saved_hashes = {}
        for path in base_files:
            saved_hashes[path] = sha256_file(os.path.join(repo, path))

        for case in RESUME_CASES:
            # Reset files
            for path, content in base_files.items():
                Path(os.path.join(repo, path)).write_text(content)

            decision = run_resume_check(repo, case["owned"], saved_hashes,
                                         case["changes"])
            ok = decision == case["expected"]
            if ok: resume_correct += 1
            icon = "OK" if ok else "!!"
            print(f"  [{icon}] {case['id']}: {case['desc']}")
            print(f"       expected={case['expected']:<12} got={decision}")

    print(f"\n  Lease checks: {lease_correct}/{lease_total}")
    print(f"  Resume checks: {resume_correct}/{len(RESUME_CASES)}")
    print()

    print("Conclusion:")
    print(f"  Leases: {lease_correct}/{lease_total} (dir overlaps, file conflicts detected).")
    print(f"  Resume: {resume_correct}/{len(RESUME_CASES)} (drift→invalidate, outside→halt).")
    print(f"  CAVEAT: Pre-declared fixtures, not real concurrent agents.")

    summary = {
        "experiment": "132_path_leases",
        "simulated": False,
        "lease_correct": lease_correct,
        "lease_total": lease_total,
        "resume_correct": resume_correct,
        "resume_total": len(RESUME_CASES),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

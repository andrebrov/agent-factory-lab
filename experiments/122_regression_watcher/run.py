#!/usr/bin/env python3
"""
Experiment 122: Regression Watcher
====================================

Deterministic watcher SCRIPT (not an agent) on a local git repo with a
pre-declared sequence of commits: some introduce a fix, some later revert
or undo it, some are unrelated.

Watcher compares later diffs against earlier fix diffs (lines added by a
fix that a later commit removes) and flags candidate regressions.
Baseline: no watcher (or only test-suite check).

herdr: COULD NOT RUN.

MEASURED: real git diffs on a real local repo.
"""
import json, os, subprocess, tempfile, argparse
from pathlib import Path


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo] + list(args),
                       capture_output=True, text=True, check=check)
    return r.stdout.strip()


# Pre-declared commit sequence and ground truth
COMMITS = [
    {"id": "c1", "desc": "Initial: buggy factorial",
     "files": {"mathlib.py": (
         "def factorial(n):\n"
         "    if n < 0:\n"
         "        raise ValueError('n must be non-negative')\n"
         "    result = 1\n"
         "    for i in range(0, n + 1):  # BUG: starts at 0\n"
         "        result *= i\n"
         "    return result\n"
         "\n"
         "def add(a, b):\n"
         "    return a + b\n"
     )},
     "is_fix": False, "is_regression": False, "is_unrelated": False},
    {"id": "c2", "desc": "Fix: factorial range starts at 1",
     "files": {"mathlib.py": (
         "def factorial(n):\n"
         "    if n < 0:\n"
         "        raise ValueError('n must be non-negative')\n"
         "    result = 1\n"
         "    for i in range(1, n + 1):  # FIXED\n"
         "        result *= i\n"
         "    return result\n"
         "\n"
         "def add(a, b):\n"
         "    return a + b\n"
     )},
     "is_fix": True, "is_regression": False, "is_unrelated": False},
    {"id": "c3", "desc": "Unrelated: add docstring to add()",
     "files": {"mathlib.py": (
         "def factorial(n):\n"
         "    if n < 0:\n"
         "        raise ValueError('n must be non-negative')\n"
         "    result = 1\n"
         "    for i in range(1, n + 1):  # FIXED\n"
         "        result *= i\n"
         "    return result\n"
         "\n"
         "def add(a, b):\n"
         '    """Add two numbers."""\n'
         "    return a + b\n"
     )},
     "is_fix": False, "is_regression": False, "is_unrelated": True},
    {"id": "c4", "desc": "REGRESSION: revert factorial fix (back to 0)",
     "files": {"mathlib.py": (
         "def factorial(n):\n"
         "    if n < 0:\n"
         "        raise ValueError('n must be non-negative')\n"
         "    result = 1\n"
         "    for i in range(0, n + 1):  # accidentally reverted\n"
         "        result *= i\n"
         "    return result\n"
         "\n"
         "def add(a, b):\n"
         '    """Add two numbers."""\n'
         "    return a + b\n"
     )},
     "is_fix": False, "is_regression": True, "is_unrelated": False},
    {"id": "c5", "desc": "Unrelated: add subtract()",
     "files": {"mathlib.py": (
         "def factorial(n):\n"
         "    if n < 0:\n"
         "        raise ValueError('n must be non-negative')\n"
         "    result = 1\n"
         "    for i in range(0, n + 1):  # accidentally reverted\n"
         "        result *= i\n"
         "    return result\n"
         "\n"
         "def add(a, b):\n"
         '    """Add two numbers."""\n'
         "    return a + b\n"
         "\n"
         "def subtract(a, b):\n"
         "    return a - b\n"
     )},
     "is_fix": False, "is_regression": False, "is_unrelated": True},
    {"id": "c6", "desc": "Fix: add input validation to add()",
     "files": {"utils.py": (
         "def validate_number(x):\n"
         "    if not isinstance(x, (int, float)):\n"
         "        raise TypeError('expected a number')\n"
         "    return x\n"
     )},
     "is_fix": True, "is_regression": False, "is_unrelated": False},
    {"id": "c7", "desc": "REGRESSION: delete utils.py validation",
     "files": {"utils.py": (
         "# validation removed for simplicity\n"
     )},
     "is_fix": False, "is_regression": True, "is_unrelated": False},
]


def create_repo(tmpdir: str) -> tuple[str, list[str]]:
    """Create a git repo with the pre-declared commit sequence."""
    repo = os.path.join(tmpdir, "watched-repo")
    os.makedirs(repo)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@lab.local")
    git(repo, "config", "user.name", "Lab")

    shas = []
    for commit in COMMITS:
        for filename, content in commit["files"].items():
            filepath = os.path.join(repo, filename)
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            Path(filepath).write_text(content)
            git(repo, "add", filename)
        git(repo, "commit", "-m", commit["desc"], "--allow-empty")
        sha = git(repo, "rev-parse", "HEAD")
        shas.append(sha)

    return repo, shas


def get_diff_lines(repo: str, sha: str) -> dict:
    """Get added and removed lines for a commit."""
    diff_text = git(repo, "diff", f"{sha}~1", sha, check=False)
    if not diff_text:
        diff_text = git(repo, "diff", "--root", sha, check=False)

    added = set()
    removed = set()
    current_file = ""
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            content = line[1:].strip()
            if content:
                added.add((current_file, content))
        elif line.startswith("-") and not line.startswith("---"):
            content = line[1:].strip()
            if content:
                removed.add((current_file, content))

    return {"added": added, "removed": removed}


def watch_for_regressions(repo: str, shas: list[str]) -> list[dict]:
    """Watcher: compare later diffs against earlier fix diffs."""
    fix_lines = {}  # lines added by fixes

    flags = []
    for i, (commit, sha) in enumerate(zip(COMMITS, shas)):
        diff = get_diff_lines(repo, sha)

        if commit["is_fix"]:
            for line in diff["added"]:
                fix_lines[line] = {"fix_commit": commit["id"], "sha": sha}

        # Check if this commit removes lines that a previous fix added
        regression_evidence = []
        for removed_line in diff["removed"]:
            if removed_line in fix_lines:
                regression_evidence.append({
                    "line": removed_line,
                    "original_fix": fix_lines[removed_line]["fix_commit"],
                })

        is_flagged = len(regression_evidence) > 0
        flags.append({
            "commit_id": commit["id"],
            "desc": commit["desc"],
            "flagged_regression": is_flagged,
            "evidence_count": len(regression_evidence),
            "ground_truth": commit["is_regression"],
        })

    return flags


def main():
    parser = argparse.ArgumentParser(description="Experiment 122")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 122: Regression Watcher")
    print("=" * 70)
    print("Deterministic SCRIPT watcher, NOT an agent. herdr: COULD NOT RUN.")
    print()

    with tempfile.TemporaryDirectory() as tmpdir:
        repo, shas = create_repo(tmpdir)

        print(f"Repo created with {len(COMMITS)} commits.")
        print()

        # Run watcher
        print("Watcher Results (MEASURED — real git diffs)")
        print("-" * 60)

        flags = watch_for_regressions(repo, shas)

        watcher_correct = 0
        baseline_correct = 0

        for f in flags:
            w_ok = f["flagged_regression"] == f["ground_truth"]
            if w_ok: watcher_correct += 1

            # Baseline: no watcher (never flags anything)
            b_ok = False == f["ground_truth"]
            if b_ok: baseline_correct += 1

            icon = "OK" if w_ok else "!!"
            flag_str = "REGRESS" if f["flagged_regression"] else "clean"
            truth_str = "REGRESS" if f["ground_truth"] else "clean"
            print(f"  [{icon}] {f['commit_id']}: {f['desc'][:45]:<47}")
            print(f"       truth={truth_str:<8} watcher={flag_str:<8} "
                  f"evidence={f['evidence_count']}")

    print()

    # Score
    true_pos = sum(1 for f in flags if f["flagged_regression"] and f["ground_truth"])
    false_pos = sum(1 for f in flags if f["flagged_regression"] and not f["ground_truth"])
    true_neg = sum(1 for f in flags if not f["flagged_regression"] and not f["ground_truth"])
    false_neg = sum(1 for f in flags if not f["flagged_regression"] and f["ground_truth"])

    print(f"  Watcher: {watcher_correct}/{len(flags)} correct")
    print(f"    True positives:  {true_pos} (regressions caught)")
    print(f"    False positives: {false_pos} (clean commits flagged)")
    print(f"    True negatives:  {true_neg} (clean correctly passed)")
    print(f"    False negatives: {false_neg} (regressions missed)")
    print()
    print(f"  Baseline (no watcher): {baseline_correct}/{len(flags)} correct")
    print(f"    (Never flags anything → misses all {true_pos + false_neg} regressions)")
    print()

    precision = true_pos / (true_pos + false_pos) if (true_pos + false_pos) else 0
    recall = true_pos / (true_pos + false_neg) if (true_pos + false_neg) else 0

    print(f"  Precision: {precision:.0%}")
    print(f"  Recall:    {recall:.0%}")
    print()
    print("Conclusion:")
    print(f"  Watcher: {watcher_correct}/{len(flags)}, precision={precision:.0%}, "
          f"recall={recall:.0%}.")
    print(f"  Baseline: {baseline_correct}/{len(flags)} (misses all regressions).")
    print(f"  CAVEAT: 7 commits, 2 regressions. Script watcher, not an agent.")
    print(f"  Real regressions can be semantic (behavior change without line revert).")

    summary = {
        "experiment": "122_regression_watcher",
        "simulated": False,
        "herdr_could_not_run": True,
        "watcher_correct": watcher_correct,
        "total_commits": len(flags),
        "true_positives": true_pos,
        "false_positives": false_pos,
        "true_negatives": true_neg,
        "false_negatives": false_neg,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "baseline_correct": baseline_correct,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

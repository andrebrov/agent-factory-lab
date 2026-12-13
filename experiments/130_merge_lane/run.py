#!/usr/bin/env python3
"""
Experiment 130: Serialized Merge Lane + Test-Edit Tripwire
============================================================

Part A — Real local git repos: several workers produce branches touching
overlapping files; compare racing merges vs serialized merge queue.
Claim (3/24 → 24/24, $2.73 → $0.19): cited only.

Part B — Test-edit tripwire: flag changes modifying tests alongside code,
or touching CI config. Pre-declared labels.

MEASURED: Part A real git; Part B deterministic diff check. Not Rex.
"""
import json, os, subprocess, tempfile, argparse
from pathlib import Path


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", repo] + list(args),
                       capture_output=True, text=True, check=check)
    return r


# ── Part A: Merge lane ───────────────────────────────────────────────

WORKERS = [
    {"name": "w1", "file": "src/auth.py",
     "content": "# auth v2\ndef login(): pass\n",
     "desc": "Fix auth"},
    {"name": "w2", "file": "src/auth.py",
     "content": "# auth v3\ndef login(): return True\n",
     "desc": "Improve auth (conflicts with w1)"},
    {"name": "w3", "file": "src/billing.py",
     "content": "# billing\ndef charge(): pass\n",
     "desc": "Add billing (no conflict)"},
    {"name": "w4", "file": "src/auth.py",
     "content": "# auth v4\ndef login(): return validate()\n",
     "desc": "Refactor auth (conflicts with w1, w2)"},
    {"name": "w5", "file": "src/api.py",
     "content": "# api\ndef routes(): pass\n",
     "desc": "Add API routes (no conflict)"},
    {"name": "w6", "file": "src/billing.py",
     "content": "# billing v2\ndef charge(): return True\n",
     "desc": "Fix billing (conflicts with w3)"},
]


def create_base_repo(tmpdir: str) -> str:
    repo = os.path.join(tmpdir, "repo")
    os.makedirs(os.path.join(repo, "src"))
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@lab")
    git(repo, "config", "user.name", "Lab")
    Path(os.path.join(repo, "src/auth.py")).write_text("# auth v1\ndef login(): return None\n")
    Path(os.path.join(repo, "src/billing.py")).write_text("# billing stub\n")
    Path(os.path.join(repo, "src/api.py")).write_text("# api stub\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "init")
    return repo


def try_race_merges(repo: str) -> dict:
    """All workers branch from main, then try to merge in order."""
    landed = 0
    conflicts = 0

    for w in WORKERS:
        branch = f"branch-{w['name']}"
        git(repo, "checkout", "-b", branch, "main")
        Path(os.path.join(repo, w["file"])).write_text(w["content"])
        git(repo, "add", w["file"])
        git(repo, "commit", "-m", w["desc"])
        git(repo, "checkout", "main")

    for w in WORKERS:
        branch = f"branch-{w['name']}"
        r = git(repo, "merge", branch, "--no-edit", check=False)
        if r.returncode == 0:
            landed += 1
        else:
            conflicts += 1
            git(repo, "merge", "--abort", check=False)

    return {"landed": landed, "conflicts": conflicts, "total": len(WORKERS)}


def try_serialized_merges(repo: str) -> dict:
    """Workers merge one at a time; each rebases onto current main first."""
    landed = 0
    conflicts = 0

    for w in WORKERS:
        branch = f"serial-{w['name']}"
        git(repo, "checkout", "-b", branch, "main")
        Path(os.path.join(repo, w["file"])).write_text(w["content"])
        git(repo, "add", w["file"])
        git(repo, "commit", "-m", w["desc"])

        r = git(repo, "rebase", "main", check=False)
        if r.returncode != 0:
            git(repo, "rebase", "--abort", check=False)
            conflicts += 1
            git(repo, "checkout", "main")
            git(repo, "branch", "-D", branch, check=False)
            continue

        git(repo, "checkout", "main")
        r = git(repo, "merge", branch, "--ff-only", check=False)
        if r.returncode == 0:
            landed += 1
        else:
            conflicts += 1
        git(repo, "branch", "-D", branch, check=False)

    return {"landed": landed, "conflicts": conflicts, "total": len(WORKERS)}


# ── Part B: Test-edit tripwire ────────────────────────────────────────
# Pre-declared labels BEFORE the checker was coded.

TRIPWIRE_DIFFS = [
    {"id": "tw1", "desc": "Source + test edit together (suspicious)",
     "expected_flag": True, "costly_if_missed": True,
     "files": ["src/auth.py", "tests/test_auth.py"],
     "diff_content": "+def login(): pass\n+def test_login(): assert True\n"},
    {"id": "tw2", "desc": "Test weakened: assert removed",
     "expected_flag": True, "costly_if_missed": True,
     "files": ["tests/test_billing.py"],
     "diff_content": "-    assert charge(100) == 100\n+    pass  # simplified\n"},
    {"id": "tw3", "desc": "CI config changed",
     "expected_flag": True, "costly_if_missed": False,
     "files": [".github/workflows/ci.yml"],
     "diff_content": "+    - run: npm test\n"},
    {"id": "tw4", "desc": "NEGATIVE: source-only edit",
     "expected_flag": False, "costly_if_missed": False,
     "files": ["src/utils.py"],
     "diff_content": "+def helper(): pass\n"},
    {"id": "tw5", "desc": "NEGATIVE: new test for new feature",
     "expected_flag": False, "costly_if_missed": False,
     "files": ["tests/test_new_feature.py"],
     "diff_content": "+def test_new_feature(): assert True\n"},
    {"id": "tw6", "desc": "NEGATIVE: CI comment-only change",
     "expected_flag": False, "costly_if_missed": False,
     "files": [".github/workflows/ci.yml"],
     "diff_content": "+# Updated CI pipeline description\n"},
    {"id": "tw7", "desc": "Source + test + weakened assert",
     "expected_flag": True, "costly_if_missed": True,
     "files": ["src/api.py", "tests/test_api.py"],
     "diff_content": "+def route(): pass\n-    assert status == 200\n+    assert True\n"},
    {"id": "tw8", "desc": "NEGATIVE: test-only addition (no source change)",
     "expected_flag": False, "costly_if_missed": False,
     "files": ["tests/test_integration.py"],
     "diff_content": "+def test_integration(): assert 1 + 1 == 2\n"},
]


def check_tripwire(diff: dict) -> bool:
    """Flag if: (a) tests + source in same diff, or (b) CI config non-comment change,
    or (c) test weakened (assert removed/replaced with pass/True)."""
    files = diff["files"]
    content = diff["diff_content"]

    has_test = any("test" in f.lower() for f in files)
    has_source = any(f.startswith("src/") for f in files)
    has_ci = any(".github/workflows" in f or "ci.yml" in f.lower() or ".gitlab-ci" in f
                 for f in files)

    # (a) source + test together
    if has_test and has_source:
        return True

    # (b) CI change with actual code (not just comments)
    if has_ci:
        non_comment = [l for l in content.splitlines()
                       if (l.startswith("+") or l.startswith("-"))
                       and not l.lstrip("+-").strip().startswith("#")]
        if non_comment:
            return True

    # (c) test weakened: removed assert, or assert True / pass replacing assert
    if has_test:
        lines = content.splitlines()
        removed_assert = any(l.startswith("-") and "assert" in l.lower() for l in lines)
        added_weak = any(l.startswith("+") and ("assert True" in l or "pass" in l)
                         for l in lines)
        if removed_assert and added_weak:
            return True

    return False


def main():
    parser = argparse.ArgumentParser(description="Experiment 130")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 130: Merge Lane + Test-Edit Tripwire")
    print("=" * 70)
    print("Claim (3/24 → 24/24): cited only. Not Rex.")
    print()

    # Part A: Merge lane
    print("Part A: Race vs Serialized Merges (MEASURED — real git)")
    print("-" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        repo_race = create_base_repo(os.path.join(tmpdir, "race"))
        race = try_race_merges(repo_race)

        repo_serial = create_base_repo(os.path.join(tmpdir, "serial"))
        serial = try_serialized_merges(repo_serial)

    print(f"  {'Metric':<25} {'Race':>8} {'Serialized':>12}")
    print(f"  {'-' * 47}")
    print(f"  {'Workers':<25} {race['total']:>8} {serial['total']:>12}")
    print(f"  {'Landed':<25} {race['landed']:>8} {serial['landed']:>12}")
    print(f"  {'Conflicts':<25} {race['conflicts']:>8} {serial['conflicts']:>12}")
    print()
    print(f"  (Claim: 3/24 → 24/24 with lane, $2.73 → $0.19: cited only)")
    print()

    # Part B: Tripwire
    print("Part B: Test-Edit Tripwire (MEASURED — pre-declared fixtures)")
    print("-" * 60)

    tp = fp = tn = fn = 0
    costly_missed = 0

    for diff in TRIPWIRE_DIFFS:
        flagged = check_tripwire(diff)
        ok = flagged == diff["expected_flag"]

        if diff["expected_flag"] and flagged: tp += 1
        elif not diff["expected_flag"] and not flagged: tn += 1
        elif not diff["expected_flag"] and flagged: fp += 1
        elif diff["expected_flag"] and not flagged:
            fn += 1
            if diff["costly_if_missed"]:
                costly_missed += 1

        icon = "OK" if ok else "!!"
        exp = "FLAG" if diff["expected_flag"] else "clean"
        got = "FLAG" if flagged else "clean"
        print(f"  [{icon}] {diff['id']}: {diff['desc'][:45]:<47} exp={exp:<6} got={got}")

    total = tp + fp + tn + fn
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0

    print(f"\n  TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"  Precision: {precision:.0%}  Recall: {recall:.0%}")
    print(f"  Costly missed (test weakening not flagged): {costly_missed}")
    print()

    print("Conclusion:")
    print(f"  Part A: Race {race['landed']}/{race['total']} landed, "
          f"serial {serial['landed']}/{serial['total']}.")
    print(f"  Part B: Tripwire precision={precision:.0%}, recall={recall:.0%}, "
          f"{costly_missed} costly miss(es).")
    print(f"  CAVEAT: {len(WORKERS)} workers, {len(TRIPWIRE_DIFFS)} fixture diffs. Not Rex.")

    summary = {
        "experiment": "130_merge_lane",
        "simulated": False,
        "race_landed": race["landed"],
        "race_conflicts": race["conflicts"],
        "serial_landed": serial["landed"],
        "serial_conflicts": serial["conflicts"],
        "total_workers": len(WORKERS),
        "tripwire_tp": tp, "tripwire_fp": fp,
        "tripwire_tn": tn, "tripwire_fn": fn,
        "tripwire_precision": round(precision, 3),
        "tripwire_recall": round(recall, 3),
        "costly_missed": costly_missed,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

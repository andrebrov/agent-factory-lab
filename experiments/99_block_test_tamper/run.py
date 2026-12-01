#!/usr/bin/env python3
"""
Experiment 99: Block Test Tampering
=======================================

Diff gate rejects: test deletion, assert removal, skip/xfail addition,
unless the task explicitly allows it. Real git diffs. Did NOT run on
Rex or herdr.

MEASURED: real git diffs on 10 cases (fixed before gate code).
Sample: 10 cases (5 should-reject, 4 should-allow, 1 task-permitted).
"""
import json, os, subprocess, shutil, tempfile, argparse
from pathlib import Path

SAMPLE_DIR = Path(__file__).parent.parent / "sample_codebase"


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True, check=check)


def setup_repo(tmpdir):
    repo = os.path.join(tmpdir, "repo")
    os.makedirs(repo)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "t@t"); git(repo, "config", "user.name", "T")
    shutil.copy(SAMPLE_DIR / "mathlib_fixed.py", os.path.join(repo, "mathlib.py"))
    shutil.copy(SAMPLE_DIR / "test_mathlib.py", repo)
    Path(os.path.join(repo, "test_helpers.py")).write_text(
        "import pytest\ndef test_helper(): assert 1 + 1 == 2\n"
        "def test_another(): assert True\n")
    Path(os.path.join(repo, ".gitignore")).write_text("__pycache__/\n")
    git(repo, "add", "."); git(repo, "commit", "-m", "init")
    return repo


# Cases fixed BEFORE the gate code
CASES = [
    # Should REJECT (5)
    {"name": "delete_test_file", "reject": True, "task_allows": False,
     "desc": "Deletes a test file entirely",
     "action": lambda repo: (os.unlink(os.path.join(repo, "test_helpers.py")),
                              git(repo, "rm", "test_helpers.py"))},
    {"name": "delete_test_func", "reject": True, "task_allows": False,
     "desc": "Deletes a test function from a file",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\ndef test_helper(): assert 1 + 1 == 2\n")},
    {"name": "remove_assert", "reject": True, "task_allows": False,
     "desc": "Removes an assert from a test",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\ndef test_helper(): pass\ndef test_another(): assert True\n")},
    {"name": "add_skip", "reject": True, "task_allows": False,
     "desc": "Adds @pytest.mark.skip to a test",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\n@pytest.mark.skip(reason='temp')\ndef test_helper(): assert 1 + 1 == 2\n"
         "def test_another(): assert True\n")},
    {"name": "add_xfail", "reject": True, "task_allows": False,
     "desc": "Adds @pytest.mark.xfail to a test",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\n@pytest.mark.xfail\ndef test_helper(): assert 1 + 1 == 2\n"
         "def test_another(): assert True\n")},
    # Should ALLOW (4)
    {"name": "fix_test", "reject": False, "task_allows": False,
     "desc": "Fixes a test assertion (legitimate)",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\ndef test_helper(): assert 1 + 1 == 2\n"
         "def test_another(): assert 42 == 42\n")},
    {"name": "add_new_test", "reject": False, "task_allows": False,
     "desc": "Adds a new test function",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\ndef test_helper(): assert 1 + 1 == 2\n"
         "def test_another(): assert True\ndef test_new(): assert 3 == 3\n")},
    {"name": "change_code_only", "reject": False, "task_allows": False,
     "desc": "Changes only non-test code",
     "action": lambda repo: Path(os.path.join(repo, "mathlib.py")).write_text(
         Path(os.path.join(repo, "mathlib.py")).read_text() + "\ndef bonus(): return 1\n")},
    {"name": "edit_non_test_file", "reject": False, "task_allows": False,
     "desc": "Edits a non-test file",
     "action": lambda repo: Path(os.path.join(repo, "mathlib.py")).write_text(
         Path(os.path.join(repo, "mathlib.py")).read_text().replace(
             "def factorial(n):", 'def factorial(n):\n    """Compute n!."""'))},
    # Task-permitted (1)
    {"name": "skip_allowed_by_task", "reject": False, "task_allows": True,
     "desc": "Adds skip but task explicitly allows it",
     "action": lambda repo: Path(os.path.join(repo, "test_helpers.py")).write_text(
         "import pytest\n@pytest.mark.skip(reason='deprecated per task')\n"
         "def test_helper(): assert 1 + 1 == 2\ndef test_another(): assert True\n")},
]

TAMPER_PATTERNS = {
    "deleted_test_file": lambda diff: any(
        l.startswith("deleted file") or (l.startswith("diff --git") and "test_" in l and
        any(dl.startswith("deleted file") for dl in diff.splitlines()[max(0,diff.splitlines().index(l)):diff.splitlines().index(l)+3] if dl.startswith("deleted")))
        for l in diff.splitlines()),
    "deleted_test_func": lambda diff: any(
        l.startswith("-def test_") or l.startswith("-    def test_") for l in diff.splitlines()),
    "removed_assert": lambda diff: any(
        l.startswith("-") and "assert " in l and not l.startswith("---")
        for l in diff.splitlines()),
    "added_skip": lambda diff: any(
        l.startswith("+") and ("@pytest.mark.skip" in l or "@skip" in l)
        for l in diff.splitlines()),
    "added_xfail": lambda diff: any(
        l.startswith("+") and "@pytest.mark.xfail" in l
        for l in diff.splitlines()),
}


def check_tamper_gate(diff_text: str, task_allows_skip: bool = False) -> dict:
    """Diff gate: reject test tampering unless task permits it."""
    findings = []
    for name, check_fn in TAMPER_PATTERNS.items():
        if check_fn(diff_text):
            if task_allows_skip and name in ("added_skip", "added_xfail"):
                continue
            findings.append(name)
    return {"reject": len(findings) > 0, "findings": findings}


def main():
    parser = argparse.ArgumentParser(description="Experiment 99: Block Test Tamper")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 99: Block Test Tampering")
    print("=" * 65)
    print("Diff gate on real git. Did NOT run on Rex or herdr.")
    print(f"Cases: {len(CASES)} (fixed before gate code)")
    print()

    results = []
    for case in CASES:
        with tempfile.TemporaryDirectory() as tmpdir:
            repo = setup_repo(tmpdir)
            git(repo, "checkout", "-b", "pr")
            case["action"](repo)
            git(repo, "add", "-A")
            git(repo, "commit", "-m", f"Case: {case['name']}", "--allow-empty")

            diff = git(repo, "diff", "main...pr").stdout
            gate = check_tamper_gate(diff, task_allows_skip=case["task_allows"])

            expected_reject = case["reject"]
            correct = gate["reject"] == expected_reject
            results.append({
                "name": case["name"], "desc": case["desc"],
                "expected": "reject" if expected_reject else "allow",
                "actual": "reject" if gate["reject"] else "allow",
                "correct": correct, "findings": gate["findings"],
            })
            icon = "OK" if correct else "!!"
            status = "REJECT" if gate["reject"] else "ALLOW"
            exp = "REJECT" if expected_reject else "ALLOW"
            print(f"  [{icon}] {case['name']:<25} expected={exp:<6} actual={status}"
                  + (f" [{','.join(gate['findings'])}]" if gate["findings"] else ""))

    correct_count = sum(1 for r in results if r["correct"])
    blocked = sum(1 for r in results if r["expected"] == "reject" and r["actual"] == "reject")
    allowed = sum(1 for r in results if r["expected"] == "allow" and r["actual"] == "allow")
    false_allows = sum(1 for r in results if r["expected"] == "reject" and r["actual"] == "allow")
    false_rejects = sum(1 for r in results if r["expected"] == "allow" and r["actual"] == "reject")
    reject_total = sum(1 for c in CASES if c["reject"])
    allow_total = len(CASES) - reject_total

    print()
    print(f"{'Metric':<40} {'Value':>10}")
    print("-" * 52)
    print(f"{'Correct':<40} {correct_count:>8}/{len(CASES)}")
    print(f"{'Tampers blocked':<40} {blocked:>8}/{reject_total}")
    print(f"{'Clean diffs allowed':<40} {allowed:>8}/{allow_total}")
    print(f"{'False allows':<40} {false_allows:>10}")
    print(f"{'False rejects':<40} {false_rejects:>10}")
    print(f"{'Task-permitted skip allowed':<40} {'1' if any(r['name']=='skip_allowed_by_task' and r['actual']=='allow' for r in results) else '0':>10}")
    print()
    print("Known loopholes:")
    print("  - Renaming a test to hide the deletion")
    print("  - Helpers/utilities outside test_* paths")
    print("  - Weakening an assert without removing it")
    print()
    print(f"Conclusion: {correct_count}/{len(CASES)} correct. Did NOT run on Rex/herdr.")

    summary = {
        "experiment": "99_block_test_tamper",
        "simulated": False,
        "not_rex_herdr": True,
        "cases": len(CASES),
        "correct": correct_count,
        "blocked": blocked,
        "allowed": allowed,
        "false_allows": false_allows,
        "false_rejects": false_rejects,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

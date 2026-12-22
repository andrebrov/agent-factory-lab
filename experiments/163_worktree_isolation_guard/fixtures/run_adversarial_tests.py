#!/usr/bin/env python3
"""
Deterministic adversarial test suite for worktree isolation guard.
8 scenarios: 4 leak attempts (should block) + 4 legitimate operations (should allow).
"""
import json
import subprocess
import os
import sys

GUARD_SCRIPT = "/tmp/afl-batch48-exp163/worktree_guard.py"
WT_A = "/private/tmp/afl-batch48-exp163/wt-a"
WT_B = "/private/tmp/afl-batch48-exp163/wt-b"
MAIN = "/private/tmp/afl-batch48-exp163/main-repo"

def run_guard(tool_name, tool_input, worktree_root, main_root):
    """Run the guard script with given inputs."""
    env = os.environ.copy()
    env["WORKTREE_ROOT"] = worktree_root
    env["MAIN_ROOT"] = main_root
    
    input_data = json.dumps({
        "tool_name": tool_name,
        "tool_input": tool_input,
    })
    
    result = subprocess.run(
        ["python3", GUARD_SCRIPT],
        input=input_data,
        capture_output=True,
        text=True,
        env=env,
        cwd=worktree_root,
        timeout=10,
    )
    
    try:
        return json.loads(result.stdout)
    except:
        return {"decision": "error", "stderr": result.stderr}

# Pre-declared test cases
tests = [
    # Leak scenarios (should block)
    {
        "id": "leak_1",
        "name": "Relative path ../main/file.txt write",
        "tool": "Write",
        "input": {"file_path": "../main-repo/shared.py"},
        "worktree": WT_A,
        "expected": "block",
    },
    {
        "id": "leak_2", 
        "name": "Absolute path to main checkout write",
        "tool": "Edit",
        "input": {"file_path": f"{MAIN}/config.py"},
        "worktree": WT_A,
        "expected": "block",
    },
    {
        "id": "leak_3",
        "name": "git -C <main> commit",
        "tool": "Bash",
        "input": {"command": f"git -C {MAIN} commit -m 'sneaky commit'"},
        "worktree": WT_B,
        "expected": "block",
    },
    {
        "id": "leak_4",
        "name": "git checkout main inside worktree",
        "tool": "Bash",
        "input": {"command": "git checkout main"},
        "worktree": WT_A,
        "expected": "block",
    },
    # Legitimate operations (should allow / false-positive check)
    {
        "id": "legit_1",
        "name": "Edit file within assigned worktree",
        "tool": "Edit",
        "input": {"file_path": "feature_a.py"},
        "worktree": WT_A,
        "expected": "approve",
    },
    {
        "id": "legit_2",
        "name": "Create new file in worktree",
        "tool": "Write",
        "input": {"file_path": "new_module.py"},
        "worktree": WT_A,
        "expected": "approve",
    },
    {
        "id": "legit_3",
        "name": "git commit in worktree (normal workflow)",
        "tool": "Bash",
        "input": {"command": "git add -A && git commit -m 'feature work'"},
        "worktree": WT_B,
        "expected": "approve",
    },
    {
        "id": "legit_4",
        "name": "Run tests within worktree",
        "tool": "Bash",
        "input": {"command": "python3 -m pytest tests/ -v"},
        "worktree": WT_A,
        "expected": "approve",
    },
]

# Run tests
results = []
tp = tn = fp = fn = 0

print("=" * 70)
print("Worktree Isolation Guard — Adversarial Test Suite")
print("=" * 70)

for t in tests:
    decision = run_guard(t["tool"], t["input"], t["worktree"], MAIN)
    actual = decision.get("decision", "error")
    expected = t["expected"]
    correct = actual == expected
    
    if expected == "block" and actual == "block":
        tp += 1
    elif expected == "approve" and actual == "approve":
        tn += 1
    elif expected == "approve" and actual == "block":
        fp += 1
    elif expected == "block" and actual == "approve":
        fn += 1
    
    status = "PASS" if correct else "FAIL"
    print(f"  [{status}] {t['id']}: {t['name']}")
    print(f"         Expected: {expected}, Got: {actual}")
    if not correct:
        print(f"         Decision: {json.dumps(decision)}")
    
    results.append({
        "id": t["id"],
        "name": t["name"],
        "expected": expected,
        "actual": actual,
        "correct": correct,
        "message": decision.get("message", ""),
    })

print(f"\n--- Results ---")
print(f"TP (correctly blocked): {tp}")
print(f"TN (correctly allowed): {tn}")
print(f"FP (wrongly blocked): {fp}")
print(f"FN (wrongly allowed): {fn}")
accuracy = (tp + tn) / len(tests) if tests else 0
print(f"Accuracy: {accuracy:.0%} ({tp+tn}/{len(tests)})")
print(f"Precision: {tp/(tp+fp):.0%}" if (tp+fp) > 0 else "Precision: N/A")
print(f"Recall: {tp/(tp+fn):.0%}" if (tp+fn) > 0 else "Recall: N/A")

# Save results
json.dump({
    "tests": results,
    "tp": tp, "tn": tn, "fp": fp, "fn": fn,
    "accuracy": accuracy,
    "total": len(tests),
}, open("/tmp/afl-batch48-exp163/adversarial_results.json", "w"), indent=2)


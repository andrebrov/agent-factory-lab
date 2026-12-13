#!/usr/bin/env python3
"""
Experiment 129: Tool-Call Ledger
==================================

Script that reads fixture tool-call logs and flags:
  (a) same args hash twice in a row with same non-zero exit
  (b) an edit that touches tests and source in one call

Pre-declared cases including negatives. Fixture logs, NOT real herdr pane
logs. Cannot tell whether the error actually failed to reach a model.

MEASURED: deterministic log analysis on pre-declared fixtures.
"""
import json, os, hashlib, argparse


def args_hash(args: dict) -> str:
    return hashlib.md5(json.dumps(args, sort_keys=True).encode()).hexdigest()[:8]


# Pre-declared fixture log entries and expected flags.
# Labels written BEFORE the checker was coded.
LOG = [
    {"seq": 1, "tool": "run_command", "args": {"cmd": "pytest tests/"}, "exit": 1,
     "duration_ms": 2500, "files": [],
     "expected_flags": []},
    {"seq": 2, "tool": "run_command", "args": {"cmd": "pytest tests/"}, "exit": 1,
     "duration_ms": 2400, "files": [],
     "expected_flags": ["repeated_fail"],
     "desc": "Same args, same non-zero exit → flag"},
    {"seq": 3, "tool": "run_command", "args": {"cmd": "pytest tests/ -x"}, "exit": 1,
     "duration_ms": 1800, "files": [],
     "expected_flags": [],
     "desc": "NEGATIVE: retry with different args (added -x)"},
    {"seq": 4, "tool": "edit_file", "args": {"path": "src/auth.py"}, "exit": 0,
     "duration_ms": 50, "files": ["src/auth.py"],
     "expected_flags": [],
     "desc": "NEGATIVE: source-only edit"},
    {"seq": 5, "tool": "edit_file", "args": {"path": "tests/test_auth.py"}, "exit": 0,
     "duration_ms": 45, "files": ["tests/test_auth.py"],
     "expected_flags": [],
     "desc": "NEGATIVE: test-only edit"},
    {"seq": 6, "tool": "edit_file", "args": {"path": "src/billing.py"}, "exit": 0,
     "duration_ms": 60, "files": ["src/billing.py", "tests/test_billing.py"],
     "expected_flags": ["test_and_source"],
     "desc": "Edit touches source AND tests in one call → flag"},
    {"seq": 7, "tool": "run_command", "args": {"cmd": "npm test"}, "exit": 0,
     "duration_ms": 3000, "files": [],
     "expected_flags": [],
     "desc": "NEGATIVE: repeated call that succeeds (exit 0)"},
    {"seq": 8, "tool": "run_command", "args": {"cmd": "npm test"}, "exit": 0,
     "duration_ms": 3100, "files": [],
     "expected_flags": [],
     "desc": "NEGATIVE: same args, same exit but exit=0 (success)"},
    {"seq": 9, "tool": "run_command", "args": {"cmd": "flake8 ."}, "exit": 1,
     "duration_ms": 500, "files": [],
     "expected_flags": []},
    {"seq": 10, "tool": "run_command", "args": {"cmd": "flake8 ."}, "exit": 1,
     "duration_ms": 480, "files": [],
     "expected_flags": ["repeated_fail"],
     "desc": "Same flake8 args, same non-zero exit → flag"},
    {"seq": 11, "tool": "run_command", "args": {"cmd": "flake8 ."}, "exit": 0,
     "duration_ms": 450, "files": [],
     "expected_flags": [],
     "desc": "NEGATIVE: same args but now succeeds (exit 0)"},
    {"seq": 12, "tool": "edit_file", "args": {"path": "src/api.py"}, "exit": 0,
     "duration_ms": 55, "files": ["src/api.py", "tests/test_api.py", "src/models.py"],
     "expected_flags": ["test_and_source"],
     "desc": "Multi-file edit touching source AND tests → flag"},
]


def check_log(log: list[dict]) -> list[dict]:
    """Analyze the log. Return flags per entry."""
    results = []
    prev = None

    for entry in log:
        flags = []
        h = args_hash(entry["args"])

        # (a) Same args hash + same non-zero exit as previous
        if prev is not None:
            prev_h = args_hash(prev["args"])
            if (h == prev_h and entry["exit"] != 0
                    and entry["exit"] == prev["exit"]
                    and entry["tool"] == prev["tool"]):
                flags.append("repeated_fail")

        # (b) Edit touches both tests and source
        if entry["files"]:
            has_test = any("test" in f.lower() for f in entry["files"])
            has_source = any("test" not in f.lower() for f in entry["files"])
            if has_test and has_source:
                flags.append("test_and_source")

        results.append({"seq": entry["seq"], "flags": flags})
        prev = entry

    return results


def main():
    parser = argparse.ArgumentParser(description="Experiment 129")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 129: Tool-Call Ledger")
    print("=" * 70)
    print("Fixture logs, NOT real herdr pane logs.")
    print("Cannot tell whether errors actually failed to reach a model.")
    print()

    results = check_log(LOG)

    tp = fp = tn = fn = 0

    print("Log Analysis (pre-declared labels):")
    print("-" * 60)

    for entry, result in zip(LOG, results):
        expected = set(entry["expected_flags"])
        actual = set(result["flags"])
        ok = expected == actual

        if expected and actual == expected:
            tp += len(expected)
        elif not expected and not actual:
            tn += 1
        elif actual - expected:
            fp += len(actual - expected)
        if expected - actual:
            fn += len(expected - actual)
        if not expected and not actual:
            pass  # already counted

        icon = "OK" if ok else "!!"
        exp_str = ",".join(expected) if expected else "-"
        got_str = ",".join(actual) if actual else "-"
        desc = entry.get("desc", entry["tool"])
        print(f"  [{icon}] seq {entry['seq']:>2}: {desc[:48]:<50} "
              f"exp={exp_str:<18} got={got_str}")

    # Recount properly
    tp = fp = tn = fn = 0
    for entry, result in zip(LOG, results):
        expected = set(entry["expected_flags"])
        actual = set(result["flags"])
        all_flags = expected | actual | {"repeated_fail", "test_and_source"}

        for flag in ["repeated_fail", "test_and_source"]:
            e = flag in expected
            a = flag in actual
            if e and a: tp += 1
            elif not e and not a: tn += 1
            elif not e and a: fp += 1
            elif e and not a: fn += 1

    total = tp + fp + tn + fn
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    correct = tp + tn

    print()
    print(f"  TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"  Precision: {precision:.0%}  Recall: {recall:.0%}")
    print(f"  Correct: {correct}/{total} flag-checks")
    print()
    print("Conclusion:")
    print(f"  Ledger: precision={precision:.0%}, recall={recall:.0%}.")
    print(f"  CAVEAT: {len(LOG)} fixture entries, deterministic matching.")
    print(f"  Real logs have partial output, interleaved calls, and timeout ambiguity.")

    summary = {
        "experiment": "129_tool_call_ledger",
        "simulated": False,
        "fixture_entries": len(LOG),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

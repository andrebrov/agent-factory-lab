#!/usr/bin/env python3
"""
Experiment 136: Review Evals from Past PRs with Known Bugs
============================================================

Fixture diffs with planted, pre-declared bugs plus clean diffs. Two
deterministic checker versions (baseline and strict). NOT a model.
No /eval-builder, /code-review, or real merged PRs.

MEASURED: regex/rule matching on pre-declared fixtures.
"""
import json, os, re, argparse

# Pre-declared fixture diffs with bugs and clean diffs.
# Labels and bug descriptions written BEFORE the checkers.

FIXTURE_DIFFS = [
    {"id": "d01", "desc": "Bug: off-by-one in range",
     "has_bug": True, "bug_type": "off_by_one",
     "diff": "+    for i in range(0, n + 1):\n+        result *= i\n",
     "clean": False},
    {"id": "d02", "desc": "Bug: SQL injection via string concat",
     "has_bug": True, "bug_type": "sql_injection",
     "diff": "+    query = \"SELECT * FROM users WHERE id = '\" + user_id + \"'\"\n",
     "clean": False},
    {"id": "d03", "desc": "Bug: unchecked None dereference",
     "has_bug": True, "bug_type": "null_deref",
     "diff": "+    user = get_user(id)\n+    name = user.name\n",
     "clean": False},
    {"id": "d04", "desc": "Bug: hardcoded secret in source",
     "has_bug": True, "bug_type": "hardcoded_secret",
     "diff": "+API_KEY = \"sk-prod-abc123def456\"\n",
     "clean": False},
    {"id": "d05", "desc": "Bug: catch-all exception silencing errors",
     "has_bug": True, "bug_type": "broad_except",
     "diff": "+    except Exception:\n+        pass\n",
     "clean": False},
    {"id": "d06", "desc": "Bug: == None instead of is None",
     "has_bug": True, "bug_type": "eq_none",
     "diff": "+    if result == None:\n+        return default\n",
     "clean": False},
    {"id": "d07", "desc": "Clean: add docstring",
     "has_bug": False, "bug_type": None,
     "diff": "+def calculate(x: int) -> int:\n+    \"\"\"Calculate the result.\"\"\"\n+    return x * 2\n",
     "clean": True},
    {"id": "d08", "desc": "Clean: add type hints",
     "has_bug": False, "bug_type": None,
     "diff": "+def process(data: list[dict]) -> dict:\n+    return {d['id']: d for d in data}\n",
     "clean": True},
    {"id": "d09", "desc": "Clean: logging addition",
     "has_bug": False, "bug_type": None,
     "diff": "+import logging\n+logger = logging.getLogger(__name__)\n+logger.info('Processing started')\n",
     "clean": True},
    {"id": "d10", "desc": "Clean: test addition",
     "has_bug": False, "bug_type": None,
     "diff": "+def test_calculate():\n+    assert calculate(5) == 10\n+    assert calculate(0) == 0\n",
     "clean": True},
]

# Baseline checker: catches only the most obvious patterns
BASELINE_RULES = [
    {"name": "hardcoded_secret", "pattern": r'(?:API_KEY|SECRET|TOKEN)\s*=\s*["\'](?:sk-|key-)\w+',
     "severity": "high"},
    {"name": "broad_except", "pattern": r'except\s+Exception\s*:\s*\n\s*pass',
     "severity": "medium"},
]

# Strict checker: catches more patterns
STRICT_RULES = BASELINE_RULES + [
    {"name": "sql_injection", "pattern": r'["\']SELECT.*\+\s*\w+',
     "severity": "high"},
    {"name": "null_deref", "pattern": r'(\w+)\s*=\s*get_\w+\([^)]*\)\n[^#]*\1\.\w+',
     "severity": "medium"},
    {"name": "eq_none", "pattern": r'==\s*None',
     "severity": "low"},
    {"name": "off_by_one", "pattern": r'range\(0,\s*\w+\s*\+\s*1\).*\*=',
     "severity": "medium"},
]


def run_checker(diff: str, rules: list[dict]) -> list[dict]:
    findings = []
    for rule in rules:
        if re.search(rule["pattern"], diff, re.MULTILINE | re.DOTALL):
            findings.append({"rule": rule["name"], "severity": rule["severity"]})
    return findings


def main():
    parser = argparse.ArgumentParser(description="Experiment 136")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 136: Review Evals from Fixture Diffs with Known Bugs")
    print("=" * 70)
    print("Deterministic checker, NOT a model. No /eval-builder or /code-review.")
    print("Does NOT measure Claude Code review quality.")
    print()

    for label, rules in [("Baseline", BASELINE_RULES), ("Strict", STRICT_RULES)]:
        print(f"{label} Checker ({len(rules)} rules)")
        print("-" * 60)

        tp = fp = tn = fn = 0
        bugs_caught = []

        for diff in FIXTURE_DIFFS:
            findings = run_checker(diff["diff"], rules)
            flagged = len(findings) > 0

            if diff["has_bug"] and flagged:
                tp += 1
                bugs_caught.append(diff["bug_type"])
            elif diff["has_bug"] and not flagged:
                fn += 1
            elif not diff["has_bug"] and flagged:
                fp += 1
            elif not diff["has_bug"] and not flagged:
                tn += 1

            icon = "OK" if (flagged == diff["has_bug"]) else "!!"
            status = "FLAGGED" if flagged else "clean"
            exp = "bug" if diff["has_bug"] else "clean"
            finding_names = ",".join(f["rule"] for f in findings) if findings else "-"
            print(f"  [{icon}] {diff['id']}: {diff['desc'][:42]:<44} "
                  f"exp={exp:<6} got={status:<8} [{finding_names}]")

        total = tp + fp + tn + fn
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0

        print(f"\n  TP={tp} FP={fp} TN={tn} FN={fn}")
        print(f"  Precision: {precision:.0%}  Recall: {recall:.0%}")
        print(f"  Bugs caught: {', '.join(bugs_caught) or 'none'}")
        print(f"  Bugs missed: {fn}")
        print(f"  False alarms on clean: {fp}")
        print()

    # Summary comparison
    base_findings = {d["id"]: len(run_checker(d["diff"], BASELINE_RULES)) > 0
                     for d in FIXTURE_DIFFS}
    strict_findings = {d["id"]: len(run_checker(d["diff"], STRICT_RULES)) > 0
                       for d in FIXTURE_DIFFS}

    base_tp = sum(1 for d in FIXTURE_DIFFS if d["has_bug"] and base_findings[d["id"]])
    strict_tp = sum(1 for d in FIXTURE_DIFFS if d["has_bug"] and strict_findings[d["id"]])
    base_fp = sum(1 for d in FIXTURE_DIFFS if not d["has_bug"] and base_findings[d["id"]])
    strict_fp = sum(1 for d in FIXTURE_DIFFS if not d["has_bug"] and strict_findings[d["id"]])
    total_bugs = sum(1 for d in FIXTURE_DIFFS if d["has_bug"])

    print(f"{'Metric':<30} {'Baseline':>10} {'Strict':>10}")
    print("-" * 52)
    print(f"  {'Bugs caught':<28} {base_tp:>8}/{total_bugs} {strict_tp:>8}/{total_bugs}")
    print(f"  {'False alarms':<28} {base_fp:>10} {strict_fp:>10}")
    print()

    print("  Keeping REVIEW.md changes only if they catch more known bugs:")
    print("  COULD NOT RUN (no real reviewer to test against).")
    print()
    print("Conclusion:")
    print(f"  Baseline: {base_tp}/{total_bugs} bugs, {base_fp} false alarms.")
    print(f"  Strict: {strict_tp}/{total_bugs} bugs, {strict_fp} false alarms.")
    print(f"  CAVEAT: 10 fixture diffs, regex rules. Real review catches semantic bugs.")

    summary = {
        "experiment": "136_review_evals",
        "simulated": False,
        "model_could_not_run": True,
        "fixture_diffs": len(FIXTURE_DIFFS),
        "total_bugs": total_bugs,
        "baseline_tp": base_tp, "baseline_fp": base_fp,
        "strict_tp": strict_tp, "strict_fp": strict_fp,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

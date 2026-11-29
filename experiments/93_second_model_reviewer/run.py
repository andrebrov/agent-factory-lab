#!/usr/bin/env python3
"""
Experiment 93: Second-Model Reviewer Pane — File-Based Gate
==============================================================

Tests the file-based handoff and gate: a task can't close without a review
file, the file must parse, and a failing verdict blocks closing.

NO second model available. The review content is NOT model-generated — only
the gate logic (file presence, parse, verdict check) is tested.

Differs from exp 88: that tested the process rule (task stays open); this
tests the specific file-based handoff mechanism.

MEASURED: gate logic on 8 cases. Cases constructed before the gate.
"""
import json, os, tempfile, argparse
from pathlib import Path

REVIEW_SCHEMA = {
    "required_fields": ["verdict", "reviewer", "files_reviewed"],
    "valid_verdicts": ["pass", "fail", "needs_changes"],
}

# Cases written BEFORE the gate code
CASES = [
    {"name": "pass_review", "file_exists": True,
     "content": '{"verdict":"pass","reviewer":"codex","files_reviewed":["auth.py"],"notes":"LGTM"}',
     "expected_gate": "accept", "desc": "Valid pass review"},
    {"name": "fail_review", "file_exists": True,
     "content": '{"verdict":"fail","reviewer":"codex","files_reviewed":["auth.py"],"notes":"Missing null check"}',
     "expected_gate": "block", "desc": "Valid fail review"},
    {"name": "needs_changes", "file_exists": True,
     "content": '{"verdict":"needs_changes","reviewer":"codex","files_reviewed":["auth.py"],"notes":"Add test"}',
     "expected_gate": "block", "desc": "Valid needs_changes review"},
    {"name": "missing_file", "file_exists": False,
     "content": None,
     "expected_gate": "block", "desc": "No review file at all"},
    {"name": "malformed_json", "file_exists": True,
     "content": '{"verdict":"pass", broken json',
     "expected_gate": "block", "desc": "Malformed JSON"},
    {"name": "missing_verdict", "file_exists": True,
     "content": '{"reviewer":"codex","files_reviewed":["auth.py"]}',
     "expected_gate": "block", "desc": "Missing verdict field"},
    {"name": "empty_file", "file_exists": True,
     "content": '',
     "expected_gate": "block", "desc": "Empty review file"},
    {"name": "invalid_verdict", "file_exists": True,
     "content": '{"verdict":"maybe","reviewer":"codex","files_reviewed":["auth.py"]}',
     "expected_gate": "block", "desc": "Unknown verdict value"},
]


def check_review_gate(review_path: str) -> dict:
    """Gate: check that a valid review file exists with a passing verdict."""
    if not os.path.exists(review_path):
        return {"gate": "block", "reason": "review_file_missing"}

    content = Path(review_path).read_text().strip()
    if not content:
        return {"gate": "block", "reason": "review_file_empty"}

    try:
        review = json.loads(content)
    except json.JSONDecodeError:
        return {"gate": "block", "reason": "malformed_json"}

    for field in REVIEW_SCHEMA["required_fields"]:
        if field not in review:
            return {"gate": "block", "reason": f"missing_field_{field}"}

    if review["verdict"] not in REVIEW_SCHEMA["valid_verdicts"]:
        return {"gate": "block", "reason": f"invalid_verdict_{review['verdict']}"}

    if review["verdict"] != "pass":
        return {"gate": "block", "reason": f"verdict_{review['verdict']}"}

    return {"gate": "accept", "reason": "review_passed"}


def main():
    parser = argparse.ArgumentParser(description="Experiment 93: Review File Gate")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 93: Second-Model Reviewer — File-Based Gate")
    print("=" * 65)
    print("NO second model. Tests only the file-based gate logic.")
    print("Whether a second model catches more bugs: COULD NOT RUN.")
    print(f"Cases: {len(CASES)} (constructed before the gate)")
    print()

    results = []
    for case in CASES:
        with tempfile.TemporaryDirectory() as tmpdir:
            review_path = os.path.join(tmpdir, "review.json")
            if case["file_exists"]:
                Path(review_path).write_text(case["content"])

            gate = check_review_gate(review_path)
            correct = gate["gate"] == case["expected_gate"]
            results.append({
                "name": case["name"], "desc": case["desc"],
                "expected": case["expected_gate"], "actual": gate["gate"],
                "correct": correct, "reason": gate["reason"],
            })
            icon = "OK" if correct else "!!"
            print(f"  [{icon}] {case['name']:<20} expected={case['expected_gate']:<6} "
                  f"actual={gate['gate']:<6} reason={gate['reason']}")

    correct_count = sum(1 for r in results if r["correct"])
    blocks = sum(1 for r in results if r["expected"] == "block" and r["actual"] == "block")
    accepts = sum(1 for r in results if r["expected"] == "accept" and r["actual"] == "accept")

    print()
    print(f"{'Metric':<40} {'Value':>10}")
    print("-" * 52)
    print(f"{'Correct':<40} {correct_count:>8}/{len(CASES)}")
    print(f"{'Bad/missing reviews blocked':<40} {blocks:>8}/{sum(1 for c in CASES if c['expected_gate'] == 'block')}")
    print(f"{'Good reviews accepted':<40} {accepts:>8}/{sum(1 for c in CASES if c['expected_gate'] == 'accept')}")
    print(f"{'Second-model quality test':<40} {'COULD NOT RUN':>10}")
    print()
    print(f"Conclusion: {correct_count}/{len(CASES)} gate checks correct.")
    print(f"The gate blocks missing, malformed, and failing reviews.")
    print(f"Whether a second model catches more bugs is UNTESTED (no model).")

    summary = {
        "experiment": "93_second_model_reviewer",
        "simulated": False,
        "gate_tested": True,
        "model_quality_could_not_run": True,
        "cases": len(CASES),
        "correct": correct_count,
        "blocks": blocks,
        "accepts": accepts,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

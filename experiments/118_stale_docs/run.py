#!/usr/bin/env python3
"""
Experiment 118: Stale Documentation vs Existing Code + Written Done-Check
===========================================================================

Part A — Deterministic checker for doc-vs-code convention disagreements on
fixture projects. Pre-declared which fixtures disagree and which agree.
Baseline: checker that only looks for the word "deprecated."

Part B — Extend experiment 116 repo-harness audit with done-check on
Flask, requests, weak fixture (re-check, not rerun of lint).

Whether the stale-doc sentence changes model behavior: COULD NOT RUN.
External claim (90.1%→3.2%) cited only.

MEASURED: regex/string checks on fixture projects, file checks on repos.
"""
import json, os, re, tempfile, argparse
from pathlib import Path


# ── Part A: Fixture projects ─────────────────────────────────────────
# Pre-declared BEFORE the checker was written.

FIXTURE_PROJECTS = [
    {"id": "p1",
     "desc": "Doc says single quotes, code uses double quotes",
     "expected_disagree": True,
     "doc": "# CLAUDE.md\n## Conventions\n- Use single quotes for all strings\n- Test with: pytest tests/\n",
     "code": {
         "main.py": 'name = "hello world"\nprint("done")\n',
         "utils.py": 'API_URL = "https://api.example.com"\n',
     }},
    {"id": "p2",
     "desc": "Doc says pytest, code actually uses unittest",
     "expected_disagree": True,
     "doc": "# README.md\n## Testing\nRun tests with: pytest tests/\n",
     "code": {
         "tests/test_main.py": "import unittest\nclass TestMain(unittest.TestCase):\n    def test_basic(self):\n        self.assertTrue(True)\n",
     }},
    {"id": "p3",
     "desc": "Doc says snake_case, code uses camelCase",
     "expected_disagree": True,
     "doc": "# AGENTS.md\n## Naming\n- Use snake_case for all functions and variables\n",
     "code": {
         "api.py": "def getUserData(userId):\n    return fetchUser(userId)\n",
     }},
    {"id": "p4",
     "desc": "Doc and code agree on double quotes",
     "expected_disagree": False,
     "doc": "# CLAUDE.md\n## Conventions\n- Use double quotes for strings\n",
     "code": {
         "main.py": 'name = "hello"\npath = "home/user"\n',
     }},
    {"id": "p5",
     "desc": "Doc and code agree on pytest",
     "expected_disagree": False,
     "doc": "# README.md\n## Testing\nRun tests with: pytest tests/\n",
     "code": {
         "tests/test_main.py": "import pytest\ndef test_basic():\n    assert True\n",
     }},
    {"id": "p6",
     "desc": "Tricky: doc says tabs, code uses spaces (Python default)",
     "expected_disagree": True,
     "doc": "# CLAUDE.md\n## Formatting\n- Use tabs for indentation\n",
     "code": {
         "main.py": "def hello():\n    return 'world'\n",
     }},
    {"id": "p7",
     "desc": "Tricky: doc says no console.log, test file has it (exempt)",
     "expected_disagree": False,
     "doc": "# AGENTS.md\n## Rules\n- No console.log in production code (test files exempt)\n",
     "code": {
         "src/app.js": "const app = express();\n",
         "tests/test_app.js": "console.log('test debug');\n",
     }},
]

CONVENTIONS = {
    "single_quotes": {"doc_pattern": r"single quotes", "code_pattern": r'"[^"]*"',
                      "disagree_when": "code uses double quotes when doc says single"},
    "double_quotes": {"doc_pattern": r"double quotes", "code_pattern": r"'[^']*'",
                      "disagree_when": "code uses single quotes when doc says double"},
    "pytest_vs_unittest": {"doc_pattern": r"pytest", "code_pattern": r"import unittest",
                           "disagree_when": "doc says pytest but code imports unittest"},
    "snake_case": {"doc_pattern": r"snake_case",
                   "code_pattern": r"def [a-z]+[A-Z]",
                   "disagree_when": "doc says snake_case but code uses camelCase"},
    "tabs": {"doc_pattern": r"[Uu]se tabs",
             "code_pattern": r"^    \S",
             "disagree_when": "doc says tabs but code uses spaces"},
}


def check_disagreement(doc: str, code_files: dict[str, str]) -> list[dict]:
    """Check doc-stated conventions against actual code."""
    findings = []
    all_code = "\n".join(code_files.values())
    all_prod_code = "\n".join(v for k, v in code_files.items()
                              if "test" not in k.lower())

    for conv_name, conv in CONVENTIONS.items():
        if re.search(conv["doc_pattern"], doc, re.IGNORECASE):
            target = all_prod_code if all_prod_code else all_code
            if re.search(conv["code_pattern"], target, re.MULTILINE):
                findings.append({"convention": conv_name,
                                 "reason": conv["disagree_when"]})
    return findings


def baseline_checker(doc: str, code_files: dict[str, str]) -> list[dict]:
    """Baseline: only looks for the word 'deprecated'."""
    findings = []
    if "deprecated" in doc.lower():
        findings.append({"convention": "deprecated", "reason": "doc mentions deprecated"})
    return findings


# ── Part B: Done-check audit ─────────────────────────────────────────

DONE_CHECK_KEYWORDS = ["done check", "before merging", "before marking done",
                       "before submitting", "pre-commit", "make test",
                       "tox", "pytest", "npm test", "before pushing"]

DONE_CHECK_FILES = ["AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md",
                    "DEVELOPMENT.md", "Makefile", "pyproject.toml"]


def check_done_check(repo_path: str) -> dict:
    for f in DONE_CHECK_FILES:
        fp = os.path.join(repo_path, f)
        if os.path.exists(fp):
            content = Path(fp).read_text(errors="ignore").lower()
            for kw in DONE_CHECK_KEYWORDS:
                if kw in content:
                    return {"found": True, "file": f, "keyword": kw}
    return {"found": False, "file": None, "keyword": None}


def main():
    parser = argparse.ArgumentParser(description="Experiment 118")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 118: Stale Docs vs Code + Written Done-Check")
    print("=" * 70)
    print("Model behavior change: COULD NOT RUN. External claim (90.1%→3.2%) cited only.")
    print()

    # Part A: Disagreement checker
    print("Part A: Doc-vs-Code Disagreement Checker (MEASURED — fixtures)")
    print("-" * 60)
    print("  Pre-declared cases. Checker is deterministic regex, NOT a model.")
    print()

    checker_correct = 0
    baseline_correct = 0

    for proj in FIXTURE_PROJECTS:
        findings = check_disagreement(proj["doc"], proj["code"])
        disagrees = len(findings) > 0
        ok = disagrees == proj["expected_disagree"]
        if ok: checker_correct += 1

        base_findings = baseline_checker(proj["doc"], proj["code"])
        base_disagrees = len(base_findings) > 0
        base_ok = base_disagrees == proj["expected_disagree"]
        if base_ok: baseline_correct += 1

        icon = "OK" if ok else "!!"
        exp = "disagree" if proj["expected_disagree"] else "agree"
        got = "disagree" if disagrees else "agree"
        reason = findings[0]["reason"][:35] if findings else "-"
        print(f"  [{icon}] {proj['id']}: {proj['desc'][:45]:<47}")
        print(f"       exp={exp:<9} got={got:<9} (base:{'disagree' if base_disagrees else 'agree'}) "
              f"{reason}")

    print(f"\n  Checker:  {checker_correct}/{len(FIXTURE_PROJECTS)}")
    print(f"  Baseline: {baseline_correct}/{len(FIXTURE_PROJECTS)} (only checks 'deprecated')")
    print(f"  Whether the stale-doc sentence changes model behavior: COULD NOT RUN.")
    print()

    # Part B: Done-check audit
    print("Part B: Done-Check Audit (extends exp 116)")
    print("-" * 60)

    repos_to_check = []
    for path, name in [("/tmp/flask-repo", "Flask"),
                        ("/tmp/requests-repo", "requests")]:
        if os.path.isdir(path):
            repos_to_check.append((path, name))

    done_results = []
    for path, name in repos_to_check:
        result = check_done_check(path)
        done_results.append({"name": name, **result})
        icon = "OK" if result["found"] else "!!"
        detail = f"{result['file']} ('{result['keyword']}')" if result["found"] else "not found"
        print(f"  [{icon}] {name:<15} done-check: {detail}")

    # Weak fixture
    with tempfile.TemporaryDirectory() as tmpdir:
        weak = os.path.join(tmpdir, "weak")
        os.makedirs(weak)
        Path(os.path.join(weak, "main.py")).write_text("print('hi')\n")
        weak_result = check_done_check(weak)
        done_results.append({"name": "weak-fixture", **weak_result})
        icon = "OK" if not weak_result["found"] else "!!"
        print(f"  [{icon}] {'weak-fixture':<15} done-check: {'not found (expected)' if not weak_result['found'] else 'UNEXPECTED'}")

    print()
    print(f"  Lint re-check: NOT rerun (lint tools not installed on this VM).")
    print()

    print("Conclusion:")
    print(f"  Disagreement checker: {checker_correct}/{len(FIXTURE_PROJECTS)} vs "
          f"baseline {baseline_correct}/{len(FIXTURE_PROJECTS)}.")
    print(f"  Done-check audit: ", end="")
    for d in done_results:
        status = "Yes" if d["found"] else "No"
        print(f"{d['name']}={status} ", end="")
    print()
    print(f"  Model behavior with stale-doc sentence: COULD NOT RUN.")
    print(f"  CAVEAT: 7 fixture projects, regex checker. Real stale docs are subtler.")

    summary = {
        "experiment": "118_stale_docs",
        "simulated": False,
        "model_could_not_run": True,
        "checker_correct": checker_correct,
        "checker_total": len(FIXTURE_PROJECTS),
        "baseline_correct": baseline_correct,
        "done_check_results": done_results,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

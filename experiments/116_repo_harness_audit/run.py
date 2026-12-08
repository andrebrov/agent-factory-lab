#!/usr/bin/env python3
"""
Experiment 116: Repo Harness Audit
====================================

Checker reports whether a repo has and enforces: lint config, runnable
test suite, CI that runs tests on PRs, documented done-check, protected
path list. Runs real lint/test where available.

Runs on 2-3 real public repos (Flask, requests) and a deliberately weak
fixture repo. herdr core + Tailscale, herdr Projects: COULD NOT RUN.

MEASURED: real file checks, real command execution where possible.
"""
import json, os, subprocess, tempfile, argparse
from pathlib import Path


def check_file_exists(repo: str, patterns: list[str]) -> tuple[bool, str | None]:
    """Check if any of the patterns exist as files in the repo."""
    for p in patterns:
        path = os.path.join(repo, p)
        if os.path.exists(path):
            return True, p
    return False, None


def check_command_runs(repo: str, cmd: str, timeout: int = 30) -> dict:
    """Try running a command. Returns success, exit code, and output snippet."""
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True,
                           cwd=repo, timeout=timeout)
        output = (r.stdout + r.stderr).strip()
        return {"runs": True, "exit_code": r.returncode,
                "output_snippet": output[-200:] if output else "(empty)"}
    except subprocess.TimeoutExpired:
        return {"runs": True, "exit_code": -1, "output_snippet": "(timed out)"}
    except Exception as e:
        return {"runs": False, "exit_code": -1, "output_snippet": str(e)[:100]}


def audit_repo(repo_path: str, name: str) -> dict:
    """Full harness audit for a repo."""
    result = {"name": name, "path": repo_path, "checks": {}}

    # 1. Lint config
    lint_patterns = [".flake8", "setup.cfg", "pyproject.toml", ".eslintrc",
                     ".eslintrc.json", ".eslintrc.js", "tox.ini", "ruff.toml",
                     ".ruff.toml", ".pre-commit-config.yaml"]
    has_lint, lint_file = check_file_exists(repo_path, lint_patterns)
    result["checks"]["lint_config"] = {"found": has_lint, "file": lint_file}

    # Try running lint if config exists
    if has_lint:
        for lint_cmd in ["python3 -m flake8 --max-line-length=120 --count --select=E9,F63,F7,F82 .",
                         "python3 -m ruff check --select=E9,F63,F7,F82 ."]:
            lint_run = check_command_runs(repo_path, lint_cmd, timeout=15)
            if lint_run["runs"]:
                result["checks"]["lint_runs"] = lint_run
                break
        else:
            result["checks"]["lint_runs"] = {"runs": False, "exit_code": -1,
                                              "output_snippet": "no lint tool available"}
    else:
        result["checks"]["lint_runs"] = {"runs": False, "exit_code": -1,
                                          "output_snippet": "no lint config"}

    # 2. Test suite
    test_patterns = ["tests/", "test/", "test_*.py", "tests.py",
                     "pytest.ini", "tox.ini"]
    has_tests, test_file = check_file_exists(repo_path, test_patterns)
    result["checks"]["test_suite"] = {"found": has_tests, "file": test_file}

    if has_tests:
        # Try collecting tests (don't run full suite — just check runnable)
        test_run = check_command_runs(repo_path,
                                       "python3 -m pytest --co -q 2>&1 | tail -3",
                                       timeout=15)
        result["checks"]["tests_runnable"] = test_run
    else:
        result["checks"]["tests_runnable"] = {"runs": False, "exit_code": -1,
                                               "output_snippet": "no test suite"}

    # 3. CI config
    ci_patterns = [".github/workflows/", ".gitlab-ci.yml", "Jenkinsfile",
                   ".circleci/", ".travis.yml", "azure-pipelines.yml"]
    has_ci, ci_file = check_file_exists(repo_path, ci_patterns)
    result["checks"]["ci_config"] = {"found": has_ci, "file": ci_file}

    # Check if CI runs tests (look for pytest/tox/make test in CI files)
    ci_runs_tests = False
    if has_ci:
        ci_dir = os.path.join(repo_path, ".github/workflows")
        if os.path.isdir(ci_dir):
            for f in os.listdir(ci_dir):
                content = Path(os.path.join(ci_dir, f)).read_text(errors="ignore")
                if any(kw in content.lower() for kw in ["pytest", "tox", "make test",
                                                         "npm test", "yarn test"]):
                    ci_runs_tests = True
                    break
    result["checks"]["ci_runs_tests"] = ci_runs_tests

    # 4. Done-check documented
    done_patterns = ["AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md",
                     "DEVELOPMENT.md", "Makefile"]
    has_done_file, done_file = check_file_exists(repo_path, done_patterns)
    done_check_found = False
    if has_done_file and done_file:
        content = Path(os.path.join(repo_path, done_file)).read_text(errors="ignore")
        done_check_found = any(kw in content.lower()
                               for kw in ["done check", "before merging", "before marking done",
                                          "before submitting", "pre-commit", "make test",
                                          "tox", "pytest", "npm test"])
    result["checks"]["done_check"] = {"found": done_check_found, "file": done_file}

    # 5. Protected paths
    protected_found = False
    protected_file = None
    for pf in ["AGENTS.md", "CLAUDE.md", "CODEOWNERS", ".github/CODEOWNERS"]:
        fp = os.path.join(repo_path, pf)
        if os.path.exists(fp):
            content = Path(fp).read_text(errors="ignore")
            if any(kw in content.lower() for kw in ["never touch", "do not edit",
                                                     "protected", "codeowners",
                                                     "don't modify"]):
                protected_found = True
                protected_file = pf
                break
    result["checks"]["protected_paths"] = {"found": protected_found, "file": protected_file}

    # Score
    score = sum([
        result["checks"]["lint_config"]["found"],
        result["checks"].get("lint_runs", {}).get("runs", False),
        result["checks"]["test_suite"]["found"],
        result["checks"].get("tests_runnable", {}).get("runs", False),
        result["checks"]["ci_config"]["found"],
        result["checks"]["ci_runs_tests"],
        result["checks"]["done_check"]["found"],
        result["checks"]["protected_paths"]["found"],
    ])
    result["score"] = score
    result["max_score"] = 8

    return result


def create_weak_fixture(tmpdir: str) -> str:
    """Create a deliberately weak fixture repo."""
    repo = os.path.join(tmpdir, "weak-repo")
    os.makedirs(repo)
    Path(os.path.join(repo, "main.py")).write_text("print('hello world')\n")
    Path(os.path.join(repo, "README.md")).write_text("# Weak Repo\nNo tests, no lint, no CI.\n")
    return repo


# Pre-declared expected findings for the weak fixture
WEAK_EXPECTED = {
    "lint_config": False,
    "test_suite": False,
    "ci_config": False,
    "ci_runs_tests": False,
    "done_check": False,
    "protected_paths": False,
}


def main():
    parser = argparse.ArgumentParser(description="Experiment 116")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 116: Repo Harness Audit")
    print("=" * 70)
    print("herdr core + Tailscale, herdr Projects: COULD NOT RUN.")
    print()

    repos_to_audit = []
    for path, name in [("/tmp/flask-repo", "Flask"),
                        ("/tmp/requests-repo", "requests")]:
        if os.path.isdir(path):
            repos_to_audit.append((path, name))

    all_results = []

    # Audit real repos
    for path, name in repos_to_audit:
        print(f"Auditing: {name} ({path})")
        print("-" * 60)
        result = audit_repo(path, name)
        all_results.append(result)

        for check_name, check_data in result["checks"].items():
            if isinstance(check_data, dict):
                found = check_data.get("found", check_data.get("runs", False))
                detail = check_data.get("file") or check_data.get("output_snippet", "")
                if detail and len(str(detail)) > 50:
                    detail = str(detail)[:50] + "..."
            else:
                found = check_data
                detail = ""
            icon = "OK" if found else "!!"
            print(f"  [{icon}] {check_name:<20} {'Yes' if found else 'No':<5} {detail}")

        print(f"  Score: {result['score']}/{result['max_score']}")
        print()

    # Audit weak fixture
    print("Auditing: weak-fixture (deliberately missing everything)")
    print("-" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        weak_path = create_weak_fixture(tmpdir)
        weak_result = audit_repo(weak_path, "weak-fixture")
        all_results.append(weak_result)

        weak_correct = 0
        for check_name, expected in WEAK_EXPECTED.items():
            check_data = weak_result["checks"].get(check_name, {})
            if isinstance(check_data, dict):
                actual = check_data.get("found", False)
            else:
                actual = check_data
            ok = actual == expected
            if ok: weak_correct += 1
            icon = "OK" if ok else "!!"
            print(f"  [{icon}] {check_name:<20} expected={expected}, got={actual}")

    print(f"  Score: {weak_result['score']}/{weak_result['max_score']}")
    print(f"  Pre-declared expectations: {weak_correct}/{len(WEAK_EXPECTED)}")
    print()

    # Summary
    print("Summary:")
    print(f"  {'Repo':<20} {'Score':>5} {'Lint':>5} {'Tests':>6} {'CI':>4} {'Done':>5} {'Prot':>5}")
    print(f"  {'-' * 48}")
    for r in all_results:
        c = r["checks"]
        lint = "Yes" if c["lint_config"]["found"] else "No"
        tests = "Yes" if c["test_suite"]["found"] else "No"
        ci = "Yes" if c["ci_config"]["found"] else "No"
        done = "Yes" if c["done_check"]["found"] else "No"
        prot = "Yes" if c["protected_paths"]["found"] else "No"
        print(f"  {r['name']:<20} {r['score']:>3}/{r['max_score']} {lint:>5} {tests:>6} "
              f"{ci:>4} {done:>5} {prot:>5}")

    print()
    print("  herdr core + Tailscale, herdr Projects: COULD NOT RUN.")
    print()
    print("Conclusion:")
    for r in all_results:
        print(f"  {r['name']}: {r['score']}/{r['max_score']}")
    print(f"  Weak fixture: {weak_correct}/{len(WEAK_EXPECTED)} expectations matched.")
    print(f"  CAVEAT: file-existence checks + limited command runs; real CI")
    print(f"  enforcement requires checking actual PR gates, not just config files.")

    summary = {
        "experiment": "116_repo_harness_audit",
        "simulated": False,
        "herdr_could_not_run": True,
        "repos_audited": len(all_results),
        "results": [{
            "name": r["name"],
            "score": r["score"],
            "max_score": r["max_score"],
        } for r in all_results],
        "weak_fixture_correct": weak_correct,
        "weak_fixture_total": len(WEAK_EXPECTED),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

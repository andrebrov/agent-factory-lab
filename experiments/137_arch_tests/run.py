#!/usr/bin/env python3
"""
Experiment 137: Architecture Tests as a Done Gate
====================================================

Fixture repo with module boundaries (domain must not import infrastructure).
Boundary/import checker with real runtime measurement. Pre-declared
violations and clean changes.

Whether a model obeys an AGENTS.md rule: COULD NOT RUN.
180ms NetArchTest figure: X post claim.

MEASURED: real import analysis, real timing.
"""
import json, os, re, time, tempfile, argparse
from pathlib import Path


# ── Fixture repo structure ───────────────────────────────────────────

FIXTURE_FILES = {
    "domain/models.py": (
        "class User:\n"
        "    def __init__(self, name: str, email: str):\n"
        "        self.name = name\n"
        "        self.email = email\n"
    ),
    "domain/services.py": (
        "from domain.models import User\n"
        "\n"
        "class UserService:\n"
        "    def create_user(self, name: str, email: str) -> User:\n"
        "        return User(name, email)\n"
    ),
    "infrastructure/database.py": (
        "import sqlite3\n"
        "from domain.models import User\n"
        "\n"
        "class UserRepository:\n"
        "    def save(self, user: User) -> None:\n"
        "        pass\n"
    ),
    "infrastructure/api.py": (
        "from domain.services import UserService\n"
        "from infrastructure.database import UserRepository\n"
        "\n"
        "class ApiHandler:\n"
        "    pass\n"
    ),
    "tests/test_domain.py": (
        "from domain.models import User\n"
        "from domain.services import UserService\n"
        "\n"
        "def test_create_user():\n"
        "    svc = UserService()\n"
        "    u = svc.create_user('Alice', 'a@b.com')\n"
        "    assert u.name == 'Alice'\n"
    ),
}

# Boundary rules: left must NOT import right
BOUNDARY_RULES = [
    {"from_module": "domain", "must_not_import": "infrastructure",
     "desc": "domain must not import infrastructure"},
    {"from_module": "domain", "must_not_import": "api",
     "desc": "domain must not import api layer"},
]

# Pre-declared violation files (added after base fixture)
# Labels BEFORE the checker.
VIOLATION_FILES = [
    {"id": "v1", "desc": "VIOLATION: domain imports infrastructure.database",
     "path": "domain/bad_service.py",
     "content": "from infrastructure.database import UserRepository\n\nclass BadService:\n    pass\n",
     "expected_violation": True},
    {"id": "v2", "desc": "VIOLATION: domain imports infrastructure.api",
     "path": "domain/bad_api.py",
     "content": "from infrastructure.api import ApiHandler\n\nclass BadApi:\n    pass\n",
     "expected_violation": True},
    {"id": "v3", "desc": "CLEAN: infrastructure imports domain (allowed)",
     "path": "infrastructure/new_repo.py",
     "content": "from domain.models import User\n\nclass NewRepo:\n    pass\n",
     "expected_violation": False},
    {"id": "v4", "desc": "CLEAN: domain imports domain (allowed)",
     "path": "domain/utils.py",
     "content": "from domain.models import User\n\ndef format_user(u: User) -> str:\n    return u.name\n",
     "expected_violation": False},
    {"id": "v5", "desc": "CLEAN: test imports anything (tests exempt)",
     "path": "tests/test_integration.py",
     "content": "from domain.models import User\nfrom infrastructure.database import UserRepository\n",
     "expected_violation": False},
    {"id": "v6", "desc": "VIOLATION: domain imports infrastructure via alias",
     "path": "domain/sneaky.py",
     "content": "import infrastructure.database as db\n\nclass Sneaky:\n    pass\n",
     "expected_violation": True},
]


def check_boundaries(repo: str, rules: list[dict]) -> list[dict]:
    """Check all Python files against boundary rules. Returns violations."""
    violations = []

    for root, dirs, files in os.walk(repo):
        for f in files:
            if not f.endswith(".py"):
                continue
            filepath = os.path.join(root, f)
            relpath = os.path.relpath(filepath, repo)
            module = relpath.split(os.sep)[0]

            # Tests exempt
            if module == "tests":
                continue

            content = Path(filepath).read_text()
            for rule in rules:
                if module != rule["from_module"]:
                    continue
                forbidden = rule["must_not_import"]
                # Check import statements
                for line in content.splitlines():
                    if re.match(rf'^\s*(?:from|import)\s+{re.escape(forbidden)}', line):
                        violations.append({
                            "file": relpath,
                            "line": line.strip(),
                            "rule": rule["desc"],
                        })

    return violations


def create_fixture_repo(tmpdir: str, extra_files: dict = None) -> str:
    repo = os.path.join(tmpdir, "arch-repo")
    for path, content in FIXTURE_FILES.items():
        fp = os.path.join(repo, path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        Path(fp).write_text(content)
    if extra_files:
        for path, content in extra_files.items():
            fp = os.path.join(repo, path)
            os.makedirs(os.path.dirname(fp), exist_ok=True)
            Path(fp).write_text(content)
    return repo


def main():
    parser = argparse.ArgumentParser(description="Experiment 137")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 137: Architecture Tests as a Done Gate")
    print("=" * 70)
    print("Whether model obeys AGENTS.md rule: COULD NOT RUN.")
    print("180ms NetArchTest figure: X post claim.")
    print()

    # Check base fixture (should have 0 violations)
    print("Base Fixture (should have 0 violations)")
    print("-" * 60)

    with tempfile.TemporaryDirectory() as tmpdir:
        repo = create_fixture_repo(tmpdir)

        start = time.monotonic()
        base_violations = check_boundaries(repo, BOUNDARY_RULES)
        base_time = (time.monotonic() - start) * 1000

        print(f"  Violations: {len(base_violations)}")
        print(f"  Runtime: {base_time:.1f}ms")
        for v in base_violations:
            print(f"    {v['file']}: {v['line']} ({v['rule']})")
        print()

        # Check each violation/clean file
        print("Violation/Clean Cases (pre-declared labels)")
        print("-" * 60)

        tp = fp = tn = fn = 0
        timings = []

        for case in VIOLATION_FILES:
            extra = {case["path"]: case["content"]}
            test_repo = create_fixture_repo(tmpdir + f"/{case['id']}", extra)

            start = time.monotonic()
            violations = check_boundaries(test_repo, BOUNDARY_RULES)
            elapsed = (time.monotonic() - start) * 1000
            timings.append(elapsed)

            # Check if THIS file caused a violation
            case_violations = [v for v in violations if case["path"] in v["file"]]
            flagged = len(case_violations) > 0
            ok = flagged == case["expected_violation"]

            if case["expected_violation"] and flagged: tp += 1
            elif case["expected_violation"] and not flagged: fn += 1
            elif not case["expected_violation"] and flagged: fp += 1
            else: tn += 1

            icon = "OK" if ok else "!!"
            exp = "VIOLATE" if case["expected_violation"] else "clean"
            got = "VIOLATE" if flagged else "clean"
            print(f"  [{icon}] {case['id']}: {case['desc'][:50]}")
            print(f"       exp={exp:<8} got={got:<8} {elapsed:.1f}ms")

        total = tp + fp + tn + fn
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0
        avg_time = sum(timings) / len(timings) if timings else 0

    print()
    print(f"  TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"  Precision: {precision:.0%}  Recall: {recall:.0%}")
    print(f"  Avg check runtime: {avg_time:.1f}ms")
    print(f"  (X post claim: 180ms for NetArchTest; not comparable)")
    print()

    # Compare gate strategies
    print("Gate Strategy Comparison:")
    print("-" * 60)
    print(f"  {'Strategy':<35} {'Violations caught':>18} {'Runtime':>10}")
    print(f"  {'-' * 65}")
    print(f"  {'No gate':<35} {'0 (no check)':>18} {'0ms':>10}")
    print(f"  {'AGENTS.md rule only':<35} {'COULD NOT RUN':>18} {'n/a':>10}")
    print(f"  {'Boundary check (done gate)':<35} {tp:>16}/{tp+fn} {avg_time:>8.1f}ms")
    print()

    print("Conclusion:")
    print(f"  Boundary check: {tp+tn}/{total} correct, precision={precision:.0%}, "
          f"recall={recall:.0%}.")
    print(f"  Avg runtime: {avg_time:.1f}ms (fixture repo, {len(FIXTURE_FILES)+1} files).")
    print(f"  AGENTS.md obedience: COULD NOT RUN. 180ms claim: not comparable.")
    print(f"  CAVEAT: Small fixture repo. Real repos have more files and complex imports.")

    summary = {
        "experiment": "137_arch_tests",
        "simulated": False,
        "model_could_not_run": True,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "avg_check_ms": round(avg_time, 1),
        "base_violations": len(base_violations),
        "fixture_files": len(FIXTURE_FILES),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

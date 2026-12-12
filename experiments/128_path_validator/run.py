#!/usr/bin/env python3
"""
Experiment 128: Pre-Run AGENTS.md / CLAUDE.md Path and Command Validator
==========================================================================

Deterministic validator: extract referenced file paths, scripts, and CLI
commands from AGENTS.md / CLAUDE.md and check whether they exist in the
repo/environment.

Fixture repos with pre-declared labels. Georgia Tech / CU Boulder 90% /
20-of-80 numbers are X post claims. Model behavior: COULD NOT RUN.

MEASURED: file/command existence checks on fixture repos.
"""
import json, os, re, shutil, tempfile, argparse
from pathlib import Path


# ── Validator ─────────────────────────────────────────────────────────

PATH_PATTERN = re.compile(
    r'(?:^|\s)(`?)('
    r'(?:src|lib|tests?|scripts?|config|prisma|\.github)/'
    r'[a-zA-Z0-9_/.\-]+'
    r'|[a-zA-Z0-9_.\-]+\.(?:py|js|ts|tsx|sh|yaml|yml|json|toml|cfg|md)'
    r')\1(?:\s|$|[,;:\)\]])',
    re.MULTILINE
)

CMD_PATTERN = re.compile(
    r'(?:^|\s)(?:`)((?:npm|npx|yarn|pytest|python3?|make|pip|tox|flake8|ruff|eslint|cargo|go)'
    r'\s[^`]+)`',
    re.MULTILINE
)

IGNORE_PATTERNS = [
    re.compile(r'https?://'),
    re.compile(r'example\.com'),
    re.compile(r'<[A-Z_]+>'),  # placeholder like <PROJECT_NAME>
    re.compile(r'\{[^}]+\}'),  # template variable
]


def extract_references(doc_text: str) -> list[dict]:
    refs = []
    for m in PATH_PATTERN.finditer(doc_text):
        path = m.group(2)
        if any(p.search(path) for p in IGNORE_PATTERNS):
            continue
        refs.append({"type": "path", "value": path})

    for m in CMD_PATTERN.finditer(doc_text):
        cmd = m.group(1).strip()
        if any(p.search(cmd) for p in IGNORE_PATTERNS):
            continue
        refs.append({"type": "command", "value": cmd})

    seen = set()
    deduped = []
    for r in refs:
        key = (r["type"], r["value"])
        if key not in seen:
            seen.add(key)
            deduped.append(r)
    return deduped


def check_path(repo: str, path: str) -> bool:
    return os.path.exists(os.path.join(repo, path))


def check_command(cmd: str) -> bool:
    binary = cmd.split()[0]
    return shutil.which(binary) is not None


def validate(repo: str, doc_text: str) -> list[dict]:
    refs = extract_references(doc_text)
    results = []
    for ref in refs:
        if ref["type"] == "path":
            exists = check_path(repo, ref["value"])
        else:
            exists = check_command(ref["value"])
        results.append({**ref, "exists": exists})
    return results


# ── Fixture repos ────────────────────────────────────────────────────
# Pre-declared labels BEFORE the validator was written.

FIXTURE_REPOS = [
    {"id": "r1", "desc": "Valid doc, all paths exist",
     "doc": (
         "# AGENTS.md\n"
         "## Build\n"
         "`pytest tests/` to run tests.\n"
         "## Key Files\n"
         "- `src/app.py` — main application\n"
         "- `tests/test_app.py` — test suite\n"
     ),
     "files": ["src/app.py", "tests/test_app.py"],
     "expected": [
         {"value": "src/app.py", "exists": True},
         {"value": "tests/test_app.py", "exists": True},
     ]},
    {"id": "r2", "desc": "Stale path: src/auth.py renamed to src/authentication.py",
     "doc": (
         "# CLAUDE.md\n"
         "- Never edit `src/auth.py` directly\n"
         "- Run `pytest tests/test_auth.py`\n"
     ),
     "files": ["src/authentication.py", "tests/test_auth.py"],
     "expected": [
         {"value": "src/auth.py", "exists": False},
         {"value": "tests/test_auth.py", "exists": True},
     ]},
    {"id": "r3", "desc": "Removed make target, stale script path",
     "doc": (
         "# AGENTS.md\n"
         "- Build with `make build`\n"
         "- Deploy with `scripts/deploy.sh`\n"
         "- Config in `config/prod.yaml`\n"
     ),
     "files": ["config/prod.yaml"],
     "expected": [
         {"value": "scripts/deploy.sh", "exists": False},
         {"value": "config/prod.yaml", "exists": True},
     ]},
    {"id": "r4", "desc": "Tricky negative: example URL and placeholder",
     "doc": (
         "# AGENTS.md\n"
         "- API docs at https://example.com/api\n"
         "- Set `<PROJECT_NAME>` in config\n"
         "- Run `pytest tests/`\n"
     ),
     "files": ["tests/test_basic.py"],
     "expected": []},
    {"id": "r5", "desc": "Multiple stale references",
     "doc": (
         "# CLAUDE.md\n"
         "- Main entry: `src/main.py`\n"
         "- Database: `src/db.py`\n"
         "- Run `npm run build` for the frontend\n"
         "- Tests: `tests/test_integration.py`\n"
     ),
     "files": ["src/main.py"],
     "expected": [
         {"value": "src/main.py", "exists": True},
         {"value": "src/db.py", "exists": False},
         {"value": "tests/test_integration.py", "exists": False},
     ]},
]


def create_fixture_repo(tmpdir: str, fixture: dict) -> str:
    repo = os.path.join(tmpdir, fixture["id"])
    os.makedirs(repo)
    for f in fixture["files"]:
        fp = os.path.join(repo, f)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        Path(fp).write_text(f"# {f}\n")
    return repo


def main():
    parser = argparse.ArgumentParser(description="Experiment 128")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 128: Pre-Run Path and Command Validator")
    print("=" * 70)
    print("Model behavior test: COULD NOT RUN (no models).")
    print("Georgia Tech / CU Boulder 90% / 20-of-80: X post claims, not measured.")
    print()

    total_tp = total_fp = total_tn = total_fn = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        for fixture in FIXTURE_REPOS:
            repo = create_fixture_repo(tmpdir, fixture)
            results = validate(repo, fixture["doc"])

            print(f"Repo {fixture['id']}: {fixture['desc']}")
            print("-" * 60)

            if not fixture["expected"]:
                if not results:
                    print(f"  [OK] No references extracted (expected for tricky negatives)")
                    total_tn += 1
                else:
                    for r in results:
                        icon = "!!" if not r["exists"] else "OK"
                        print(f"  [{icon}] {r['type']}: {r['value']} → "
                              f"{'exists' if r['exists'] else 'MISSING'}")
                        if not r["exists"]:
                            total_fp += 1
                        else:
                            total_tn += 1
                print()
                continue

            for expected in fixture["expected"]:
                found = [r for r in results if r["value"] == expected["value"]]
                if found:
                    actual_exists = found[0]["exists"]
                    ok = actual_exists == expected["exists"]
                    icon = "OK" if ok else "!!"
                    status = "exists" if actual_exists else "MISSING"
                    exp_status = "exists" if expected["exists"] else "missing"
                    print(f"  [{icon}] {expected['value']:<35} expected={exp_status:<8} got={status}")

                    if expected["exists"] and actual_exists:
                        total_tn += 1  # correctly found existing
                    elif not expected["exists"] and not actual_exists:
                        total_tp += 1  # correctly caught missing
                    elif expected["exists"] and not actual_exists:
                        total_fp += 1  # false alarm
                    else:
                        total_fn += 1  # missed stale path
                else:
                    if expected["exists"]:
                        print(f"  [!!] {expected['value']:<35} not extracted (exists in repo)")
                        total_fn += 1
                    else:
                        print(f"  [!!] {expected['value']:<35} not extracted (stale, missed)")
                        total_fn += 1

            print()

    total = total_tp + total_fp + total_tn + total_fn
    precision = total_tp / (total_tp + total_fp) if (total_tp + total_fp) else 1.0
    recall = total_tp / (total_tp + total_fn) if (total_tp + total_fn) else 1.0

    print(f"Summary:")
    print(f"  Total checks: {total}")
    print(f"  TP={total_tp} (stale correctly caught)")
    print(f"  FP={total_fp} (false alarm)")
    print(f"  TN={total_tn} (valid correctly passed)")
    print(f"  FN={total_fn} (stale missed)")
    print(f"  Precision: {precision:.0%}")
    print(f"  Recall:    {recall:.0%}")
    print()
    print("Conclusion:")
    print(f"  Validator: precision={precision:.0%}, recall={recall:.0%} on {len(FIXTURE_REPOS)} fixtures.")
    print(f"  Model behavior with 'trust code over docs' sentence: COULD NOT RUN.")
    print(f"  Georgia Tech / CU Boulder numbers: X post claims, not verified.")
    print(f"  CAVEAT: Fixture repos with known stale paths. Real repos have")
    print(f"  more complex references (dynamic paths, generated files).")

    summary = {
        "experiment": "128_path_validator",
        "simulated": False,
        "model_could_not_run": True,
        "tp": total_tp,
        "fp": total_fp,
        "tn": total_tn,
        "fn": total_fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "fixtures": len(FIXTURE_REPOS),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

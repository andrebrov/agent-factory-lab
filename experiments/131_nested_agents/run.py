#!/usr/bin/env python3
"""
Experiment 131: Nested AGENTS.md Canary
=========================================

A script that, given a repo and a working directory, lists which
AGENTS.md/CLAUDE.md files a documented discovery rule would include
(root and ancestors down to cwd).

Whether Claude Code actually loads nested AGENTS.md: COULD NOT RUN.
herdr --remote clipboard/image: COULD NOT RUN (no herdr, no Mac).

MEASURED: file discovery on fixture repos.
"""
import json, os, tempfile, argparse
from pathlib import Path


DOC_FILENAMES = ["AGENTS.md", "CLAUDE.md"]


def discover_docs(repo_root: str, cwd: str) -> list[dict]:
    """Discover AGENTS.md / CLAUDE.md from repo root down to cwd.
    Rule: check repo root, then each directory on the path from root to cwd."""
    results = []

    root = os.path.realpath(repo_root)
    target = os.path.realpath(cwd)

    if not target.startswith(root):
        return results

    rel = os.path.relpath(target, root)
    parts = [] if rel == "." else rel.split(os.sep)

    # Walk from root down to cwd
    dirs_to_check = [root]
    current = root
    for part in parts:
        current = os.path.join(current, part)
        dirs_to_check.append(current)

    for d in dirs_to_check:
        for name in DOC_FILENAMES:
            fp = os.path.join(d, name)
            if os.path.isfile(fp):
                rel_path = os.path.relpath(fp, root)
                results.append({
                    "file": rel_path,
                    "dir": os.path.relpath(d, root) if d != root else ".",
                    "exists": True,
                })

    return results


# Pre-declared fixture repos and expected discovery results.
# Labels written BEFORE the discovery script.

FIXTURES = [
    {"id": "f1", "desc": "Root AGENTS.md only, cwd=root",
     "structure": {"AGENTS.md": "# Root rules\n- Run tests\n"},
     "cwd": ".",
     "expected": [{"file": "AGENTS.md", "dir": "."}]},
    {"id": "f2", "desc": "Root + nested src/AGENTS.md, cwd=src",
     "structure": {
         "AGENTS.md": "# Root rules\n- Run tests\n",
         "src/AGENTS.md": "# Src rules\n- Use type hints\n",
     },
     "cwd": "src",
     "expected": [
         {"file": "AGENTS.md", "dir": "."},
         {"file": "src/AGENTS.md", "dir": "src"},
     ]},
    {"id": "f3", "desc": "Root CLAUDE.md + deep nested, cwd=src/auth",
     "structure": {
         "CLAUDE.md": "# Root CLAUDE\n- Conventional commits\n",
         "src/auth/AGENTS.md": "# Auth rules\n- Never use HS256\n",
     },
     "cwd": "src/auth",
     "expected": [
         {"file": "CLAUDE.md", "dir": "."},
         {"file": "src/auth/AGENTS.md", "dir": "src/auth"},
     ]},
    {"id": "f4", "desc": "No doc files at all, cwd=root",
     "structure": {"src/app.py": "# app\n"},
     "cwd": ".",
     "expected": []},
    {"id": "f5", "desc": "Root + mid-level + leaf, cwd=src/auth/jwt",
     "structure": {
         "AGENTS.md": "# Root\n",
         "src/CLAUDE.md": "# Src CLAUDE\n",
         "src/auth/jwt/AGENTS.md": "# JWT rules\n",
     },
     "cwd": "src/auth/jwt",
     "expected": [
         {"file": "AGENTS.md", "dir": "."},
         {"file": "src/CLAUDE.md", "dir": "src"},
         {"file": "src/auth/jwt/AGENTS.md", "dir": "src/auth/jwt"},
     ]},
    {"id": "f6", "desc": "AGENTS.md in sibling dir not on path, cwd=src",
     "structure": {
         "AGENTS.md": "# Root\n",
         "tests/AGENTS.md": "# Tests rules (sibling, not on path to src)\n",
         "src/app.py": "# app\n",
     },
     "cwd": "src",
     "expected": [
         {"file": "AGENTS.md", "dir": "."},
     ]},
]


def create_fixture(tmpdir: str, fixture: dict) -> str:
    repo = os.path.join(tmpdir, fixture["id"])
    for path, content in fixture["structure"].items():
        fp = os.path.join(repo, path)
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        Path(fp).write_text(content)
    return repo


def main():
    parser = argparse.ArgumentParser(description="Experiment 131")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 131: Nested AGENTS.md Canary")
    print("=" * 70)
    print("Whether Claude Code loads nested AGENTS.md: COULD NOT RUN.")
    print("herdr --remote clipboard/image: COULD NOT RUN (no herdr, no Mac).")
    print()

    correct = 0
    total = 0

    with tempfile.TemporaryDirectory() as tmpdir:
        for fixture in FIXTURES:
            repo = create_fixture(tmpdir, fixture)
            cwd = os.path.join(repo, fixture["cwd"])
            os.makedirs(cwd, exist_ok=True)

            found = discover_docs(repo, cwd)
            found_files = [f["file"] for f in found]
            expected_files = [e["file"] for e in fixture["expected"]]

            ok = found_files == expected_files
            if ok: correct += 1
            total += 1

            icon = "OK" if ok else "!!"
            print(f"  [{icon}] {fixture['id']}: {fixture['desc']}")
            print(f"       cwd={fixture['cwd']}")
            print(f"       expected: {expected_files}")
            print(f"       found:    {found_files}")
            print()

    print(f"  Discovery: {correct}/{total}")
    print()
    print("  What COULD NOT RUN:")
    print("    - Whether Claude Code actually loads nested AGENTS.md")
    print("    - herdr --remote clipboard/image paste (no herdr, no Mac)")
    print("    - Whether nested rules override or merge with root rules")
    print()
    print("Conclusion:")
    print(f"  Discovery script: {correct}/{total} on {len(FIXTURES)} fixtures.")
    print(f"  Key finding: sibling-dir AGENTS.md correctly excluded (f6).")
    print(f"  CAVEAT: This tests file discovery logic only. Whether any agent")
    print(f"  actually reads nested doc files: COULD NOT RUN.")

    summary = {
        "experiment": "131_nested_agents",
        "simulated": False,
        "claude_code_could_not_run": True,
        "herdr_remote_could_not_run": True,
        "correct": correct,
        "total": total,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

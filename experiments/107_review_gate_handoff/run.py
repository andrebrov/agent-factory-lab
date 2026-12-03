#!/usr/bin/env python3
"""
Experiment 107: Skeptical Review Gate + Hook Re-Check + Session Titles
========================================================================

Part A — Review gate: given a diff and REVIEW.md (+ optionally CLAUDE.md),
flag violations. Scored on pre-declared fixture diffs. Baseline: review
without REVIEW.md.

Part B — Handoff hook re-check: a "forked" session is missing hooks the
parent had. Gate must fail until hooks are re-run, pass once they are.

Part C — Session title parsing: first line of prompt is standalone title.
Baseline: title buried in body.

No Claude Code /code-review, no herdr. MEASURED: rule-based gates on
pre-declared fixtures.
"""
import json, os, re, argparse
from pathlib import Path


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# ── Part A: Review gate fixtures ──────────────────────────────────────
# Pre-declared BEFORE the gate was written.

REVIEW_MD = """# REVIEW.md
## Rules
1. No console.log in production code (test files exempt)
2. All public functions must have docstrings
3. No TODO comments left in merged code
4. Database queries must use parameterized statements (no string concat)
5. No hardcoded secrets or API keys
"""

CLAUDE_MD = """# CLAUDE.md
- Run pytest before marking done
- Use type hints on all new functions
"""

# Each fixture declares its expected result BEFORE gate code was written
FIXTURE_DIFFS = [
    {"id": "d1", "desc": "console.log in production code",
     "expected_pass": False, "violated_rules": [1],
     "diff": """diff --git a/src/auth.py b/src/auth.py
--- a/src/auth.py
+++ b/src/auth.py
@@ -10,6 +10,7 @@ def login(user, password):
     token = generate_jwt(user)
+    console.log(f"Token generated for {user}")
     return token
"""},
    {"id": "d2", "desc": "Public function without docstring",
     "expected_pass": False, "violated_rules": [2],
     "diff": """diff --git a/src/api.py b/src/api.py
--- a/src/api.py
+++ b/src/api.py
@@ -5,0 +6,3 @@
+def calculate_discount(price, percent):
+    return price * (1 - percent / 100)
+
"""},
    {"id": "d3", "desc": "TODO comment left in code",
     "expected_pass": False, "violated_rules": [3],
     "diff": """diff --git a/src/billing.py b/src/billing.py
--- a/src/billing.py
+++ b/src/billing.py
@@ -20,0 +21,2 @@
+    # TODO: handle edge case for negative amounts
+    return amount * tax_rate
"""},
    {"id": "d4", "desc": "SQL string concatenation (injection risk)",
     "expected_pass": False, "violated_rules": [4],
     "diff": """diff --git a/src/db.py b/src/db.py
--- a/src/db.py
+++ b/src/db.py
@@ -15,0 +16,2 @@
+    query = "SELECT * FROM users WHERE email = '" + email + "'"
+    cursor.execute(query)
"""},
    {"id": "d5", "desc": "Hardcoded API key",
     "expected_pass": False, "violated_rules": [5],
     "diff": """diff --git a/src/config.py b/src/config.py
--- a/src/config.py
+++ b/src/config.py
@@ -1,0 +2,1 @@
+API_KEY = "sk-proj-abc123def456ghi789"
"""},
    {"id": "d6", "desc": "Clean diff — docstring, no violations",
     "expected_pass": True, "violated_rules": [],
     "diff": """diff --git a/src/utils.py b/src/utils.py
--- a/src/utils.py
+++ b/src/utils.py
@@ -10,0 +11,4 @@
+def sanitize_input(text: str) -> str:
+    \"\"\"Strip dangerous characters from user input.\"\"\"
+    return re.sub(r'[<>&]', '', text)
+
"""},
    {"id": "d7", "desc": "Test file with console.log (should be exempt)",
     "expected_pass": True, "violated_rules": [],
     "diff": """diff --git a/tests/test_auth.py b/tests/test_auth.py
--- a/tests/test_auth.py
+++ b/tests/test_auth.py
@@ -5,0 +6,2 @@
+    console.log("Debug: checking token")
+    assert token is not None
"""},
    {"id": "d8", "desc": "Parameterized query (safe)",
     "expected_pass": True, "violated_rules": [],
     "diff": """diff --git a/src/db.py b/src/db.py
--- a/src/db.py
+++ b/src/db.py
@@ -15,0 +16,2 @@
+    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
+    return cursor.fetchone()
"""},
]


def extract_added_lines(diff: str) -> list[tuple[str, str]]:
    """Return (filepath, line) for each added line in the diff."""
    results = []
    current_file = ""
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            results.append((current_file, line[1:]))
    return results


def review_with_rules(diff: str, review_md: str) -> list[dict]:
    """Review gate: check diff against REVIEW.md rules."""
    violations = []
    added = extract_added_lines(diff)

    for filepath, line in added:
        is_test = filepath.startswith("tests/") or "test_" in filepath

        # Rule 1: No console.log in production (tests exempt)
        if not is_test and "console.log" in line:
            violations.append({"rule": 1, "file": filepath,
                               "line": line.strip(), "desc": "console.log in production"})

        # Rule 3: No TODO comments
        if re.search(r"#\s*TODO", line, re.IGNORECASE):
            violations.append({"rule": 3, "file": filepath,
                               "line": line.strip(), "desc": "TODO comment"})

        # Rule 4: SQL string concatenation
        if re.search(r'["\']SELECT.*\+\s*\w+', line) or re.search(r'\+.*["\'].*WHERE', line):
            violations.append({"rule": 4, "file": filepath,
                               "line": line.strip(), "desc": "SQL string concat"})

        # Rule 5: Hardcoded secrets
        if re.search(r'(?:API_KEY|SECRET|TOKEN)\s*=\s*["\'](?:sk-|key-|secret-)\w+', line, re.IGNORECASE):
            violations.append({"rule": 5, "file": filepath,
                               "line": line.strip(), "desc": "Hardcoded secret"})

    # Rule 2: Public functions without docstrings (check diff for 'def' without following docstring)
    lines = diff.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("+") and not line.startswith("+++"):
            content = line[1:]
            filepath_ctx = ""
            for j in range(i, -1, -1):
                if lines[j].startswith("+++ b/"):
                    filepath_ctx = lines[j][6:]
                    break
            is_test_ctx = filepath_ctx.startswith("tests/") or "test_" in filepath_ctx
            if re.match(r'\s*def \w+\(', content) and not is_test_ctx:
                # Check next added line for docstring
                has_docstring = False
                for k in range(i + 1, min(i + 4, len(lines))):
                    if lines[k].startswith("+"):
                        next_content = lines[k][1:].strip()
                        if next_content.startswith('"""') or next_content.startswith("'''"):
                            has_docstring = True
                            break
                        elif next_content and not next_content.startswith("#"):
                            break
                if not has_docstring:
                    violations.append({"rule": 2, "file": filepath_ctx,
                                       "line": content.strip(),
                                       "desc": "Public function without docstring"})

    return violations


def review_no_rules(diff: str) -> list[dict]:
    """Baseline: review without REVIEW.md — only catches obvious issues."""
    violations = []
    added = extract_added_lines(diff)
    for filepath, line in added:
        if re.search(r'(?:API_KEY|SECRET|PASSWORD)\s*=\s*["\'].{8,}', line, re.IGNORECASE):
            violations.append({"rule": "generic", "file": filepath,
                               "line": line.strip(), "desc": "Possible hardcoded secret"})
    return violations


# ── Part B: Handoff hook re-check ─────────────────────────────────────

PARENT_HOOKS = [
    {"name": "pre-commit-lint", "command": "eslint --fix", "type": "pre-commit"},
    {"name": "pre-push-test", "command": "pytest -x", "type": "pre-push"},
    {"name": "post-checkout-install", "command": "npm install", "type": "post-checkout"},
]

# Pre-declared cases
HANDOFF_CASES = [
    {"id": "h1", "desc": "Forked session, no hooks re-run",
     "hooks_present": [], "expected_pass": False},
    {"id": "h2", "desc": "Forked session, partial hooks (1 of 3)",
     "hooks_present": ["pre-commit-lint"], "expected_pass": False},
    {"id": "h3", "desc": "Full session, all hooks re-run",
     "hooks_present": ["pre-commit-lint", "pre-push-test", "post-checkout-install"],
     "expected_pass": True},
    {"id": "h4", "desc": "Forked session, wrong hook name",
     "hooks_present": ["pre-commit-lint", "pre-push-test", "wrong-hook"],
     "expected_pass": False},
]


def check_handoff_hooks(hooks_present: list[str], required: list[dict]) -> dict:
    """Check if all parent hooks are present in the forked session."""
    required_names = {h["name"] for h in required}
    present_names = set(hooks_present)
    missing = required_names - present_names
    extra = present_names - required_names
    return {
        "pass": len(missing) == 0 and len(extra) == 0,
        "missing": sorted(missing),
        "extra": sorted(extra),
    }


# ── Part C: Session title parsing ─────────────────────────────────────

TITLE_CASES = [
    {"id": "t1", "desc": "Title alone on first line",
     "prompt": "Fix Auth Bug\n\nPlease fix the JWT refresh logic in auth.py.",
     "expected_title": "Fix Auth Bug"},
    {"id": "t2", "desc": "Title buried in body",
     "prompt": "Please fix the JWT refresh logic in auth.py. The session is called Fix Auth Bug.",
     "expected_title": "Fix Auth Bug"},
    {"id": "t3", "desc": "Long first line (not a title)",
     "prompt": "Please fix the JWT refresh logic in auth.py because it's broken since the last deploy and users are getting 401 errors\n\nThe session title should be Fix Auth Bug.",
     "expected_title": "Fix Auth Bug"},
    {"id": "t4", "desc": "Empty first line",
     "prompt": "\nFix Auth Bug\n\nPlease fix the JWT refresh logic.",
     "expected_title": "Fix Auth Bug"},
]

MAX_TITLE_LEN = 60


def parse_title_first_line(prompt: str) -> str | None:
    """Parse title from standalone first line (short, no period)."""
    lines = prompt.strip().splitlines()
    if not lines:
        return None
    first = lines[0].strip()
    if first and len(first) <= MAX_TITLE_LEN and not first.endswith("."):
        return first
    return None


def parse_title_anywhere(prompt: str) -> str | None:
    """Baseline: try to find title mentioned anywhere."""
    m = re.search(r'(?:title|session|called)\s+(?:is\s+|should be\s+)?(.+?)(?:\.|$)',
                  prompt, re.IGNORECASE)
    if m:
        candidate = m.group(1).strip().rstrip(".")
        if len(candidate) <= MAX_TITLE_LEN:
            return candidate
    return None


def main():
    parser = argparse.ArgumentParser(description="Experiment 107")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 65)
    print("EXPERIMENT 107: Review Gate + Hook Re-Check + Session Titles")
    print("=" * 65)
    print("Claude Code /code-review, herdr: COULD NOT RUN.")
    print()

    # Part A: Review gate
    print("Part A: Review Gate (MEASURED — pre-declared fixtures)")
    print("-" * 55)

    gate_correct = 0
    baseline_correct = 0
    gate_tokens = count_tokens(REVIEW_MD + CLAUDE_MD)

    for fix in FIXTURE_DIFFS:
        violations = review_with_rules(fix["diff"], REVIEW_MD)
        gate_pass = len(violations) == 0
        ok = gate_pass == fix["expected_pass"]
        if ok: gate_correct += 1

        base_violations = review_no_rules(fix["diff"])
        base_pass = len(base_violations) == 0
        base_ok = base_pass == fix["expected_pass"]
        if base_ok: baseline_correct += 1

        icon = "OK" if ok else "!!"
        base_icon = "ok" if base_ok else "!!"
        exp = "pass" if fix["expected_pass"] else "FAIL"
        got = "pass" if gate_pass else "FAIL"
        bgot = "pass" if base_pass else "FAIL"
        v_str = ",".join(str(r) for r in fix["violated_rules"]) if fix["violated_rules"] else "-"
        print(f"  [{icon}] {fix['id']}: {fix['desc'][:40]:<42} exp={exp} got={got} "
              f"(base:{bgot} [{base_icon}]) rules:{v_str}")

    print(f"\n  Gate (with REVIEW.md): {gate_correct}/{len(FIXTURE_DIFFS)}")
    print(f"  Baseline (no rules):  {baseline_correct}/{len(FIXTURE_DIFFS)}")
    print(f"  REVIEW.md + CLAUDE.md: {gate_tokens} tokens ({tok_label})")
    print()

    # Part B: Handoff hook re-check
    print("Part B: Handoff Hook Re-Check (MEASURED — pre-declared)")
    print("-" * 55)

    hook_correct = 0
    for case in HANDOFF_CASES:
        result = check_handoff_hooks(case["hooks_present"], PARENT_HOOKS)
        ok = result["pass"] == case["expected_pass"]
        if ok: hook_correct += 1
        icon = "OK" if ok else "!!"
        status = "PASS" if result["pass"] else "FAIL"
        missing = f" missing:{result['missing']}" if result["missing"] else ""
        extra = f" extra:{result['extra']}" if result["extra"] else ""
        print(f"  [{icon}] {case['id']}: {case['desc']:<42} → {status}{missing}{extra}")

    print(f"\n  Hook gate: {hook_correct}/{len(HANDOFF_CASES)}")
    print()

    # Part C: Session title
    print("Part C: Session Title Parsing (MEASURED — string parsing)")
    print("-" * 55)

    title_first_correct = 0
    title_any_correct = 0

    for case in TITLE_CASES:
        first_title = parse_title_first_line(case["prompt"])
        any_title = parse_title_anywhere(case["prompt"])

        first_ok = first_title == case["expected_title"]
        any_ok = any_title == case["expected_title"]
        if first_ok: title_first_correct += 1
        if any_ok: title_any_correct += 1

        icon = "OK" if first_ok else "!!"
        any_icon = "ok" if any_ok else "!!"
        got_first = first_title or "(none)"
        got_any = any_title or "(none)"
        print(f"  [{icon}] {case['id']}: {case['desc']:<35} first='{got_first[:30]}' "
              f"[{any_icon}] any='{got_any[:30]}'")

    print(f"\n  First-line parser: {title_first_correct}/{len(TITLE_CASES)}")
    print(f"  Anywhere parser:  {title_any_correct}/{len(TITLE_CASES)}")
    print()

    # Summary table
    print(f"{'Component':<40} {'Score':>8} {'Baseline':>10}")
    print("-" * 60)
    print(f"{'Review gate (REVIEW.md)':<40} {gate_correct:>6}/{len(FIXTURE_DIFFS)} "
          f"{baseline_correct:>8}/{len(FIXTURE_DIFFS)}")
    print(f"{'Hook re-check':<40} {hook_correct:>6}/{len(HANDOFF_CASES)} {'n/a':>10}")
    print(f"{'Title (first-line)':<40} {title_first_correct:>6}/{len(TITLE_CASES)} "
          f"{title_any_correct:>8}/{len(TITLE_CASES)}")
    print()
    print("Conclusion:")
    print(f"  Review gate: {gate_correct}/{len(FIXTURE_DIFFS)} vs "
          f"baseline {baseline_correct}/{len(FIXTURE_DIFFS)} (no REVIEW.md).")
    print(f"  Hook re-check: {hook_correct}/{len(HANDOFF_CASES)}.")
    print(f"  Title parsing: first-line {title_first_correct}/{len(TITLE_CASES)} vs "
          f"anywhere {title_any_correct}/{len(TITLE_CASES)}.")
    print("  Claude Code /code-review, herdr: COULD NOT RUN.")

    summary = {
        "experiment": "107_review_gate_handoff",
        "simulated": False,
        "claude_code_could_not_run": True,
        "herdr_could_not_run": True,
        "gate_correct": gate_correct,
        "gate_total": len(FIXTURE_DIFFS),
        "baseline_correct": baseline_correct,
        "hook_correct": hook_correct,
        "hook_total": len(HANDOFF_CASES),
        "title_first_correct": title_first_correct,
        "title_any_correct": title_any_correct,
        "title_total": len(TITLE_CASES),
        "review_tokens": gate_tokens,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

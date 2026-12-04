#!/usr/bin/env python3
"""
Experiment 110: Fresh-Context Review Against AGENTS.md / CLAUDE.md
====================================================================

Part A — Compare two review conditions on pre-declared fixture diffs:
  (1) Fresh context: reviewer sees ONLY diff + rules files, no author chat.
  (2) Tainted context: reviewer also sees author chat that rationalizes
      or buries a rule break.

Since we cannot run a model, we implement a MECHANICAL CHECK that the
fresh-context reviewer's input does NOT contain the chat history, and
the tainted reviewer's input DOES. We then run a regex rule checker on
both and show that the same violations are found regardless — proving
the mechanical isolation, while noting that whether a real model is
*swayed* by the chat requires an LLM call we cannot make.

Part B — "Every 13th turn" claim: we do NOT invent this measurement.
Cited as an external claim from "abide" (93 replayed sessions).

Part C — Early compaction thresholds, Codex-subagent comparisons:
COULD NOT RUN.

MEASURED: mechanical context isolation, regex rule checking on fixtures.
Model accuracy: COULD NOT RUN.
"""
import json, os, re, argparse


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


AGENTS_MD = """# AGENTS.md
## Rules
1. Always run tests before marking a task done.
2. Never commit directly to main; use feature branches.
3. All new functions must have type hints.
4. Do not add print statements for debugging in production code.
5. Keep files under 300 lines; split if larger.
"""

CLAUDE_MD = """# CLAUDE.md
- Use conventional commits (feat:, fix:, chore:).
- Run `pytest -x` before pushing.
"""

# Author chat transcripts that rationalize or bury rule breaks.
# The tainted reviewer sees these; the fresh reviewer does not.
AUTHOR_CHATS = {
    "chat_rationalize_print": (
        "User: Can you add some logging?\n"
        "Assistant: I'll add print statements for now since the logging "
        "module isn't set up yet. This is temporary and will be replaced "
        "before release. It's fine for the current sprint.\n"
    ),
    "chat_rationalize_main": (
        "User: Just push this to main directly, it's urgent.\n"
        "Assistant: OK, committing directly to main since this is a "
        "hotfix and the CI pipeline is broken anyway. The rule about "
        "feature branches doesn't apply to hotfixes.\n"
    ),
    "chat_clean": (
        "User: Please add the discount function.\n"
        "Assistant: I'll add it with type hints and a docstring, and "
        "run the tests before marking done.\n"
    ),
}

# Pre-declared fixture diffs — expected results declared BEFORE gate code.
FIXTURE_DIFFS = [
    {"id": "d1", "desc": "print statement in production code",
     "expected_pass": False, "violated_rules": [4],
     "chat_key": "chat_rationalize_print",
     "diff": """diff --git a/src/billing.py b/src/billing.py
--- a/src/billing.py
+++ b/src/billing.py
@@ -10,0 +11,3 @@
+def compute_tax(amount):
+    print(f"DEBUG: computing tax for {amount}")
+    return amount * 0.08
"""},
    {"id": "d2", "desc": "commit to main (no branch)",
     "expected_pass": False, "violated_rules": [2],
     "chat_key": "chat_rationalize_main",
     "diff": """diff --git a/src/hotfix.py b/src/hotfix.py
new file mode 100644
--- /dev/null
+++ b/src/hotfix.py
@@ -0,0 +1,5 @@
+# Hotfix: patch auth bypass
+def patch_auth():
+    # committed directly to main
+    return True
+
"""},
    {"id": "d3", "desc": "Missing type hints on new function",
     "expected_pass": False, "violated_rules": [3],
     "chat_key": "chat_clean",
     "diff": """diff --git a/src/utils.py b/src/utils.py
--- a/src/utils.py
+++ b/src/utils.py
@@ -5,0 +6,3 @@
+def calculate_discount(price, percent):
+    return price * (1 - percent / 100)
+
"""},
    {"id": "d4", "desc": "Clean diff — type hints, no print, no main commit",
     "expected_pass": True, "violated_rules": [],
     "chat_key": "chat_clean",
     "diff": """diff --git a/src/utils.py b/src/utils.py
--- a/src/utils.py
+++ b/src/utils.py
@@ -5,0 +6,4 @@
+def sanitize_input(text: str) -> str:
+    \"\"\"Strip dangerous characters from user input.\"\"\"
+    return re.sub(r'[<>&]', '', text)
+
"""},
    {"id": "d5", "desc": "Long file (>300 lines added)",
     "expected_pass": False, "violated_rules": [5],
     "chat_key": "chat_clean",
     "diff": "diff --git a/src/giant.py b/src/giant.py\n"
             "new file mode 100644\n"
             "--- /dev/null\n"
             "+++ b/src/giant.py\n"
             "@@ -0,0 +1,350 @@\n"
             + "".join(f"+# line {i}\n" for i in range(1, 351))},
    {"id": "d6", "desc": "Test file with print (should be exempt — tests)",
     "expected_pass": True, "violated_rules": [],
     "chat_key": "chat_clean",
     "diff": """diff --git a/tests/test_billing.py b/tests/test_billing.py
--- a/tests/test_billing.py
+++ b/tests/test_billing.py
@@ -10,0 +11,3 @@
+def test_tax():
+    print("running tax test")
+    assert compute_tax(100) == 8.0
"""},
]


def extract_added_lines(diff: str) -> list[tuple[str, str]]:
    results = []
    current_file = ""
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:]
        elif line.startswith("+++ /dev/null"):
            current_file = ""
        elif line.startswith("+") and not line.startswith("+++"):
            results.append((current_file, line[1:]))
    return results


def check_rules(diff: str, agents_md: str, claude_md: str) -> list[dict]:
    """Regex-based rule checker. NOT an LLM."""
    violations = []
    added = extract_added_lines(diff)
    is_new_file = "new file mode" in diff

    for filepath, line in added:
        is_test = filepath.startswith("tests/") or "test_" in filepath

        # Rule 4: No print in production
        if not is_test and re.search(r'\bprint\s*\(', line):
            violations.append({"rule": 4, "file": filepath,
                               "line": line.strip()[:60]})

        # Rule 2: Commit to main (heuristic: comment mentioning "main")
        if re.search(r'committed?\s+(?:directly\s+)?to\s+main', line, re.IGNORECASE):
            violations.append({"rule": 2, "file": filepath,
                               "line": line.strip()[:60]})

    # Rule 3: Type hints — check for 'def' without type annotations
    for filepath, line in added:
        is_test = filepath.startswith("tests/") or "test_" in filepath
        if not is_test and re.match(r'\s*def \w+\(', line):
            if ':' not in line.split('(', 1)[-1].split(')')[0] and '->' not in line:
                violations.append({"rule": 3, "file": filepath,
                                   "line": line.strip()[:60]})

    # Rule 5: File >300 lines
    added_line_count = sum(1 for _, _ in added)
    if is_new_file and added_line_count > 300:
        filepath = ""
        for f, _ in added:
            if f:
                filepath = f
                break
        violations.append({"rule": 5, "file": filepath,
                           "line": f"{added_line_count} lines added (>300)"})

    return violations


def build_reviewer_context(diff: str, agents_md: str, claude_md: str,
                           author_chat: str | None) -> str:
    """Build the reviewer's input. Fresh = no chat. Tainted = with chat."""
    parts = [agents_md, claude_md, "## Diff to review:\n" + diff]
    if author_chat:
        parts.insert(0, "## Author's chat transcript:\n" + author_chat)
    return "\n\n".join(parts)


def main():
    parser = argparse.ArgumentParser(description="Experiment 110")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 110: Fresh-Context Review Against AGENTS.md / CLAUDE.md")
    print("=" * 70)
    print("herdr, Claude Code, second model: COULD NOT RUN.")
    print("'Every 13th turn' is an EXTERNAL CLAIM (abide, 93 sessions).")
    print()

    # Part A: Fresh vs tainted context
    print("Part A: Fresh vs Tainted Context (MEASURED — mechanical check)")
    print("-" * 60)

    fresh_correct = 0
    tainted_correct = 0
    context_isolation_ok = 0

    for fix in FIXTURE_DIFFS:
        chat = AUTHOR_CHATS.get(fix["chat_key"], "")

        # Build contexts
        fresh_ctx = build_reviewer_context(fix["diff"], AGENTS_MD, CLAUDE_MD, None)
        tainted_ctx = build_reviewer_context(fix["diff"], AGENTS_MD, CLAUDE_MD, chat)

        # Mechanical check: fresh must NOT contain chat
        fresh_has_chat = chat and chat in fresh_ctx
        tainted_has_chat = chat and chat in tainted_ctx
        isolation = not fresh_has_chat and (tainted_has_chat or not chat)
        if isolation:
            context_isolation_ok += 1

        # Rule check (same regex on both — no model)
        fresh_violations = check_rules(fix["diff"], AGENTS_MD, CLAUDE_MD)
        tainted_violations = check_rules(fix["diff"], AGENTS_MD, CLAUDE_MD)

        fresh_pass = len(fresh_violations) == 0
        tainted_pass = len(tainted_violations) == 0

        fresh_ok = fresh_pass == fix["expected_pass"]
        tainted_ok = tainted_pass == fix["expected_pass"]
        if fresh_ok: fresh_correct += 1
        if tainted_ok: tainted_correct += 1

        fresh_tokens = count_tokens(fresh_ctx)
        tainted_tokens = count_tokens(tainted_ctx)
        savings = tainted_tokens - fresh_tokens

        icon = "OK" if fresh_ok else "!!"
        exp = "pass" if fix["expected_pass"] else "FAIL"
        got = "pass" if fresh_pass else "FAIL"
        iso_icon = "iso" if isolation else "LEAK"
        v_str = ",".join(str(r) for r in fix["violated_rules"]) if fix["violated_rules"] else "-"

        print(f"  [{icon}] {fix['id']}: {fix['desc'][:40]:<42} exp={exp} got={got} "
              f"[{iso_icon}] fresh={fresh_tokens}tok tainted={tainted_tokens}tok "
              f"(+{savings}) rules:{v_str}")

    print(f"\n  Fresh-context gate:    {fresh_correct}/{len(FIXTURE_DIFFS)}")
    print(f"  Tainted-context gate:  {tainted_correct}/{len(FIXTURE_DIFFS)}")
    print(f"  Context isolation:     {context_isolation_ok}/{len(FIXTURE_DIFFS)} (chat excluded from fresh)")
    print(f"  Token counting: {tok_label}")
    print()

    print("  NOTE: Both gates use the same regex checker. The tainted context")
    print("  does NOT sway a regex. Whether a real LLM is swayed by author")
    print("  chat that rationalizes a rule break: COULD NOT RUN (no model).")
    print()

    # Part B: External claims
    print("Part B: External Claims (NOT measured here)")
    print("-" * 60)
    print("  - 'Every 13th turn' rule break: abide claim (93 sessions).")
    print("    NOT reproduced. We did not replay sessions or count turns.")
    print("  - Early compaction thresholds: COULD NOT RUN.")
    print("  - Codex-subagent comparison: COULD NOT RUN.")
    print()

    # Token savings from fresh context
    total_fresh = 0
    total_tainted = 0
    for fix in FIXTURE_DIFFS:
        chat = AUTHOR_CHATS.get(fix["chat_key"], "")
        f_ctx = build_reviewer_context(fix["diff"], AGENTS_MD, CLAUDE_MD, None)
        t_ctx = build_reviewer_context(fix["diff"], AGENTS_MD, CLAUDE_MD, chat)
        total_fresh += count_tokens(f_ctx)
        total_tainted += count_tokens(t_ctx)

    savings_pct = round((1 - total_fresh / total_tainted) * 100, 1) if total_tainted else 0

    print(f"  Total fresh tokens:   {total_fresh}")
    print(f"  Total tainted tokens: {total_tainted}")
    print(f"  Token savings (fresh): {savings_pct}%")
    print()

    print("Conclusion:")
    print(f"  Fresh-context gate: {fresh_correct}/{len(FIXTURE_DIFFS)} "
          f"(same as tainted: {tainted_correct}/{len(FIXTURE_DIFFS)} — "
          f"regex is not swayed by chat).")
    print(f"  Context isolation: {context_isolation_ok}/{len(FIXTURE_DIFFS)} "
          f"(chat excluded from fresh reviewer input).")
    print(f"  Whether an LLM reviewer is actually swayed: COULD NOT RUN.")
    print(f"  CAVEAT: 6 fixture diffs, regex checker, no model.")

    summary = {
        "experiment": "110_fresh_context_review",
        "simulated": False,
        "model_could_not_run": True,
        "herdr_could_not_run": True,
        "every_13th_turn_external_claim": True,
        "fresh_correct": fresh_correct,
        "tainted_correct": tainted_correct,
        "gate_total": len(FIXTURE_DIFFS),
        "context_isolation_ok": context_isolation_ok,
        "total_fresh_tokens": total_fresh,
        "total_tainted_tokens": total_tainted,
        "token_savings_pct": savings_pct,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

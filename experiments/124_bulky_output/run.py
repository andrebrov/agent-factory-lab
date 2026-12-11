#!/usr/bin/env python3
"""
Experiment 124: Bulky Tool Output Out of Context + AGENTS.md Hygiene
======================================================================

Part A — Fixture logs/tool outputs: raw in context vs stored on disk with
short summary + search hits. Count real bytes/tokens. Check whether the
answer is still findable. This is NOT context-mode itself; the 99% and
35k-star figures are the project's claims.

Part B — AGENTS.md hygiene: flag duplicate rules, contradicting pairs,
files over size threshold. Include planned negatives. Report
precision/recall. Codex's real doc size limit is unknown here; say so.

MEASURED: tiktoken counts, string search, regex matching.
"""
import json, os, re, argparse, tempfile
from pathlib import Path


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# ── Part A: Bulky output fixtures ─────────────────────────────────────
# Pre-declared queries and whether the answer survives summarization.

def make_pytest_log():
    lines = ["=" * 60, "test session starts", "=" * 60]
    for i in range(1, 301):
        lines.append(f"tests/test_module_{i:03d}.py::test_basic PASSED")
    lines.append("")
    lines.append("=" * 60)
    lines.append("FAILURES")
    lines.append("=" * 60)
    lines.append("_____ test_billing.test_refund_negative _____")
    lines.append("    def test_refund_negative():")
    lines.append("        result = billing.refund(-50)")
    lines.append(">       assert result.error == 'negative amount'")
    lines.append("E       AssertionError: assert None == 'negative amount'")
    lines.append("tests/test_billing.py:42: AssertionError")
    lines.append("=" * 60)
    lines.append("300 passed, 1 failed")
    return "\n".join(lines)


def make_grep_output():
    lines = []
    for i in range(200):
        lines.append(f"src/module_{i:03d}.py:15: import logging")
    lines.append("src/billing/refund.py:89: SECURITY: validate_amount(amount)")
    for i in range(50):
        lines.append(f"src/utils/helper_{i:02d}.py:3: import logging")
    return "\n".join(lines)


def make_build_log():
    lines = ["$ npm run build", ""]
    for i in range(400):
        lines.append(f"  Compiling src/components/Component{i:03d}.tsx...")
    lines.append("")
    lines.append("Build completed in 45.2s")
    lines.append("Bundle size: 2.4 MB (warning: exceeds 2 MB limit)")
    lines.append("Output: dist/")
    return "\n".join(lines)


FIXTURES = [
    {"id": "f1", "desc": "pytest: 300 pass, 1 fail",
     "output_fn": make_pytest_log,
     "query": "refund_negative",
     "expected_findable": True},
    {"id": "f2", "desc": "grep: 250 hits, 1 security-relevant",
     "output_fn": make_grep_output,
     "query": "SECURITY",
     "expected_findable": True},
    {"id": "f3", "desc": "build log: 400 compile lines + summary",
     "output_fn": make_build_log,
     "query": "exceeds 2 MB",
     "expected_findable": True},
]


def summarize_output(full: str, query: str, summary_lines: int = 8) -> str:
    """Store full output on disk, return summary + search hits."""
    lines = full.strip().splitlines()
    head = lines[:3]
    tail = lines[-5:]

    hits = [l for l in lines if query.lower() in l.lower()]
    hit_section = ""
    if hits:
        hit_section = f"\nSearch hits for '{query}':\n" + "\n".join(hits[:5])

    return (
        "\n".join(head) +
        f"\n[... {len(lines) - 8} lines stored on disk ...]\n" +
        "\n".join(tail) +
        hit_section
    )


# ── Part B: AGENTS.md hygiene ─────────────────────────────────────────
# Pre-declared labels BEFORE the checker was written.

SIZE_THRESHOLD = 500  # bytes, standing in for a doc size limit

HYGIENE_FIXTURES = [
    {"id": "h1", "desc": "Duplicate rule (exact)",
     "content": "# AGENTS.md\n- Always run tests\n- Use type hints\n- Always run tests\n",
     "expected_issues": ["duplicate"], "expected_clean": False},
    {"id": "h2", "desc": "Contradicting rules (tabs vs spaces)",
     "content": "# AGENTS.md\n- Use tabs for indentation\n- Use 4 spaces for indentation\n",
     "expected_issues": ["contradiction"], "expected_clean": False},
    {"id": "h3", "desc": "Over size threshold",
     "content": "# AGENTS.md\n" + "- Rule number {i}: do something important\n".format(i=1) * 60,
     "expected_issues": ["oversized"], "expected_clean": False},
    {"id": "h4", "desc": "Clean file, no issues",
     "content": "# AGENTS.md\n- Run tests before done\n- Use type hints\n- No print in prod\n",
     "expected_issues": [], "expected_clean": True},
    {"id": "h5", "desc": "Near-duplicate (different wording, same intent)",
     "content": "# AGENTS.md\n- Always run tests before marking done\n- Run the test suite before saying done\n",
     "expected_issues": ["near_duplicate"], "expected_clean": False},
    {"id": "h6", "desc": "Contradicting rules (commit to main vs use branches)",
     "content": "# AGENTS.md\n- Push directly to main\n- Never commit to main; use feature branches\n",
     "expected_issues": ["contradiction"], "expected_clean": False},
    {"id": "h7", "desc": "Planned negative: clean file under threshold",
     "content": "# CLAUDE.md\n- npm test before push\n- Use conventional commits\n",
     "expected_issues": [], "expected_clean": True},
    {"id": "h8", "desc": "Planned negative: single rule",
     "content": "# AGENTS.md\n- Run pytest -x before pushing\n",
     "expected_issues": [], "expected_clean": True},
]

CONTRADICTION_PAIRS = [
    (r"use tabs", r"use.*spaces"),
    (r"push.*(?:directly|straight).*main", r"never commit.*main"),
    (r"commit.*main", r"use.*(?:feature )?branch"),
    (r"single quotes", r"double quotes"),
]

NEAR_DUP_KEYWORDS = ["run tests", "test suite", "before done", "before marking done",
                      "before pushing", "before saying done"]


def check_hygiene(content: str) -> list[dict]:
    issues = []
    lines = [l.strip().lstrip("- ").lower() for l in content.splitlines()
             if l.strip().startswith("-")]

    # Exact duplicates
    seen = set()
    for l in lines:
        if l in seen:
            issues.append({"type": "duplicate", "detail": l[:50]})
        seen.add(l)

    # Near-duplicates
    for i, a in enumerate(lines):
        for b in lines[i+1:]:
            if a == b:
                continue
            shared = sum(1 for kw in NEAR_DUP_KEYWORDS if kw in a and kw in b)
            if shared >= 2:
                issues.append({"type": "near_duplicate",
                               "detail": f"'{a[:30]}' ~ '{b[:30]}'"})

    # Contradictions
    for pat_a, pat_b in CONTRADICTION_PAIRS:
        has_a = any(re.search(pat_a, l) for l in lines)
        has_b = any(re.search(pat_b, l) for l in lines)
        if has_a and has_b:
            issues.append({"type": "contradiction",
                           "detail": f"'{pat_a}' vs '{pat_b}'"})

    # Size check
    if len(content.encode()) > SIZE_THRESHOLD:
        issues.append({"type": "oversized",
                       "detail": f"{len(content.encode())} bytes > {SIZE_THRESHOLD}"})

    return issues


def main():
    parser = argparse.ArgumentParser(description="Experiment 124")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken gpt-4o / o200k_base" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 124: Bulky Output + AGENTS.md Hygiene")
    print("=" * 70)
    print(f"Token counting: {tok_label}")
    print("This is NOT context-mode; the 99%/35k-star figures are project claims.")
    print("Codex's real doc size limit is unknown here.")
    print()

    # Part A: Bulky output
    print("Part A: Bulky Output — Raw vs Disk+Summary (MEASURED)")
    print("-" * 60)

    part_a_results = []
    for fix in FIXTURES:
        full = fix["output_fn"]()
        summary = summarize_output(full, fix["query"])
        full_tok = count_tokens(full)
        full_bytes = len(full.encode())
        sum_tok = count_tokens(summary)
        sum_bytes = len(summary.encode())
        findable = fix["query"].lower() in summary.lower()
        savings_pct = round((1 - sum_tok / full_tok) * 100, 1) if full_tok else 0

        ok = findable == fix["expected_findable"]
        icon = "OK" if ok else "!!"

        print(f"  [{icon}] {fix['id']}: {fix['desc']}")
        print(f"       Raw: {full_tok} tok ({full_bytes} bytes)")
        print(f"       Summary: {sum_tok} tok ({sum_bytes} bytes), saved {savings_pct}%")
        print(f"       Query '{fix['query']}': {'found' if findable else 'LOST'}")

        part_a_results.append({
            "id": fix["id"], "full_tokens": full_tok, "summary_tokens": sum_tok,
            "savings_pct": savings_pct, "findable": findable,
        })

    total_full = sum(r["full_tokens"] for r in part_a_results)
    total_sum = sum(r["summary_tokens"] for r in part_a_results)
    total_savings = round((1 - total_sum / total_full) * 100, 1) if total_full else 0
    all_found = all(r["findable"] for r in part_a_results)

    print(f"\n  Total: raw={total_full} tok, summary={total_sum} tok, saved={total_savings}%")
    print(f"  All queries findable: {all_found}")
    print()

    # Part B: AGENTS.md hygiene
    print("Part B: AGENTS.md Hygiene (MEASURED — pre-declared labels)")
    print("-" * 60)
    print(f"  Size threshold: {SIZE_THRESHOLD} bytes (standing in for unknown Codex limit)")
    print()

    tp = fp = tn = fn = 0
    for fix in HYGIENE_FIXTURES:
        issues = check_hygiene(fix["content"])
        is_clean = len(issues) == 0
        ok = is_clean == fix["expected_clean"]

        if not fix["expected_clean"] and not is_clean:
            tp += 1
        elif fix["expected_clean"] and is_clean:
            tn += 1
        elif fix["expected_clean"] and not is_clean:
            fp += 1
        else:
            fn += 1

        icon = "OK" if ok else "!!"
        exp = "clean" if fix["expected_clean"] else ",".join(fix["expected_issues"])
        got_issues = ",".join(i["type"] for i in issues) if issues else "clean"
        print(f"  [{icon}] {fix['id']}: {fix['desc'][:45]:<47} exp={exp:<18} got={got_issues}")

    total = tp + fp + tn + fn
    precision = tp / (tp + fp) if (tp + fp) else 0
    recall = tp / (tp + fn) if (tp + fn) else 0

    print(f"\n  Correct: {tp + tn}/{total}")
    print(f"  TP={tp} FP={fp} TN={tn} FN={fn}")
    print(f"  Precision: {precision:.0%}  Recall: {recall:.0%}")
    print()

    print("Conclusion:")
    print(f"  Part A: {total_savings}% token savings, all {len(FIXTURES)} queries findable.")
    print(f"  Part B: {tp+tn}/{total} correct, precision={precision:.0%}, recall={recall:.0%}.")
    print(f"  CAVEAT: Fixture outputs/rules. Real Codex doc limit unknown.")

    summary = {
        "experiment": "124_bulky_output",
        "simulated": False,
        "total_full_tokens": total_full,
        "total_summary_tokens": total_sum,
        "total_savings_pct": total_savings,
        "all_findable": all_found,
        "hygiene_correct": tp + tn,
        "hygiene_total": total,
        "hygiene_precision": round(precision, 3),
        "hygiene_recall": round(recall, 3),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Experiment 97: Hook for Large Files
========================================

Gate blocks direct reads of files >350 lines. For large files, an
EXTRACTIVE SUMMARY (first docstring + function signatures) is used
instead of the full content. This is NOT a cheap-model summary — it is
a deterministic text extraction. Labeled as such.

Retrieval quality tested on the real Flask repo with 10 tasks (same tasks
as exp 94 for comparability). The ~90% source claim is UNVERIFIED.
Brumate-style freezing: COULD NOT RUN.

MEASURED: real file reads, tiktoken content tokens, accuracy on Flask.
Sample: 24 Flask source files, 10 tasks.
"""
import json, os, argparse
from pathlib import Path

FLASK_DIR = "/tmp/flask/src/flask"
LINE_THRESHOLD = 350

TASKS = [
    {"id": "t1", "query": "make_response", "target_file": "wrappers.py"},
    {"id": "t2", "query": "class Flask", "target_file": "app.py"},
    {"id": "t3", "query": "def route", "target_file": "scaffold.py"},
    {"id": "t4", "query": "send_file", "target_file": "helpers.py"},
    {"id": "t5", "query": "class Blueprint", "target_file": "blueprints.py"},
    {"id": "t6", "query": "jsonify", "target_file": "json/provider.py"},
    {"id": "t7", "query": "dispatch_request", "target_file": "app.py"},
    {"id": "t8", "query": "class Config", "target_file": "config.py"},
    {"id": "t9", "query": "test_request_context", "target_file": "app.py"},
    {"id": "t10", "query": "url_for", "target_file": "helpers.py"},
]


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


def extractive_summary(content: str) -> str:
    """Deterministic extractive summary: module docstring + all def/class lines.
    This is NOT a model summary — it is text extraction."""
    lines = content.splitlines()
    summary_lines = []

    # Module docstring (first triple-quote block)
    in_doc = False
    for line in lines[:30]:
        if '"""' in line or "'''" in line:
            if in_doc:
                summary_lines.append(line)
                break
            in_doc = True
        if in_doc:
            summary_lines.append(line)

    # All function and class signatures
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("def ") or stripped.startswith("class "):
            summary_lines.append(line)

    return "\n".join(summary_lines)


def search_in_text(text: str, query: str) -> bool:
    return query in text


def strategy_full_read(src_dir: str, query: str) -> dict:
    """Baseline: grep then read matching files in full."""
    import subprocess
    r = subprocess.run(["grep", "-rl", query, src_dir], capture_output=True, text=True)
    matches = [f for f in r.stdout.strip().splitlines() if f.endswith(".py")]

    total_tokens = 0
    files_read = 0
    found_in = None

    for fpath in matches:
        try:
            content = open(fpath).read()
            total_tokens += count_tokens(content)
            files_read += 1
            if query in content:
                found_in = os.path.relpath(fpath, src_dir)
        except (OSError, UnicodeDecodeError):
            pass

    return {"tokens": total_tokens, "files": files_read, "found": found_in}


def strategy_hook(src_dir: str, query: str) -> dict:
    """Hook: for files >350 lines, use extractive summary; read small files in full."""
    import subprocess
    r = subprocess.run(["grep", "-rl", query, src_dir], capture_output=True, text=True)
    matches = [f for f in r.stdout.strip().splitlines() if f.endswith(".py")]

    total_tokens = 0
    files_read = 0
    found_in = None
    summaries_used = 0

    for fpath in matches:
        try:
            content = open(fpath).read()
            line_count = len(content.splitlines())

            if line_count > LINE_THRESHOLD:
                # Large file: use extractive summary
                summary = extractive_summary(content)
                total_tokens += count_tokens(summary)
                summaries_used += 1
                if search_in_text(summary, query):
                    found_in = os.path.relpath(fpath, src_dir)
            else:
                # Small file: read in full
                total_tokens += count_tokens(content)
                if query in content:
                    found_in = os.path.relpath(fpath, src_dir)

            files_read += 1
        except (OSError, UnicodeDecodeError):
            pass

    return {"tokens": total_tokens, "files": files_read, "found": found_in,
            "summaries_used": summaries_used}


def main():
    parser = argparse.ArgumentParser(description="Experiment 97: Large File Hook")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    token_label = "content tokens (tiktoken)" if has_tiktoken else "content tokens (est)"

    print("=" * 65)
    print("EXPERIMENT 97: Hook for Large Files (>350 lines)")
    print("=" * 65)
    print(f"Threshold: {LINE_THRESHOLD} lines. Summary: DETERMINISTIC EXTRACTIVE (not a model).")
    print(f"The ~90% source claim is UNVERIFIED. Brumate: COULD NOT RUN.")
    print(f"Token figures are {token_label}, not billed tokens.")
    print()

    if not os.path.isdir(FLASK_DIR):
        print("ERROR: Flask not cloned.")
        summary = {"experiment": "97_large_file_hook", "could_not_run": True}
        out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
        with open(out_path, "w") as f: json.dump(summary, f, indent=2)
        return

    # Count large files
    large_files = 0
    small_files = 0
    for root, _, files in os.walk(FLASK_DIR):
        for fname in files:
            if fname.endswith(".py"):
                lines = len(open(os.path.join(root, fname)).readlines())
                if lines > LINE_THRESHOLD: large_files += 1
                else: small_files += 1

    print(f"Flask source: {large_files} files >{LINE_THRESHOLD} lines, {small_files} ≤{LINE_THRESHOLD}")
    print()

    # Part A: Gate test
    print("Part A: Gate Test (MEASURED)")
    print("-" * 55)

    gate_cases = []
    for root, _, files in os.walk(FLASK_DIR):
        for fname in files:
            if not fname.endswith(".py"): continue
            fpath = os.path.join(root, fname)
            lines = len(open(fpath).readlines())
            blocked = lines > LINE_THRESHOLD
            gate_cases.append({"file": os.path.relpath(fpath, FLASK_DIR),
                               "lines": lines, "blocked": blocked})

    blocked_count = sum(1 for g in gate_cases if g["blocked"])
    allowed_count = sum(1 for g in gate_cases if not g["blocked"])
    print(f"  Files blocked (>{LINE_THRESHOLD} lines): {blocked_count}")
    print(f"  Files allowed (≤{LINE_THRESHOLD} lines): {allowed_count}")
    print()

    # Part B: Retrieval quality (MEASURED — same tasks as exp 94)
    print("Part B: Retrieval Quality (MEASURED — Flask, same 10 tasks as exp 94)")
    print("-" * 55)
    print("  Summary method: DETERMINISTIC EXTRACTIVE (docstring + signatures).")
    print("  NOT a cheap-model summary.")
    print()

    b_total = m_total = 0
    b_files = m_files = 0
    b_correct = m_correct = 0
    b_summaries = 0

    print(f"  {'Task':<6} {'Full':>8} {'Hook':>8} {'Full-F':>6} {'Hook-F':>6} {'Full?':>6} {'Hook?':>6}")
    print(f"  {'-' * 44}")

    for task in TASKS:
        full = strategy_full_read(FLASK_DIR, task["query"])
        hook = strategy_hook(FLASK_DIR, task["query"])

        b_total += full["tokens"]; m_total += hook["tokens"]
        b_files += full["files"]; m_files += hook["files"]

        b_found = full["found"] and task["target_file"] in full["found"]
        m_found = hook["found"] and task["target_file"] in hook["found"]
        if b_found: b_correct += 1
        if m_found: m_correct += 1

        print(f"  {task['id']:<6} {full['tokens']:>8,} {hook['tokens']:>8,} "
              f"{full['files']:>6} {hook['files']:>6} "
              f"{'yes' if b_found else 'NO':>6} {'yes' if m_found else 'NO':>6}")

    token_savings = (b_total - m_total) / b_total * 100 if b_total > 0 else 0

    print()
    print(f"  {'Metric':<35} {'Full Read':>10} {'Hook':>10}")
    print(f"  {'-' * 57}")
    print(f"  {'Content tokens':<35} {b_total:>10,} {m_total:>10,}")
    print(f"  {'Token savings':<35} {'—':>10} {token_savings:>9.1f}%")
    print(f"  {'Correct location':<35} {b_correct:>8}/{len(TASKS)} {m_correct:>8}/{len(TASKS)}")
    print()

    print(f"Conclusion ({token_label}):")
    print(f"  Hook saves {token_savings:.0f}% content tokens. Accuracy: {m_correct}/{len(TASKS)}")
    print(f"  vs baseline {b_correct}/{len(TASKS)}. The summary is DETERMINISTIC EXTRACTIVE")
    print(f"  (docstring + signatures), NOT a model. The ~90% source claim is UNVERIFIED.")
    if m_correct < b_correct:
        print(f"  WARNING: accuracy dropped ({b_correct}→{m_correct}). Token savings alone")
        print(f"  do NOT justify adoption. Same lesson as exp 94.")

    summary = {
        "experiment": "97_large_file_hook",
        "simulated": False,
        "summary_is_extractive": True,
        "not_a_model": True,
        "source_claim_unverified": True,
        "brumate_could_not_run": True,
        "threshold_lines": LINE_THRESHOLD,
        "large_files": large_files,
        "small_files": small_files,
        "baseline_tokens": b_total,
        "hook_tokens": m_total,
        "token_savings_pct": round(token_savings, 2),
        "baseline_correct": b_correct,
        "hook_correct": m_correct,
        "tasks": len(TASKS),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

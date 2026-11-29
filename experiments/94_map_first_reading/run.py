#!/usr/bin/env python3
"""
Experiment 94: Map-First File Reading
=========================================

On a real open-source repo (Flask, 24 source files), compare:
  Baseline: grep then read matching files in full
  Map-first: skeleton map (symbols), then targeted read of relevant ranges

Tasks defined BEFORE writing strategy code. Tokscale could not run
(no real agent session files).

MEASURED: real bytes and tiktoken tokens read, file-read counts.
All token figures are CONTENT TOKENS READ, not billed tokens.
"""
import json, os, subprocess, argparse
from pathlib import Path

FLASK_DIR = "/tmp/flask/src/flask"

# 10 locate-the-code tasks, defined BEFORE strategy code, with known answers
TASKS = [
    {"id": "t1", "query": "def make_response", "target_file": "wrappers.py",
     "desc": "Find the make_response function"},
    {"id": "t2", "query": "class Flask", "target_file": "app.py",
     "desc": "Find the Flask application class"},
    {"id": "t3", "query": "def route", "target_file": "scaffold.py",
     "desc": "Find the route decorator"},
    {"id": "t4", "query": "def send_file", "target_file": "helpers.py",
     "desc": "Find the send_file helper"},
    {"id": "t5", "query": "class Blueprint", "target_file": "blueprints.py",
     "desc": "Find the Blueprint class"},
    {"id": "t6", "query": "def jsonify", "target_file": "json/provider.py",
     "desc": "Find the jsonify function"},
    {"id": "t7", "query": "def dispatch_request", "target_file": "app.py",
     "desc": "Find request dispatching"},
    {"id": "t8", "query": "class Config", "target_file": "config.py",
     "desc": "Find the Config class"},
    {"id": "t9", "query": "def test_request_context", "target_file": "app.py",
     "desc": "Find test_request_context"},
    {"id": "t10", "query": "def url_for", "target_file": "helpers.py",
     "desc": "Find url_for helper"},
]


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


def build_skeleton_map(src_dir: str) -> str:
    """Build a skeleton map: file list + function/class names per file."""
    lines = ["# Skeleton Map"]
    for root, _, files in sorted(os.walk(src_dir)):
        for fname in sorted(files):
            if not fname.endswith(".py"):
                continue
            fpath = os.path.join(root, fname)
            rel = os.path.relpath(fpath, src_dir)
            try:
                content = open(fpath).read()
            except (OSError, UnicodeDecodeError):
                continue

            symbols = []
            for line in content.splitlines():
                stripped = line.lstrip()
                if stripped.startswith("def ") or stripped.startswith("class "):
                    name = stripped.split("(")[0].split(":")[0]
                    symbols.append(name)

            sym_str = ", ".join(symbols[:10])
            if len(symbols) > 10:
                sym_str += f" (+{len(symbols) - 10} more)"
            lines.append(f"  {rel}: {sym_str}")

    return "\n".join(lines)


def strategy_grep_full(src_dir: str, query: str) -> dict:
    """Baseline: grep for the query, then read matching files in full."""
    r = subprocess.run(["grep", "-rl", query, src_dir],
                       capture_output=True, text=True)
    matches = [f for f in r.stdout.strip().splitlines() if f.endswith(".py")]

    total_bytes = 0
    total_tokens = 0
    files_read = 0
    found_in = None

    for fpath in matches:
        try:
            content = open(fpath).read()
            total_bytes += len(content.encode())
            total_tokens += count_tokens(content)
            files_read += 1
            if query in content:
                found_in = os.path.relpath(fpath, src_dir)
        except (OSError, UnicodeDecodeError):
            pass

    return {"bytes_read": total_bytes, "tokens_read": total_tokens,
            "files_read": files_read, "found_in": found_in}


def strategy_map_first(src_dir: str, query: str, skeleton_map: str) -> dict:
    """Map-first: search the skeleton, then read only the relevant file."""
    map_tokens = count_tokens(skeleton_map)
    total_tokens = map_tokens
    total_bytes = len(skeleton_map.encode())
    files_read = 0
    found_in = None

    # Search the skeleton for the query
    target_file = None
    for line in skeleton_map.splitlines():
        if query.replace("def ", "").replace("class ", "") in line:
            # Extract filename from "  filename.py: symbols"
            parts = line.strip().split(":")
            if parts:
                target_file = parts[0].strip()
                break

    if target_file:
        fpath = os.path.join(src_dir, target_file)
        if os.path.exists(fpath):
            content = open(fpath).read()
            total_bytes += len(content.encode())
            total_tokens += count_tokens(content)
            files_read += 1
            if query.split()[-1] in content:
                found_in = target_file

    return {"bytes_read": total_bytes, "tokens_read": total_tokens,
            "files_read": files_read, "found_in": found_in,
            "map_tokens": map_tokens}


def main():
    parser = argparse.ArgumentParser(description="Experiment 94: Map-First Reading")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    token_label = "content tokens (tiktoken)" if has_tiktoken else "content tokens (est)"

    print("=" * 65)
    print("EXPERIMENT 94: Map-First File Reading")
    print("=" * 65)
    print(f"Repo: Flask ({FLASK_DIR})")
    print(f"Token figures are CONTENT TOKENS READ, not billed tokens.")
    print(f"Tokscale: COULD NOT RUN (no real agent session files).")
    print(f"Tasks: {len(TASKS)} (defined before strategy code)")
    print()

    if not os.path.isdir(FLASK_DIR):
        print("ERROR: Flask not cloned. Run: git clone --depth 1 https://github.com/pallets/flask.git /tmp/flask")
        summary = {"experiment": "94_map_first_reading", "could_not_run": True, "reason": "Flask not cloned"}
        out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
        with open(out_path, "w") as f: json.dump(summary, f, indent=2)
        return

    skeleton = build_skeleton_map(FLASK_DIR)
    map_tokens = count_tokens(skeleton)
    total_py_files = sum(1 for _, _, fs in os.walk(FLASK_DIR) for f in fs if f.endswith(".py"))

    print(f"Source files: {total_py_files}")
    print(f"Skeleton map: {map_tokens} tokens, {len(skeleton.splitlines())} lines")
    print()

    print(f"{'Task':<6} {'Baseline':>10} {'Map-1st':>8} {'B-files':>7} {'M-files':>7} {'B-found':>8} {'M-found':>8}")
    print("-" * 60)

    b_total_tokens = 0
    m_total_tokens = 0
    b_total_files = 0
    m_total_files = 0
    b_correct = 0
    m_correct = 0

    task_results = []
    for task in TASKS:
        b = strategy_grep_full(FLASK_DIR, task["query"])
        m = strategy_map_first(FLASK_DIR, task["query"], skeleton)

        b_found_correct = b["found_in"] is not None and task["target_file"] in b["found_in"]
        m_found_correct = m["found_in"] is not None and task["target_file"] in m["found_in"]

        b_total_tokens += b["tokens_read"]
        m_total_tokens += m["tokens_read"]
        b_total_files += b["files_read"]
        m_total_files += m["files_read"]
        if b_found_correct: b_correct += 1
        if m_found_correct: m_correct += 1

        task_results.append({
            "task": task["id"], "query": task["query"],
            "baseline_tokens": b["tokens_read"], "map_tokens": m["tokens_read"],
            "baseline_files": b["files_read"], "map_files": m["files_read"],
            "baseline_found": b_found_correct, "map_found": m_found_correct,
        })

        print(f"  {task['id']:<4} {b['tokens_read']:>10,} {m['tokens_read']:>8,} "
              f"{b['files_read']:>7} {m['files_read']:>7} "
              f"{'yes' if b_found_correct else 'NO':>8} {'yes' if m_found_correct else 'NO':>8}")

    token_savings = (b_total_tokens - m_total_tokens) / b_total_tokens * 100 if b_total_tokens > 0 else 0
    file_savings = (b_total_files - m_total_files) / b_total_files * 100 if b_total_files > 0 else 0

    print()
    print(f"{'Metric':<40} {'Baseline':>10} {'Map-First':>10}")
    print("-" * 62)
    print(f"{'Total content tokens read':<40} {b_total_tokens:>10,} {m_total_tokens:>10,}")
    print(f"{'Token savings':<40} {'—':>10} {token_savings:>9.1f}%")
    print(f"{'Total file reads':<40} {b_total_files:>10} {m_total_files:>10}")
    print(f"{'File read savings':<40} {'—':>10} {file_savings:>9.1f}%")
    print(f"{'Correct location found':<40} {b_correct:>8}/{len(TASKS)} {m_correct:>8}/{len(TASKS)}")
    print(f"{'Map overhead (once)':<40} {'0':>10} {map_tokens:>10}")
    print()
    print(f"Conclusion ({token_label}):")
    print(f"  Map-first saves {token_savings:.0f}% tokens and {file_savings:.0f}% file reads.")
    print(f"  Baseline finds {b_correct}/{len(TASKS)}, map-first finds {m_correct}/{len(TASKS)}.")
    print(f"  Map costs {map_tokens} tokens (amortized over {len(TASKS)} tasks).")
    print(f"  Repo: Flask (real, 24 .py files). Tokscale: COULD NOT RUN.")

    summary = {
        "experiment": "94_map_first_reading",
        "simulated": False,
        "repo": "flask",
        "source_files": total_py_files,
        "tasks": len(TASKS),
        "baseline_total_tokens": b_total_tokens,
        "map_total_tokens": m_total_tokens,
        "token_savings_pct": round(token_savings, 2),
        "baseline_files": b_total_files,
        "map_files": m_total_files,
        "file_savings_pct": round(file_savings, 2),
        "baseline_correct": b_correct,
        "map_correct": m_correct,
        "map_overhead_tokens": map_tokens,
        "tokscale_could_not_run": True,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

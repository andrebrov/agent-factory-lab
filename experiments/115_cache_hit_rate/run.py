#!/usr/bin/env python3
"""
Experiment 115: Prompt-Cache Hit-Rate Accounting + Offloading Long Output
===========================================================================

Part A — Hit-rate calculator over fixture Anthropic usage records.
Correct formula: cache_read / (input + cache_read + cache_creation).
Naive formula: cache_read / input (wrong — input excludes cached).
Cache-break detector via prefix hashing.

Part B — Worker-offload: compare main-context tokens when grep/test output
goes into the main context vs when a worker script runs the command and
returns only a short summary. Worker is a SCRIPT, not a model.

No Anthropic API, no Haiku. External claims (~1/10 vs ~9/10 hits, ~36k
for 6 MCP servers) cited only.

MEASURED: arithmetic on fixtures, tiktoken counts on real repo output.
"""
import json, os, hashlib, subprocess, sys, argparse


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


# ── Part A: Fixture usage records ─────────────────────────────────────
# Shaped like Anthropic's usage fields. Pre-declared.

FIXTURE_SESSIONS = [
    {"turn": 1, "desc": "Initial turn, no cache",
     "usage": {"input_tokens": 800, "cache_read_input_tokens": 0,
               "cache_creation_input_tokens": 1200},
     "prefix_hash": "aaa111", "cache_break": False, "break_reason": None},
    {"turn": 2, "desc": "Cache hit on stable prefix",
     "usage": {"input_tokens": 50, "cache_read_input_tokens": 1200,
               "cache_creation_input_tokens": 0},
     "prefix_hash": "aaa111", "cache_break": False, "break_reason": None},
    {"turn": 3, "desc": "Cache hit again",
     "usage": {"input_tokens": 60, "cache_read_input_tokens": 1200,
               "cache_creation_input_tokens": 0},
     "prefix_hash": "aaa111", "cache_break": False, "break_reason": None},
    {"turn": 4, "desc": "Model switch breaks cache",
     "usage": {"input_tokens": 900, "cache_read_input_tokens": 0,
               "cache_creation_input_tokens": 1300},
     "prefix_hash": "bbb222", "cache_break": True, "break_reason": "model_switch"},
    {"turn": 5, "desc": "New cache fills after switch",
     "usage": {"input_tokens": 55, "cache_read_input_tokens": 1300,
               "cache_creation_input_tokens": 0},
     "prefix_hash": "bbb222", "cache_break": False, "break_reason": None},
    {"turn": 6, "desc": "Tool-list edit breaks cache",
     "usage": {"input_tokens": 850, "cache_read_input_tokens": 0,
               "cache_creation_input_tokens": 1400},
     "prefix_hash": "ccc333", "cache_break": True, "break_reason": "tool_edit"},
    {"turn": 7, "desc": "Timestamp in system prompt breaks cache",
     "usage": {"input_tokens": 820, "cache_read_input_tokens": 0,
               "cache_creation_input_tokens": 1250},
     "prefix_hash": "ddd444", "cache_break": True, "break_reason": "timestamp"},
    {"turn": 8, "desc": "Cache hit on new prefix",
     "usage": {"input_tokens": 45, "cache_read_input_tokens": 1250,
               "cache_creation_input_tokens": 0},
     "prefix_hash": "ddd444", "cache_break": False, "break_reason": None},
]


def correct_hit_rate(sessions: list[dict]) -> float:
    total_read = sum(s["usage"]["cache_read_input_tokens"] for s in sessions)
    total_all = sum(s["usage"]["input_tokens"] + s["usage"]["cache_read_input_tokens"]
                    + s["usage"]["cache_creation_input_tokens"] for s in sessions)
    return total_read / total_all if total_all else 0


def naive_hit_rate(sessions: list[dict]) -> float:
    total_read = sum(s["usage"]["cache_read_input_tokens"] for s in sessions)
    total_input = sum(s["usage"]["input_tokens"] for s in sessions)
    return total_read / total_input if total_input else 0


def detect_cache_breaks(sessions: list[dict]) -> list[dict]:
    detections = []
    prev_hash = None
    for s in sessions:
        broke = prev_hash is not None and s["prefix_hash"] != prev_hash
        detections.append({"turn": s["turn"], "detected_break": broke})
        prev_hash = s["prefix_hash"]
    return detections


# ── Part B: Worker offload on Flask ───────────────────────────────────

FLASK_REPO = "/tmp/flask-repo"


def run_in_main_context(repo: str, cmd: str) -> str:
    """Run a command and return its full output (as it would appear in main context)."""
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=repo,
                       timeout=30)
    return (r.stdout + r.stderr)[:50000]


def run_in_worker(repo: str, cmd: str, summary_lines: int = 5) -> str:
    """Worker runs the command and returns only a short summary."""
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True, cwd=repo,
                       timeout=30)
    full = (r.stdout + r.stderr).strip()
    lines = full.splitlines()
    if len(lines) <= summary_lines * 2:
        return full
    head = lines[:summary_lines]
    tail = lines[-summary_lines:]
    return "\n".join(head) + f"\n[... {len(lines) - summary_lines*2} lines omitted by worker ...]\n" + "\n".join(tail)


def main():
    parser = argparse.ArgumentParser(description="Experiment 115")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken gpt-4o / o200k_base" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 115: Cache Hit-Rate Accounting + Worker Offload")
    print("=" * 70)
    print("No Anthropic API, no Haiku. External claims cited only.")
    print(f"Token counting: {tok_label}")
    print()

    # Part A: Hit-rate calculator
    print("Part A: Cache Hit-Rate Calculator (MEASURED — fixture arithmetic)")
    print("-" * 60)

    correct_rate = correct_hit_rate(FIXTURE_SESSIONS)
    naive_rate = naive_hit_rate(FIXTURE_SESSIONS)

    print(f"  Correct formula: cache_read / (input + cache_read + cache_creation)")
    print(f"  Naive formula:   cache_read / input_tokens (WRONG — excludes cached)")
    print()

    total_input = sum(s["usage"]["input_tokens"] for s in FIXTURE_SESSIONS)
    total_read = sum(s["usage"]["cache_read_input_tokens"] for s in FIXTURE_SESSIONS)
    total_create = sum(s["usage"]["cache_creation_input_tokens"] for s in FIXTURE_SESSIONS)
    total_all = total_input + total_read + total_create

    print(f"  Fixture totals over {len(FIXTURE_SESSIONS)} turns:")
    print(f"    input_tokens:          {total_input:>6}")
    print(f"    cache_read:            {total_read:>6}")
    print(f"    cache_creation:        {total_create:>6}")
    print(f"    total (all three):     {total_all:>6}")
    print()
    print(f"  Correct hit rate: {correct_rate:.1%}")
    print(f"  Naive hit rate:   {naive_rate:.1%} (INFLATED — denominator too small)")
    print(f"  Difference:       {naive_rate - correct_rate:+.1%}")
    print()
    print(f"  (External claim: GitHub ~1/10 vs ~9/10 hits; not measured here)")
    print()

    # Cache-break detector
    print("  Cache-Break Detector (prefix hashing):")
    detections = detect_cache_breaks(FIXTURE_SESSIONS)
    detect_correct = 0
    for s, d in zip(FIXTURE_SESSIONS, detections):
        ok = d["detected_break"] == s["cache_break"]
        if ok: detect_correct += 1
        icon = "OK" if ok else "!!"
        reason = s["break_reason"] or "-"
        print(f"    [{icon}] turn {s['turn']}: detected={d['detected_break']}, "
              f"expected={s['cache_break']}, reason={reason}")

    print(f"\n  Detector: {detect_correct}/{len(FIXTURE_SESSIONS)}")
    print()

    # Part B: Worker offload
    print("Part B: Worker Offload (MEASURED — real repo, script worker)")
    print("-" * 60)

    flask_exists = os.path.isdir(FLASK_REPO)
    offload_results = []

    if flask_exists:
        cmds = [
            ("grep -rn 'def route' src/flask/", "grep for route definitions"),
            ("find . -name '*.py' | head -40", "list Python files"),
            ("wc -l src/flask/*.py", "line counts of Flask source"),
        ]

        print(f"  Repo: Flask ({FLASK_REPO})")
        print(f"  Worker is a SCRIPT (subprocess), not a model.")
        print()
        print(f"  {'Command':<45} {'Main ctx':>10} {'Worker':>10} {'Saved':>7}")
        print(f"  {'-' * 75}")

        for cmd, desc in cmds:
            main_out = run_in_main_context(FLASK_REPO, cmd)
            worker_out = run_in_worker(FLASK_REPO, cmd)
            main_tok = count_tokens(main_out)
            worker_tok = count_tokens(worker_out)
            saved_pct = round((1 - worker_tok / main_tok) * 100, 1) if main_tok > 0 else 0
            print(f"  {desc:<45} {main_tok:>8}tk {worker_tok:>8}tk {saved_pct:>6.1f}%")
            offload_results.append({
                "cmd": desc, "main_tokens": main_tok,
                "worker_tokens": worker_tok, "saved_pct": saved_pct,
            })

        total_main = sum(r["main_tokens"] for r in offload_results)
        total_worker = sum(r["worker_tokens"] for r in offload_results)
        total_saved_pct = round((1 - total_worker / total_main) * 100, 1) if total_main else 0

        print(f"\n  Total: main={total_main}tk, worker={total_worker}tk, saved={total_saved_pct}%")
    else:
        print(f"  Flask repo not found at {FLASK_REPO}; skipping offload test.")
        total_main = total_worker = 0
        total_saved_pct = 0

    print()
    print(f"  (External claim: ~36k tokens for 6 MCP servers; not measured here)")
    print()

    print("Conclusion:")
    print(f"  Correct hit rate {correct_rate:.1%} vs naive {naive_rate:.1%} "
          f"(naive inflated by {naive_rate - correct_rate:+.1%}).")
    print(f"  Cache-break detector: {detect_correct}/{len(FIXTURE_SESSIONS)}.")
    if flask_exists:
        print(f"  Worker offload: {total_saved_pct}% token savings on 3 Flask commands.")
    print(f"  External claims (1/10 vs 9/10 hits, 36k for 6 MCP): cited only.")

    summary = {
        "experiment": "115_cache_hit_rate",
        "simulated": False,
        "api_could_not_run": True,
        "correct_hit_rate": round(correct_rate, 4),
        "naive_hit_rate": round(naive_rate, 4),
        "detector_correct": detect_correct,
        "detector_total": len(FIXTURE_SESSIONS),
        "offload_total_main_tokens": total_main,
        "offload_total_worker_tokens": total_worker,
        "offload_saved_pct": total_saved_pct,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Experiment 108: Cap Tool Output at ~2,000 Tokens
===================================================

Compare three strategies on fixture tasks that produce long output:
  (a) uncapped — full output returned to agent context
  (b) first-2K — first ~2,000 content tokens only
  (c) head+tail — head and tail totalling ~2,000 tokens

Pre-declared tasks include one where the important failure is at the
END of the log. "Accuracy" here means "the needed line was still visible
in the capped output," NOT model accuracy on a coding benchmark.

MEASURED: real tiktoken counts on fixture outputs, real string search.
No Codex, no Claude Code. The HarnessTax 14–26% result is an EXTERNAL
CLAIM (UC Berkeley + Arena, 11,887 runs, Codex only); we did not
reproduce it.
"""
import json, os, argparse


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


def cap_first_n(text: str, max_tokens: int) -> str:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        tokens = enc.encode(text)
        if len(tokens) <= max_tokens:
            return text
        return enc.decode(tokens[:max_tokens]) + "\n[... truncated, showing first ~2000 tokens]"
    except ImportError:
        words = text.split()
        limit = int(max_tokens / 1.33)
        if len(words) <= limit:
            return text
        return " ".join(words[:limit]) + "\n[... truncated]"


def cap_head_tail(text: str, max_tokens: int) -> str:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        tokens = enc.encode(text)
        if len(tokens) <= max_tokens:
            return text
        half = max_tokens // 2
        head = enc.decode(tokens[:half])
        tail = enc.decode(tokens[-half:])
        return head + "\n[... middle truncated ...]\n" + tail
    except ImportError:
        words = text.split()
        limit = int(max_tokens / 1.33)
        if len(words) <= limit:
            return text
        half = limit // 2
        return " ".join(words[:half]) + "\n[... middle truncated ...]\n" + " ".join(words[-half:])


CAP_TOKENS = 2000

# ── Pre-declared fixture tasks ────────────────────────────────────────
# Declared BEFORE cap code was written. Each has a "needle" that must
# survive capping for the agent to know what failed.

def make_pytest_output_fail_at_end():
    """Long pytest output where the failing assertion is at the bottom."""
    lines = ["=" * 70, "test session starts", "=" * 70]
    for i in range(1, 201):
        lines.append(f"tests/test_module_{i:03d}.py::test_basic PASSED")
    lines.append("")
    lines.append("=" * 70)
    lines.append("FAILURES")
    lines.append("=" * 70)
    lines.append("_____ test_module_201.test_critical_auth _____")
    lines.append("")
    lines.append("    def test_critical_auth():")
    lines.append("        result = auth.validate_token(expired_token)")
    lines.append(">       assert result.is_valid is False")
    lines.append("E       AssertionError: assert True is False")
    lines.append("E        +  where True = TokenResult(is_valid=True, expired=True).is_valid")
    lines.append("")
    lines.append("tests/test_module_201.py:42: AssertionError")
    lines.append("=" * 70)
    lines.append("200 passed, 1 failed")
    return "\n".join(lines)


def make_build_log_error_at_top():
    """Build log where the error is near the top (compilation error), then
    long warnings follow."""
    lines = ["$ make build", "cc -Wall -Werror src/main.c -o build/main"]
    lines.append("src/main.c:15:5: error: implicit declaration of function 'process_data'")
    lines.append("   15 |     process_data(input);")
    lines.append("      |     ^~~~~~~~~~~~")
    for i in range(300):
        lines.append(f"src/utils.c:{100+i}: warning: unused variable 'tmp_{i}'")
    lines.append("make: *** [Makefile:12: build/main] Error 1")
    return "\n".join(lines)


def make_server_log_crash_in_middle():
    """Server log where the OOM crash is in the middle, surrounded by
    routine request logs."""
    lines = []
    for i in range(150):
        lines.append(f"2026-12-04T10:{i//60:02d}:{i%60:02d}Z INFO  GET /api/health 200 12ms")
    lines.append("2026-12-04T10:02:30Z ERROR OutOfMemoryError: Java heap space")
    lines.append("2026-12-04T10:02:30Z ERROR   at com.app.DataCache.loadAll(DataCache.java:89)")
    lines.append("2026-12-04T10:02:30Z ERROR   at com.app.Server.handleRequest(Server.java:142)")
    lines.append("2026-12-04T10:02:31Z FATAL Server shutting down due to OOM")
    for i in range(150):
        lines.append(f"2026-12-04T10:02:{32+i//60:02d}Z WARN  Connection refused (server down)")
    return "\n".join(lines)


def make_short_output():
    """Short output that fits within the cap. Verifies cap is a no-op."""
    return "$ pytest tests/test_auth.py -v\ntest_auth.py::test_login PASSED\ntest_auth.py::test_logout PASSED\n1 passed in 0.3s"


FIXTURE_TASKS = [
    {"id": "t1", "desc": "pytest: 200 pass, 1 fail at END",
     "output_fn": make_pytest_output_fail_at_end,
     "needle": "assert result.is_valid is False",
     "needle_location": "end"},
    {"id": "t2", "desc": "build log: compile error at TOP",
     "output_fn": make_build_log_error_at_top,
     "needle": "implicit declaration of function 'process_data'",
     "needle_location": "top"},
    {"id": "t3", "desc": "server log: OOM crash in MIDDLE",
     "output_fn": make_server_log_crash_in_middle,
     "needle": "OutOfMemoryError: Java heap space",
     "needle_location": "middle"},
    {"id": "t4", "desc": "short output (under cap)",
     "output_fn": make_short_output,
     "needle": "PASSED",
     "needle_location": "all"},
]

STRATEGIES = [
    {"name": "uncapped", "fn": lambda text: text},
    {"name": "first-2K", "fn": lambda text: cap_first_n(text, CAP_TOKENS)},
    {"name": "head+tail", "fn": lambda text: cap_head_tail(text, CAP_TOKENS)},
]


def main():
    parser = argparse.ArgumentParser(description="Experiment 108")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 70)
    print("EXPERIMENT 108: Cap Tool Output at ~2,000 Tokens")
    print("=" * 70)
    print("No Codex, no Claude Code. HarnessTax 14–26% is an EXTERNAL CLAIM.")
    print(f"Token counting: {tok_label}. Cap target: {CAP_TOKENS} tokens.")
    print("'Accuracy' = the needed line is still visible, NOT model benchmark.")
    print()

    results_table = []

    for task in FIXTURE_TASKS:
        full_output = task["output_fn"]()
        full_tokens = count_tokens(full_output)
        print(f"Task {task['id']}: {task['desc']}")
        print(f"  Full output: {full_tokens} tokens. Needle at: {task['needle_location']}")

        for strat in STRATEGIES:
            capped = strat["fn"](full_output)
            capped_tokens = count_tokens(capped)
            needle_found = task["needle"] in capped
            savings_pct = round((1 - capped_tokens / full_tokens) * 100, 1) if full_tokens > 0 else 0

            icon = "OK" if needle_found else "LOST"
            print(f"    {strat['name']:<12} → {capped_tokens:>6} tokens "
                  f"({savings_pct:>5.1f}% saved) needle: {icon}")

            results_table.append({
                "task": task["id"],
                "strategy": strat["name"],
                "full_tokens": full_tokens,
                "capped_tokens": capped_tokens,
                "savings_pct": savings_pct,
                "needle_found": needle_found,
                "needle_location": task["needle_location"],
            })

        print()

    # Summary
    print("Summary Table:")
    print(f"  {'Task':<5} {'Needle at':<8} {'Strategy':<12} {'Tokens':>7} {'Saved':>7} {'Needle':>7}")
    print(f"  {'-' * 50}")
    for r in results_table:
        icon = "found" if r["needle_found"] else "LOST"
        print(f"  {r['task']:<5} {r['needle_location']:<8} {r['strategy']:<12} "
              f"{r['capped_tokens']:>7} {r['savings_pct']:>6.1f}% {icon:>7}")

    print()

    # Accuracy summary per strategy
    for strat in STRATEGIES:
        rows = [r for r in results_table if r["strategy"] == strat["name"]]
        found = sum(1 for r in rows if r["needle_found"])
        avg_savings = sum(r["savings_pct"] for r in rows) / len(rows) if rows else 0
        print(f"  {strat['name']:<12}: {found}/{len(rows)} needles found, "
              f"avg {avg_savings:.1f}% token savings")

    print()

    # Modeled cost
    uncapped_total = sum(r["full_tokens"] for r in results_table if r["strategy"] == "uncapped")
    for strat in STRATEGIES:
        rows = [r for r in results_table if r["strategy"] == strat["name"]]
        total = sum(r["capped_tokens"] for r in rows)
        pct = round((1 - total / uncapped_total) * 100, 1) if uncapped_total else 0
        print(f"  MODELED total ({strat['name']}): {total:,} tokens ({pct}% saved)")

    print()
    print("Conclusion:")
    first2k_lost = sum(1 for r in results_table
                       if r["strategy"] == "first-2K" and not r["needle_found"])
    ht_lost = sum(1 for r in results_table
                  if r["strategy"] == "head+tail" and not r["needle_found"])
    print(f"  first-2K lost {first2k_lost} needle(s) — "
          f"{'UNSAFE when failure is at end' if first2k_lost > 0 else 'safe on these fixtures'}")
    print(f"  head+tail lost {ht_lost} needle(s) — "
          f"{'some needles lost' if ht_lost > 0 else 'safe on these fixtures'}")
    print(f"  HarnessTax 14–26% (Codex only) is an external claim; not reproduced here.")
    print(f"  CAVEAT: 4 fixture tasks, not real agent runs. 'Accuracy' = needle visibility.")

    summary = {
        "experiment": "108_cap_tool_output",
        "simulated": False,
        "codex_could_not_run": True,
        "harnesstax_external_claim": "14-26% savings, Codex only",
        "cap_tokens": CAP_TOKENS,
        "tasks": len(FIXTURE_TASKS),
        "results": results_table,
    }

    # Per-strategy summary
    for strat in STRATEGIES:
        rows = [r for r in results_table if r["strategy"] == strat["name"]]
        key = strat["name"].replace("+", "_").replace("-", "_")
        summary[f"{key}_found"] = sum(1 for r in rows if r["needle_found"])
        summary[f"{key}_total"] = len(rows)
        summary[f"{key}_avg_savings"] = round(
            sum(r["savings_pct"] for r in rows) / len(rows), 1) if rows else 0

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

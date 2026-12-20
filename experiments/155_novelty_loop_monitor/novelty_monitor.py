#!/usr/bin/env python3
"""
Novelty-window loop/livelock monitor.

Reads a JSONL trace of tool calls and flags a livelock when the last N
tool_call entries contain zero unseen (tool, target, args_hash) signatures.

Usage:
  python3 novelty_monitor.py <trace.jsonl> [--window N] [--json]
  python3 novelty_monitor.py --batch <dir> [--window N] [--json]
"""
import json
import sys
import argparse
import time
from pathlib import Path


def analyze_trace(lines, window_size=5):
    """Analyze a JSONL trace for livelock via novelty-window detection.

    Returns dict with detection result and metadata.
    """
    tool_calls = []
    all_signatures = set()
    compaction_count = 0
    write_targets = set()

    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue

        if entry.get("type") == "system" and entry.get("event") == "context_compacted":
            compaction_count += 1
            continue

        if entry.get("type") != "tool_call":
            continue

        sig = (entry.get("tool", ""), entry.get("target", ""), entry.get("args_hash", ""))
        is_novel = sig not in all_signatures
        all_signatures.add(sig)

        is_write = entry.get("tool", "") in ("Edit", "Write", "Create")
        if is_write:
            write_targets.add(entry.get("target", ""))

        tool_calls.append({
            "step": entry.get("step", len(tool_calls) + 1),
            "sig": sig,
            "is_novel": is_novel,
            "is_write": is_write,
        })

    total_steps = len(tool_calls)
    if total_steps < window_size:
        return {
            "verdict": "too_short",
            "total_steps": total_steps,
            "window_size": window_size,
            "loop_detected_at_step": None,
            "novel_in_window": total_steps,
            "compaction_events": compaction_count,
        }

    loop_detected_at = None
    for i in range(window_size, total_steps + 1):
        window = tool_calls[i - window_size:i]
        novel_count = sum(1 for tc in window if tc["is_novel"])
        write_count = sum(1 for tc in window if tc["is_write"] and tc["is_novel"])

        if novel_count == 0 and write_count == 0:
            loop_detected_at = window[-1]["step"]
            break

    last_window = tool_calls[-window_size:]
    final_novel = sum(1 for tc in last_window if tc["is_novel"])

    return {
        "verdict": "livelock_detected" if loop_detected_at else "working_normally",
        "total_steps": total_steps,
        "window_size": window_size,
        "loop_detected_at_step": loop_detected_at,
        "novel_in_final_window": final_novel,
        "compaction_events": compaction_count,
        "distinct_write_targets": len(write_targets),
        "distinct_signatures": len(all_signatures),
    }


def hard_step_cap_would_trigger(total_steps, cap):
    return total_steps >= cap


def evaluate_trace_file(filepath, window_sizes=(4, 5, 6), step_caps=(10, 15, 25)):
    """Evaluate a single trace file with multiple window sizes and compare to step caps."""
    with open(filepath) as f:
        lines = f.readlines()

    results = {"file": str(filepath)}
    total_steps = 0

    for w in window_sizes:
        t0 = time.monotonic_ns()
        r = analyze_trace(lines, window_size=w)
        elapsed_us = (time.monotonic_ns() - t0) / 1000
        r["latency_us"] = round(elapsed_us, 1)
        results[f"window_{w}"] = r
        total_steps = r["total_steps"]

    results["hard_cap_results"] = {}
    for cap in step_caps:
        results["hard_cap_results"][f"cap_{cap}"] = {
            "would_trigger": hard_step_cap_would_trigger(total_steps, cap),
            "steps_at_trigger": min(total_steps, cap),
            "wasted_steps_before_trigger": min(total_steps, cap),
        }

    return results


def main():
    parser = argparse.ArgumentParser(description="Novelty-window loop monitor")
    parser.add_argument("trace", nargs="?", help="JSONL trace file")
    parser.add_argument("--batch", help="Directory of JSONL trace files")
    parser.add_argument("--window", type=int, default=5, help="Window size (default: 5)")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    if args.batch:
        traces = sorted(Path(args.batch).glob("*.jsonl"))
        all_results = []
        for t in traces:
            r = evaluate_trace_file(t)
            all_results.append(r)
            if not args.json:
                w5 = r.get("window_5", {})
                detect_step = w5.get('loop_detected_at_step')
                detect_str = str(detect_step) if detect_step is not None else "—"
                print(f"{t.name:45s}  verdict={w5.get('verdict','?'):20s}  "
                      f"detect_at={detect_str:>4}  "
                      f"steps={w5.get('total_steps',0):>3}  "
                      f"latency={w5.get('latency_us',0):>8.1f}µs")
        if args.json:
            print(json.dumps(all_results, indent=2))
    elif args.trace:
        r = analyze_trace(open(args.trace).readlines(), window_size=args.window)
        if args.json:
            print(json.dumps(r, indent=2))
        else:
            print(f"verdict: {r['verdict']}")
            print(f"loop_detected_at_step: {r.get('loop_detected_at_step', '—')}")
            print(f"total_steps: {r['total_steps']}")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()

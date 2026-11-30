#!/usr/bin/env python3
"""
Experiment 96: Resource Limit for Heavy Jobs
================================================

A job queue with configurable slots. Baseline: unlimited concurrency.
Resource metrics tested on fixture values, NOT real worktrees.

MEASURED: real concurrency behavior (threading). Resource display: fixture.
Did NOT run on herdr or real worktrees.
Sample: 6 heavy jobs, 2 slots, 3 fixture resource snapshots.
"""
import json, os, time, threading, argparse
from collections import deque


class HeavyJobQueue:
    """Fixed-slot queue for heavy jobs (test runs, builds)."""

    def __init__(self, max_slots: int):
        self.max_slots = max_slots
        self.semaphore = threading.Semaphore(max_slots)
        self.running = 0
        self.peak_running = 0
        self.completed = 0
        self.wait_times = []
        self.lock = threading.Lock()

    def submit(self, job_fn, job_id: str, duration: float):
        submitted_at = time.monotonic()

        self.semaphore.acquire()
        started_at = time.monotonic()
        wait = started_at - submitted_at
        with self.lock:
            self.wait_times.append(wait)
            self.running += 1
            self.peak_running = max(self.peak_running, self.running)

        try:
            job_fn(job_id, duration)
        finally:
            with self.lock:
                self.running -= 1
                self.completed += 1
            self.semaphore.release()

    def stats(self):
        return {
            "peak_concurrent": self.peak_running,
            "completed": self.completed,
            "max_wait_sec": round(max(self.wait_times), 3) if self.wait_times else 0,
            "avg_wait_sec": round(sum(self.wait_times) / len(self.wait_times), 3) if self.wait_times else 0,
        }


def heavy_job(job_id: str, duration: float):
    time.sleep(duration)


RESOURCE_FIXTURES = [
    {"lane": "lane-1", "pid": 1001, "rss_mb": 450, "cpu_pct": 85, "state": "running",
     "flag": "high_cpu", "desc": "Build consuming high CPU"},
    {"lane": "lane-2", "pid": 1002, "rss_mb": 1200, "cpu_pct": 15, "state": "stalled",
     "flag": "high_memory", "desc": "Test suite with memory leak"},
    {"lane": "lane-3", "pid": 1003, "rss_mb": 120, "cpu_pct": 5, "state": "idle",
     "flag": None, "desc": "Idle lane, low resources"},
]

THRESHOLDS = {"rss_mb": 1000, "cpu_pct": 80}


def flag_resource(snapshot: dict) -> str:
    if snapshot["rss_mb"] > THRESHOLDS["rss_mb"]:
        return "high_memory"
    if snapshot["cpu_pct"] > THRESHOLDS["cpu_pct"]:
        return "high_cpu"
    return None


def main():
    parser = argparse.ArgumentParser(description="Experiment 96: Resource Limit")
    parser.add_argument("--slots", type=int, default=2)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 96: Resource Limit for Heavy Jobs")
    print("=" * 65)
    print(f"Slots: {args.slots}, Jobs: {args.jobs}")
    print("Did NOT run on herdr or real worktrees.")
    print()

    # Part A: Queue concurrency (MEASURED — real threading)
    print("Part A: Job Queue Concurrency (MEASURED — real threading)")
    print("-" * 55)

    # Baseline: unlimited
    baseline_q = HeavyJobQueue(max_slots=args.jobs)
    threads_b = []
    start_b = time.monotonic()
    for i in range(args.jobs):
        t = threading.Thread(target=baseline_q.submit, args=(heavy_job, f"b-{i}", 0.1))
        threads_b.append(t); t.start()
    for t in threads_b: t.join()
    baseline_time = time.monotonic() - start_b
    baseline_stats = baseline_q.stats()

    print(f"  Baseline (unlimited): peak={baseline_stats['peak_concurrent']}, "
          f"time={baseline_time:.3f}s, max_wait={baseline_stats['max_wait_sec']}s")

    # Limited
    limited_q = HeavyJobQueue(max_slots=args.slots)
    threads_l = []
    start_l = time.monotonic()
    for i in range(args.jobs):
        t = threading.Thread(target=limited_q.submit, args=(heavy_job, f"l-{i}", 0.1))
        threads_l.append(t); t.start()
    for t in threads_l: t.join()
    limited_time = time.monotonic() - start_l
    limited_stats = limited_q.stats()

    print(f"  Limited ({args.slots} slots): peak={limited_stats['peak_concurrent']}, "
          f"time={limited_time:.3f}s, max_wait={limited_stats['max_wait_sec']}s")

    enforced = limited_stats["peak_concurrent"] <= args.slots
    overflow_waited = limited_stats["max_wait_sec"] > 0

    print(f"\n  Concurrency enforced (peak ≤ {args.slots}): {enforced}")
    print(f"  Overflow jobs waited: {overflow_waited}")
    print(f"  All jobs completed: {limited_stats['completed'] == args.jobs}")
    print()

    # Part B: Resource flagging (FIXTURE — not real processes)
    print("Part B: Resource Flagging (FIXTURE — not real processes)")
    print("-" * 55)

    flag_correct = 0
    for snap in RESOURCE_FIXTURES:
        detected = flag_resource(snap)
        correct = detected == snap["flag"]
        if correct: flag_correct += 1
        icon = "OK" if correct else "!!"
        print(f"  [{icon}] {snap['lane']:<8} RSS={snap['rss_mb']}MB CPU={snap['cpu_pct']}% "
              f"→ {detected or 'normal'}")

    print(f"\n  Flagging: {flag_correct}/{len(RESOURCE_FIXTURES)} correct")
    print()

    print(f"{'Metric':<40} {'Unlimited':>10} {'Limited':>10}")
    print("-" * 62)
    print(f"{'Peak concurrent jobs':<40} {baseline_stats['peak_concurrent']:>10} {limited_stats['peak_concurrent']:>10}")
    print(f"{'Total wall time':<40} {baseline_time:>9.3f}s {limited_time:>9.3f}s")
    print(f"{'Max wait time':<40} {baseline_stats['max_wait_sec']:>9.3f}s {limited_stats['max_wait_sec']:>9.3f}s")
    print(f"{'All completed':<40} {baseline_stats['completed']:>10} {limited_stats['completed']:>10}")
    print()

    print(f"Conclusion: Queue enforces {args.slots}-slot limit ({enforced}).")
    print(f"Resource flagging: {flag_correct}/{len(RESOURCE_FIXTURES)} on fixtures.")
    print(f"Did NOT run on herdr or real worktrees.")
    print(f"Sample: {args.jobs} jobs, {args.slots} slots, {len(RESOURCE_FIXTURES)} fixture snapshots.")

    summary = {
        "experiment": "96_resource_limit",
        "simulated": False,
        "queue_tested_real_threading": True,
        "resources_fixture_only": True,
        "not_herdr": True,
        "slots": args.slots,
        "jobs": args.jobs,
        "concurrency_enforced": enforced,
        "overflow_waited": overflow_waited,
        "baseline_peak": baseline_stats["peak_concurrent"],
        "limited_peak": limited_stats["peak_concurrent"],
        "baseline_time": round(baseline_time, 3),
        "limited_time": round(limited_time, 3),
        "flag_correct": flag_correct,
        "flag_total": len(RESOURCE_FIXTURES),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

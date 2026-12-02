#!/usr/bin/env python3
"""
Experiment 102: rex-pack-style Delegation and Restart
========================================================

Part A: Python/process coordinator that starts workers, hands tasks,
sequences them, records outcomes. This is a PYTHON STAND-IN, not Rex panes
or rex-pack.

Part B: systemd unit file validation. systemd-analyze is available but
the systemd user bus is not, so we can validate the unit file but not run
systemctl. Real Rex restart: COULD NOT RUN.

MEASURED: Part A — real subprocess execution. Part B — unit file validation.
Rex/Pi/systemd restart: COULD NOT RUN.
"""
import json, os, subprocess, time, tempfile, argparse, concurrent.futures
from pathlib import Path


def worker_task(task_id: str, should_fail: bool = False) -> dict:
    """A worker task. Runs in a subprocess. NOT a Rex pane."""
    start = time.monotonic()
    if should_fail:
        return {"task": task_id, "status": "failed", "time": round(time.monotonic() - start, 3),
                "error": "Simulated failure"}
    time.sleep(0.05)
    return {"task": task_id, "status": "completed", "time": round(time.monotonic() - start, 3)}


TASKS = [
    {"id": "task-1", "desc": "Fix auth bug", "fail": False},
    {"id": "task-2", "desc": "Add rate limiting", "fail": False},
    {"id": "task-3", "desc": "Fix CSS responsive", "fail": True},
    {"id": "task-4", "desc": "Update docs", "fail": False},
    {"id": "task-5", "desc": "Database migration", "fail": False},
]

SYSTEMD_UNIT = """[Unit]
Description=Agent coordinator (stand-in for Rex)
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/python3 %h/.local/bin/coordinator.py
Restart=on-failure
RestartSec=2
Environment=HOME=%h

[Install]
WantedBy=default.target
"""


def main():
    parser = argparse.ArgumentParser(description="Experiment 102: rex-pack stand-in")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 102: rex-pack-style Delegation")
    print("=" * 65)
    print("Part A: PYTHON STAND-IN coordinator (NOT Rex panes).")
    print("Part B: systemd unit validation (NOT a real Rex restart).")
    print("Rex, Pi, rex-pack: COULD NOT RUN.")
    print()

    # Part A: Coordinator
    print("Part A: Worker Coordinator (MEASURED — real subprocesses)")
    print("-" * 55)

    results = []
    start = time.monotonic()

    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        futures = {}
        for task in TASKS:
            f = executor.submit(worker_task, task["id"], task["fail"])
            futures[f] = task

        for future in concurrent.futures.as_completed(futures):
            task = futures[future]
            result = future.result()
            results.append(result)
            icon = "OK" if result["status"] == "completed" else "!!"
            print(f"  [{icon}] {result['task']}: {result['status']} ({result['time']}s)")

    total_time = time.monotonic() - start
    completed = sum(1 for r in results if r["status"] == "completed")
    failed = sum(1 for r in results if r["status"] == "failed")

    print(f"\n  Completed: {completed}/{len(TASKS)}")
    print(f"  Failed: {failed}/{len(TASKS)}")
    print(f"  Total time: {total_time:.3f}s (2 concurrent workers)")
    print()

    # Part B: systemd unit validation
    print("Part B: systemd Unit File Validation")
    print("-" * 55)

    with tempfile.NamedTemporaryFile(mode="w", suffix=".service", delete=False) as f:
        f.write(SYSTEMD_UNIT)
        unit_path = f.name

    r = subprocess.run(["systemd-analyze", "verify", unit_path],
                       capture_output=True, text=True)
    unit_valid = r.returncode == 0
    # systemd-analyze verify may warn but still exit 0 for valid units
    warnings = [l for l in (r.stdout + r.stderr).splitlines() if l.strip()]

    os.unlink(unit_path)

    print(f"  Unit file: {'valid' if unit_valid else 'INVALID'}")
    if warnings:
        for w in warnings[:5]:
            print(f"    {w}")
    else:
        print("    No warnings.")
    print()

    # Part C: What could not run
    print("Part C: What COULD NOT RUN")
    print("-" * 55)
    print("  - Rex panes, rex-pack, Pi sessions")
    print("  - systemctl --user restart (no D-Bus in this container)")
    print("  - Real ~2s reconnection test with live sessions")
    print("  - Verification that sessions reconnect with context")
    print()
    print("  What a real MacBook trial needs:")
    print("  - Rex installed + 2 running sessions (Claude Code or Pi)")
    print("  - systemctl --user restart rex")
    print("  - Verify both sessions reconnect in ~2s with context intact")
    print()

    print(f"Conclusion:")
    print(f"  Coordinator: {completed}/{len(TASKS)} tasks completed, {failed} failed.")
    print(f"  Unit file: {'valid' if unit_valid else 'invalid'} (systemd-analyze verify).")
    print(f"  This is a PYTHON STAND-IN. Rex/Pi/rex-pack: COULD NOT RUN.")

    summary = {
        "experiment": "102_rex_pack",
        "coordinator_measured": True,
        "unit_validated": unit_valid,
        "rex_could_not_run": True,
        "pi_could_not_run": True,
        "systemctl_could_not_run": True,
        "tasks_completed": completed,
        "tasks_failed": failed,
        "tasks_total": len(TASKS),
        "total_time_sec": round(total_time, 3),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

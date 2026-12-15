#!/usr/bin/env python3
"""
Experiment 135: One-Action Workspace Setup vs Step-by-Step
============================================================

Compare a single script that creates a 4-pane tmux layout (implementer,
reviewer, logs, test shell) against issuing the same as separate steps.
Count setup steps, injected setup errors (skipped step, mistyped name),
and timing.

tmux is NOT Rex. Rex Lua actions: COULD NOT RUN.

MEASURED: real tmux commands, real timing.
"""
import json, os, subprocess, time, argparse

TMUX = "tmux"
SESSION_PREFIX = "exp135"
PANES = ["implementer", "reviewer", "logs", "test-shell"]
NUM_RUNS = 5

# Pre-declared error injection: on run 3 step-by-step, skip pane 2 and
# mistype pane 4 name. Declared BEFORE the code runs.
INJECTED_ERRORS = {
    3: {"skip_pane_index": 1, "mistype_pane_index": 3,
        "mistyped_name": "tset-shell"},
}


def tmux_cmd(*args, check=True):
    r = subprocess.run([TMUX] + list(args), capture_output=True, text=True,
                       check=check)
    return r


def kill_session(name: str):
    tmux_cmd("kill-session", "-t", name, check=False)


def one_action_setup(session: str) -> dict:
    """Single script: create session + all panes in one go."""
    kill_session(session)
    start = time.monotonic()

    tmux_cmd("new-session", "-d", "-s", session, "-x", "200", "-y", "50")
    for i, pane in enumerate(PANES[1:], 1):
        tmux_cmd("split-window", "-t", session, "-h" if i % 2 else "-v")

    # Name each pane
    for i, pane in enumerate(PANES):
        tmux_cmd("select-pane", "-t", f"{session}:0.{i}", "-T", pane,
                 check=False)

    elapsed = time.monotonic() - start

    # Verify
    r = tmux_cmd("list-panes", "-t", session, "-F", "#{pane_title}", check=False)
    created_names = [l.strip() for l in r.stdout.strip().splitlines() if l.strip()]

    kill_session(session)
    return {
        "elapsed_ms": round(elapsed * 1000, 1),
        "steps": 1,
        "panes_created": len(created_names),
        "names_correct": sum(1 for n in created_names if n in PANES),
        "errors": 0,
    }


def step_by_step_setup(session: str, run_index: int) -> dict:
    """Sequential: one command per pane, with possible injected errors."""
    kill_session(session)
    start = time.monotonic()
    steps = 0
    errors = 0
    injection = INJECTED_ERRORS.get(run_index, {})

    tmux_cmd("new-session", "-d", "-s", session, "-x", "200", "-y", "50")
    steps += 1

    for i, pane in enumerate(PANES[1:], 1):
        if injection.get("skip_pane_index") == i:
            errors += 1
            continue
        tmux_cmd("split-window", "-t", session, "-h" if i % 2 else "-v")
        steps += 1

    # Name panes
    r = tmux_cmd("list-panes", "-t", session, "-F", "#{pane_index}", check=False)
    pane_indices = [l.strip() for l in r.stdout.strip().splitlines() if l.strip()]

    for i, pane in enumerate(PANES):
        if i >= len(pane_indices):
            break
        name = pane
        if injection.get("mistype_pane_index") == i:
            name = injection["mistyped_name"]
            errors += 1
        tmux_cmd("select-pane", "-t", f"{session}:0.{pane_indices[i]}", "-T",
                 name, check=False)
        steps += 1

    elapsed = time.monotonic() - start

    r = tmux_cmd("list-panes", "-t", session, "-F", "#{pane_title}", check=False)
    created_names = [l.strip() for l in r.stdout.strip().splitlines() if l.strip()]

    kill_session(session)
    return {
        "elapsed_ms": round(elapsed * 1000, 1),
        "steps": steps,
        "panes_created": len(created_names),
        "names_correct": sum(1 for n in created_names if n in PANES),
        "errors": errors,
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 135")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tmux = subprocess.run(["which", "tmux"], capture_output=True).returncode == 0

    print("=" * 70)
    print("EXPERIMENT 135: One-Action vs Step-by-Step Workspace Setup")
    print("=" * 70)
    print(f"tmux installed: {has_tmux}. tmux is NOT Rex.")
    print("Rex Lua actions: COULD NOT RUN.")
    print(f"Panes: {PANES}")
    print(f"Runs: {NUM_RUNS}, error injection on run 3 (step-by-step only)")
    print()

    if not has_tmux:
        print("tmux not installed. Timing: COULD NOT RUN.")
        summary = {"experiment": "135_workspace_setup", "tmux_available": False}
        out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
        with open(out_path, "w") as f:
            json.dump(summary, f, indent=2)
        print(f"\nResults written to {out_path}")
        return

    # One-action runs
    print("One-Action Setup (MEASURED — real tmux, local timing)")
    print("-" * 60)
    one_results = []
    for i in range(1, NUM_RUNS + 1):
        sess = f"{SESSION_PREFIX}-one-{i}"
        r = one_action_setup(sess)
        one_results.append(r)
        print(f"  Run {i}: {r['elapsed_ms']:.1f}ms, {r['panes_created']} panes, "
              f"{r['names_correct']}/{len(PANES)} names, {r['errors']} errors")

    avg_one = sum(r["elapsed_ms"] for r in one_results) / len(one_results)
    total_one_errors = sum(r["errors"] for r in one_results)
    print(f"  Avg: {avg_one:.1f}ms, errors: {total_one_errors}")
    print()

    # Step-by-step runs
    print("Step-by-Step Setup (MEASURED — real tmux, error injection run 3)")
    print("-" * 60)
    step_results = []
    for i in range(1, NUM_RUNS + 1):
        sess = f"{SESSION_PREFIX}-step-{i}"
        r = step_by_step_setup(sess, i)
        step_results.append(r)
        inj = " [INJECTED ERRORS]" if i in INJECTED_ERRORS else ""
        print(f"  Run {i}: {r['elapsed_ms']:.1f}ms, {r['steps']} steps, "
              f"{r['panes_created']} panes, {r['names_correct']}/{len(PANES)} names, "
              f"{r['errors']} errors{inj}")

    avg_step = sum(r["elapsed_ms"] for r in step_results) / len(step_results)
    total_step_errors = sum(r["errors"] for r in step_results)
    avg_steps = sum(r["steps"] for r in step_results) / len(step_results)
    print(f"  Avg: {avg_step:.1f}ms, {avg_steps:.1f} steps, errors: {total_step_errors}")
    print()

    print(f"{'Metric':<30} {'One-action':>12} {'Step-by-step':>14}")
    print("-" * 58)
    print(f"  {'Avg time (ms)':<28} {avg_one:>10.1f} {avg_step:>14.1f}")
    print(f"  {'Avg steps':<28} {'1':>10} {avg_steps:>14.1f}")
    print(f"  {'Total errors ({NUM_RUNS} runs)':<28} {total_one_errors:>10} {total_step_errors:>14}")
    print()

    print("Conclusion:")
    print(f"  One-action: {avg_one:.1f}ms avg, 1 step, {total_one_errors} errors.")
    print(f"  Step-by-step: {avg_step:.1f}ms avg, {avg_steps:.1f} steps, "
          f"{total_step_errors} errors (injected on run 3).")
    print(f"  CAVEAT: tmux, NOT Rex. Local timing only. Rex Lua actions: COULD NOT RUN.")

    summary = {
        "experiment": "135_workspace_setup",
        "tmux_available": True,
        "runs": NUM_RUNS,
        "one_action_avg_ms": round(avg_one, 1),
        "step_by_step_avg_ms": round(avg_step, 1),
        "one_action_errors": total_one_errors,
        "step_by_step_errors": total_step_errors,
        "step_by_step_avg_steps": round(avg_steps, 1),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

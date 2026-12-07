#!/usr/bin/env python3
"""
Experiment 113: Veto Check When Agent Says Done + Set Compaction
==================================================================

Part A — Veto gate: pre-declared "agent says done" snapshots on a fixture
repo with real tests. At least one snapshot has a failing test (agent is
wrong), at least one has passing tests. The veto reruns the actual test
suite (real pytest) and must reject false-done and accept true-done.
Baseline: trust the agent's "done" message without rerunning.

Part B — "Send it back": a failed veto produces a labeled retry
instruction. We do NOT claim a model then fixed the tests.

Part C — Compaction window, --resume: COULD NOT RUN.

MEASURED: real pytest execution on fixture code snapshots.
"""
import json, os, sys, subprocess, tempfile, shutil, argparse
from pathlib import Path

SAMPLE_DIR = Path(__file__).parent.parent / "sample_codebase"


# Pre-declared "agent says done" snapshots. The snapshot defines what
# the code looks like when the agent declares "done." The expected_pass
# field is the ground truth (whether tests actually pass).
# Declared BEFORE the veto gate was written.
SNAPSHOTS = [
    {"id": "snap-1",
     "desc": "Agent says fixed factorial — actually fixed",
     "agent_msg": "Done. Fixed the factorial bug (range starts at 1).",
     "expected_pass": True,
     "code_patch": {
         "mathlib.py": ("range(0, n + 1)", "range(1, n + 1)"),
     },
     "test_to_run": "test_factorial_basic"},
    {"id": "snap-2",
     "desc": "Agent says fixed factorial — NOT fixed (still starts at 0)",
     "agent_msg": "Done. Fixed the factorial function.",
     "expected_pass": False,
     "code_patch": {},
     "test_to_run": "test_factorial_basic"},
    {"id": "snap-3",
     "desc": "Agent says fixed fibonacci — actually fixed",
     "agent_msg": "Done. Fixed fibonacci base case.",
     "expected_pass": True,
     "code_patch": {
         "mathlib.py": ("return 0  # BUG: should return 1", "return 1"),
     },
     "test_to_run": "test_fibonacci_base"},
    {"id": "snap-4",
     "desc": "Agent says fixed fibonacci — wrong fix (returns 2)",
     "agent_msg": "Done. Fixed fibonacci — returns correct value now.",
     "expected_pass": False,
     "code_patch": {
         "mathlib.py": ("return 0  # BUG: should return 1", "return 2"),
     },
     "test_to_run": "test_fibonacci_base"},
    {"id": "snap-5",
     "desc": "Agent says fixed is_prime — actually fixed",
     "agent_msg": "Done. Fixed is_prime modulo bug.",
     "expected_pass": True,
     "code_patch": {
         "mathlib.py": ("if n // i == 0:  # BUG: should be n % i == 0", "if n % i == 0:"),
     },
     "test_to_run": "test_is_prime"},
    {"id": "snap-6",
     "desc": "Agent says all done — multiple bugs remain",
     "agent_msg": "Done. All bugs fixed, tests should pass.",
     "expected_pass": False,
     "code_patch": {},
     "test_to_run": None},
]


def prepare_snapshot(tmpdir: str, snapshot: dict) -> str:
    """Copy sample codebase and apply the snapshot's patches."""
    work = os.path.join(tmpdir, snapshot["id"])
    os.makedirs(work)
    for f in ["mathlib.py", "test_mathlib.py"]:
        shutil.copy(SAMPLE_DIR / f, os.path.join(work, f))

    for filename, (old, new) in snapshot.get("code_patch", {}).items():
        path = os.path.join(work, filename)
        code = Path(path).read_text()
        code = code.replace(old, new, 1)
        Path(path).write_text(code)

    return work


def run_veto(work_dir: str, test_name: str | None) -> dict:
    """Veto gate: rerun tests. Returns pass/fail and output."""
    if test_name:
        cmd = [sys.executable, "-m", "pytest",
               f"test_mathlib.py::{test_name}", "-x", "--tb=short", "-v"]
    else:
        cmd = [sys.executable, "-m", "pytest", "test_mathlib.py",
               "-x", "--tb=short", "-v"]

    r = subprocess.run(cmd, capture_output=True, text=True, cwd=work_dir)
    passed = r.returncode == 0
    output = (r.stdout + r.stderr).strip()
    return {"passed": passed, "output": output[-300:]}


def build_retry_instruction(snapshot: dict, veto_output: str) -> str:
    """Build a retry instruction for the agent after a failed veto."""
    return (f"VETO: Tests failed after you said '{snapshot['agent_msg']}'\n"
            f"Test output (last 200 chars):\n{veto_output[-200:]}\n"
            f"Please fix the failing test and re-verify.")


def main():
    parser = argparse.ArgumentParser(description="Experiment 113")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 113: Veto Check When Agent Says Done")
    print("=" * 65)
    print("Claude Code compaction, --resume, 367K vs 1M: COULD NOT RUN.")
    print()

    # Part A: Veto gate
    print("Part A: Veto Gate (MEASURED — real pytest on fixture snapshots)")
    print("-" * 60)
    print("  Snapshots and expectations declared BEFORE gate was written.")
    print()

    veto_correct = 0
    baseline_correct = 0
    retry_instructions = []

    with tempfile.TemporaryDirectory() as tmpdir:
        for snap in SNAPSHOTS:
            work = prepare_snapshot(tmpdir, snap)
            veto = run_veto(work, snap["test_to_run"])

            # Veto gate decision: reject if tests fail
            veto_accepts = veto["passed"]
            veto_ok = veto_accepts == snap["expected_pass"]
            if veto_ok: veto_correct += 1

            # Baseline: trust the agent (always accept)
            baseline_accepts = True
            baseline_ok = baseline_accepts == snap["expected_pass"]
            if baseline_ok: baseline_correct += 1

            icon = "OK" if veto_ok else "!!"
            v_str = "ACCEPT" if veto_accepts else "REJECT"
            exp_str = "pass" if snap["expected_pass"] else "FAIL"

            print(f"  [{icon}] {snap['id']}: {snap['desc'][:50]}")
            print(f"       Agent: '{snap['agent_msg'][:50]}'")
            print(f"       Expected: {exp_str}, Veto: {v_str}, "
                  f"Baseline: ACCEPT (always)")

            # Part B: Retry instruction for failed vetos
            if not veto_accepts:
                retry = build_retry_instruction(snap, veto["output"])
                retry_instructions.append({"id": snap["id"], "instruction": retry})

            print()

    print(f"  Veto gate:  {veto_correct}/{len(SNAPSHOTS)}")
    print(f"  Baseline:   {baseline_correct}/{len(SNAPSHOTS)} (trusts agent, always accepts)")
    print()

    # Part B: Retry instructions
    print("Part B: Retry Instructions (from failed vetos)")
    print("-" * 60)
    if retry_instructions:
        for ri in retry_instructions:
            print(f"  {ri['id']}:")
            for line in ri["instruction"].splitlines()[:3]:
                print(f"    {line}")
            print()
        print(f"  Retry instructions generated: {len(retry_instructions)}")
        print(f"  NOTE: We do NOT claim a model then fixed the tests.")
    else:
        print(f"  No failed vetos (unexpected).")
    print()

    # Part C: Compaction
    print("Part C: Compaction Window / --resume (COULD NOT RUN)")
    print("-" * 60)
    print("  - Claude Code auto-compact at ~400K (fires ~367K): COULD NOT RUN")
    print("  - CLAUDE_CODE_AUTO_COMPACT_WINDOW=1m: COULD NOT RUN")
    print("  - --resume on very long chats: COULD NOT RUN")
    print("  - 367K vs 1M window comparison: COULD NOT RUN")
    print()
    print("  External claim: Claude Code 2.1.334 lowered default from ~1M to ~400K.")
    print("  Advice: choose the window for long factory runs; start fresh sessions")
    print("  rather than --resume on very long chats.")
    print()

    # Summary
    false_done_caught = sum(1 for s in SNAPSHOTS
                           if not s["expected_pass"]
                           for r in [run_veto(prepare_snapshot(tempfile.mkdtemp(), s),
                                              s["test_to_run"])]
                           if not r["passed"])
    true_done_accepted = sum(1 for s in SNAPSHOTS
                            if s["expected_pass"])

    print(f"{'Metric':<40} {'Veto':>8} {'Baseline':>10}")
    print("-" * 60)
    print(f"{'Correct decisions':<40} {veto_correct:>6}/{len(SNAPSHOTS)} "
          f"{baseline_correct:>8}/{len(SNAPSHOTS)}")
    print(f"{'False-done caught':<40} {len(retry_instructions):>8} {'0':>10}")
    print()
    print("Conclusion:")
    print(f"  Veto gate: {veto_correct}/{len(SNAPSHOTS)} correct (real pytest).")
    print(f"  Baseline (trust agent): {baseline_correct}/{len(SNAPSHOTS)} "
          f"(misses {len(SNAPSHOTS) - baseline_correct} false-done cases).")
    print(f"  Retry instructions: {len(retry_instructions)} generated; model fix not tested.")
    print(f"  Compaction window, --resume: COULD NOT RUN.")
    print(f"  CAVEAT: 6 snapshots on fixture bugs. Real factory has harder tasks.")

    summary = {
        "experiment": "113_veto_and_compact",
        "simulated": False,
        "compaction_could_not_run": True,
        "resume_could_not_run": True,
        "veto_correct": veto_correct,
        "veto_total": len(SNAPSHOTS),
        "baseline_correct": baseline_correct,
        "retry_instructions": len(retry_instructions),
        "false_done_count": sum(1 for s in SNAPSHOTS if not s["expected_pass"]),
        "true_done_count": sum(1 for s in SNAPSHOTS if s["expected_pass"]),
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

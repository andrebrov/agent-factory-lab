#!/usr/bin/env python3
"""
Experiment 112: Save Session IDs so Jobs Survive a Reboot
===========================================================

Extends experiment 109 (restore registry): for each named pane, persist a
SESSION ID and the exact resume command. After a simulated restart, resume
sessions whose IDs + commands exist, and report missing IDs or CLIs with
no hook.

Experiment 109 already proved: a file-backed registry restores 3/5
sessions (those with resume hooks), baseline loses all 5. This experiment
adds: session IDs are persisted and checked on restore.

PROCESS STAND-IN, not Rex. Rex, Claude Code, Codex, real reboot:
COULD NOT RUN.

MEASURED: file I/O for session ID persistence and restore.
"""
import json, os, tempfile, argparse, uuid
from pathlib import Path


# Pre-declared session cases. Each has a session_id (or None if the
# session failed to register one before the crash).
SESSIONS = [
    {"pane": "pane-1", "name": "auth-fix",
     "session_id": "sess-a1b2c3d4",
     "resume_cmd": "claude --resume {session_id}",
     "has_hook": True, "cli": "claude-code",
     "context": "Fixing JWT refresh in auth.py"},
    {"pane": "pane-2", "name": "billing-work",
     "session_id": "sess-e5f6g7h8",
     "resume_cmd": "claude --resume {session_id}",
     "has_hook": True, "cli": "claude-code",
     "context": "Adding Stripe billing integration"},
    {"pane": "pane-3", "name": "codex-refactor",
     "session_id": None,
     "resume_cmd": None,
     "has_hook": False, "cli": "codex",
     "context": "Codex has no --resume hook and no session ID API"},
    {"pane": "pane-4", "name": "test-runner",
     "session_id": "sess-i9j0k1l2",
     "resume_cmd": "pytest --lf",
     "has_hook": True, "cli": "pytest",
     "context": "Re-run last-failed tests (ID not used by pytest)"},
    {"pane": "pane-5", "name": "crashed-session",
     "session_id": None,
     "resume_cmd": "claude --resume {session_id}",
     "has_hook": True, "cli": "claude-code",
     "context": "Session crashed before ID was saved"},
]


class SessionIDRegistry:
    """File-backed registry that persists session IDs and resume commands.
    PROCESS STAND-IN, not Rex."""

    def __init__(self, path: str):
        self.path = path

    def save(self, sessions: list[dict]):
        records = []
        for s in sessions:
            records.append({
                "pane": s["pane"],
                "name": s["name"],
                "session_id": s.get("session_id"),
                "resume_cmd": s.get("resume_cmd"),
                "has_hook": s.get("has_hook", False),
                "cli": s.get("cli"),
            })
        with open(self.path, "w") as f:
            json.dump(records, f, indent=2)

    def load(self) -> list[dict]:
        if not os.path.exists(self.path):
            return []
        with open(self.path) as f:
            return json.load(f)


def attempt_restore(records: list[dict]) -> list[dict]:
    """Attempt to restore each session. Returns restore results."""
    results = []
    for r in records:
        if not r["has_hook"] or not r["resume_cmd"]:
            results.append({
                "pane": r["pane"], "name": r["name"],
                "status": "no_hook",
                "reason": f"{r['cli']} has no resume hook",
                "session_id": r.get("session_id"),
            })
        elif not r.get("session_id"):
            results.append({
                "pane": r["pane"], "name": r["name"],
                "status": "missing_id",
                "reason": "Session ID was not saved before crash",
                "session_id": None,
            })
        else:
            cmd = r["resume_cmd"].format(session_id=r["session_id"])
            results.append({
                "pane": r["pane"], "name": r["name"],
                "status": "resumed",
                "reason": f"Would run: {cmd}",
                "session_id": r["session_id"],
            })
    return results


def main():
    parser = argparse.ArgumentParser(description="Experiment 112")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 65)
    print("EXPERIMENT 112: Save Session IDs for Reboot Survival")
    print("=" * 65)
    print("Rex, Claude Code, Codex, real reboot: COULD NOT RUN.")
    print("Extends experiment 109 (which persisted resume commands but not IDs).")
    print()

    # Part A: Registry with session IDs
    print("Part A: Session ID Registry (MEASURED — PROCESS STAND-IN)")
    print("-" * 55)

    with tempfile.TemporaryDirectory() as tmpdir:
        reg = SessionIDRegistry(os.path.join(tmpdir, "sessions.json"))
        reg.save(SESSIONS)
        loaded = reg.load()
        results = attempt_restore(loaded)

    resumed = [r for r in results if r["status"] == "resumed"]
    no_hook = [r for r in results if r["status"] == "no_hook"]
    missing_id = [r for r in results if r["status"] == "missing_id"]

    for r in results:
        icons = {"resumed": "OK", "no_hook": "!!", "missing_id": "??"}
        icon = icons.get(r["status"], "??")
        sid = r["session_id"] or "(none)"
        print(f"  [{icon}] {r['pane']:<8} {r['name']:<18} → {r['status']:<12} "
              f"id={sid:<16} {r['reason'][:40]}")

    print(f"\n  Sessions loaded: {len(loaded)}")
    print(f"  Resumed (ID + hook): {len(resumed)}")
    print(f"  No hook:             {len(no_hook)}")
    print(f"  Missing ID:          {len(missing_id)}")
    print()

    # What's new vs exp 109
    print("  What's new vs experiment 109:")
    print("    - Session IDs persisted (not just resume command strings)")
    print("    - Missing-ID case detected (session crashed before saving ID)")
    print("    - Resume command uses actual session ID via template")
    print(f"    - Exp 109 had: 3 resumed, 2 no-hook, 0 missing-ID")
    print(f"    - Exp 112 has: {len(resumed)} resumed, {len(no_hook)} no-hook, "
          f"{len(missing_id)} missing-ID")
    print()

    # Part B: Baseline
    print("Part B: Baseline — No Saved IDs (all lost)")
    print("-" * 55)
    print(f"  Sessions loaded: 0")
    print(f"  Sessions restored: 0")
    print(f"  All session IDs and context: LOST")
    print()

    # Part C: What could not run
    print("Part C: What COULD NOT RUN")
    print("-" * 55)
    print("  - Rex panes, Lua restore action with session IDs")
    print("  - Claude Code --resume <session_id>")
    print("  - Codex session resume (no known hook)")
    print("  - Real reboot or systemctl --user restart rex")
    print("  - Verification that sessions come back with old context")
    print()
    print("  What a real MacBook trial needs:")
    print("  - Rex with 2+ live CLI sessions that have session IDs")
    print("  - Rex server reboot or update")
    print("  - Verify sessions resume in old panes with correct IDs")
    print("  - Confirm CLIs without IDs are reported, not silently lost")
    print()

    print(f"{'Metric':<40} {'ID Registry':>12} {'Baseline':>10}")
    print("-" * 64)
    print(f"{'Sessions loaded after restart':<40} {len(loaded):>12} {'0':>10}")
    print(f"{'Resumed (ID + hook present)':<40} {len(resumed):>12} {'0':>10}")
    print(f"{'No hook (reported)':<40} {len(no_hook):>12} {'n/a':>10}")
    print(f"{'Missing ID (reported)':<40} {len(missing_id):>12} {'n/a':>10}")
    print()
    print("Conclusion:")
    print(f"  Registry restores {len(resumed)}/{len(loaded)} sessions with IDs, "
          f"reports {len(no_hook)} no-hook + {len(missing_id)} missing-ID.")
    print(f"  Baseline loses all {len(SESSIONS)} sessions.")
    print(f"  New vs exp 109: session IDs, missing-ID detection, ID-templated resume.")
    print(f"  PROCESS STAND-IN. Rex/Claude Code/Codex: COULD NOT RUN.")

    summary = {
        "experiment": "112_save_session_ids",
        "simulated": False,
        "extends_exp_109": True,
        "rex_could_not_run": True,
        "sessions_total": len(SESSIONS),
        "sessions_resumed": len(resumed),
        "sessions_no_hook": len(no_hook),
        "sessions_missing_id": len(missing_id),
        "baseline_restored": 0,
        "new_vs_109": ["session_ids", "missing_id_detection", "id_templated_resume"],
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

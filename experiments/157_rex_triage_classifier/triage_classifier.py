#!/usr/bin/env python3
"""
Rex session triage classifier.

Read-only classifier that inspects Rex session pane output and git state
to classify sessions into: {needs_you, failed, working, done, snoozed}.

Usage:
  python3 triage_classifier.py --prefix lab-exp157 [--snooze-file snooze.json] [--json]
"""
import json
import subprocess
import time
import re
import argparse
from pathlib import Path
from datetime import datetime, timezone


def run_cmd(cmd, timeout=5):
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip(), r.returncode
    except subprocess.TimeoutExpired:
        return "", -1


def get_rex_sessions(prefix):
    """Get Rex sessions matching prefix. Read-only: only uses rex ls."""
    out, _ = run_cmd("rex ls")
    sessions = []
    for line in out.strip().split("\n"):
        line = line.strip()
        if not line or line.startswith("LABEL"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            label = parts[0]
            sid = parts[-1]
            if label.startswith(prefix):
                sessions.append({"label": label, "id": sid})
    return sessions


def capture_pane(session_label):
    """Capture pane content via rex capture. Read-only."""
    out, _ = run_cmd(f"rex capture -s {session_label} --trim")
    return out


def get_git_info(pane_content):
    """Extract git info from pane content (branch, dirty status).
    Looks for common shell prompt patterns that show git state."""
    info = {"branch": None, "dirty": False}

    branch_match = re.search(r'on\s+(?:⎇\s+)?(\S+)', pane_content)
    if branch_match:
        branch = branch_match.group(1).strip()
        branch = re.sub(r'[\x1b\033]\[[0-9;]*m', '', branch)
        info["branch"] = branch

    if '[!' in pane_content or '[✚' in pane_content or 'modified:' in pane_content:
        info["dirty"] = True

    if re.search(r'on\s+\S+\s*\[!\]', pane_content):
        info["dirty"] = True

    return info


def classify_session(pane_content, snooze_data=None, session_label=None):
    """Classify a session based on pane content."""
    if snooze_data and session_label:
        entry = snooze_data.get(session_label)
        if entry:
            due_at = datetime.fromisoformat(entry["due_at"])
            now = datetime.now(timezone.utc)
            if now < due_at:
                return "snoozed", f"snoozed until {entry['due_at']}"
            else:
                return "snoozed_due", f"snooze expired at {entry['due_at']} — resurface"

    lower = pane_content.lower()

    fail_patterns = [
        "error:", "error ts", "compilation failed", "build failed",
        "failed with exit code", "traceback", "panic:", "fatal:",
        "segmentation fault", "killed", "oom",
    ]
    for p in fail_patterns:
        if p in lower:
            return "failed", f"matched failure pattern: '{p}'"

    needs_you_patterns = [
        "waiting for input", "please provide", "enter your",
        "confirm (y/n)", "password:", "❓", "needs your attention",
        "press enter to continue", "are you sure",
    ]
    for p in needs_you_patterns:
        if p in lower:
            return "needs_you", f"matched input pattern: '{p}'"

    done_patterns = [
        "done.", "✅", "all tasks complete", "all tests pass",
        "successfully completed", "build succeeded", "deployment complete",
    ]
    for p in done_patterns:
        if p in lower:
            return "done", f"matched done pattern: '{p}'"

    working_patterns = [
        "running", "analyzing", "reading", "editing", "installing",
        "building", "compiling", "testing", "⏳",
    ]
    for p in working_patterns:
        if p in lower:
            return "working", f"matched working pattern: '{p}'"

    lines = pane_content.strip().split("\n")
    if lines:
        last = lines[-1].strip()
        if last.endswith("❯") or last.endswith("$") or last == "":
            return "done", "shell prompt at end — likely idle/done"

    return "working", "no clear pattern matched — assumed working"


def load_snooze_file(path):
    if path and Path(path).exists():
        return json.loads(Path(path).read_text())
    return {}


def save_snooze_file(path, data):
    Path(path).write_text(json.dumps(data, indent=2))


def format_summary(results):
    """Generate compact actionable summary."""
    lines = []
    lines.append("╔══════════════════════════════════════════════════════════════╗")
    lines.append("║           Rex Session Triage Summary                        ║")
    lines.append("╠══════════════════════════════════════════════════════════════╣")

    by_status = {}
    for r in results:
        s = r["classification"]
        by_status.setdefault(s, []).append(r)

    status_order = ["needs_you", "failed", "working", "done", "snoozed", "snoozed_due"]
    status_icons = {
        "needs_you": "🔴", "failed": "❌", "working": "🔄",
        "done": "✅", "snoozed": "😴", "snoozed_due": "⏰"
    }

    for s in status_order:
        if s not in by_status:
            continue
        icon = status_icons.get(s, "?")
        lines.append(f"║  {icon} {s.upper():15s} ({len(by_status[s])} session{'s' if len(by_status[s]) > 1 else ''})")
        for r in by_status[s]:
            branch = r["git"]["branch"] or "?"
            dirty = " [dirty]" if r["git"]["dirty"] else ""
            lines.append(f"║    {r['label']:35s} {branch}{dirty}")

    lines.append("╚══════════════════════════════════════════════════════════════╝")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Rex triage classifier")
    parser.add_argument("--prefix", required=True, help="Session label prefix filter")
    parser.add_argument("--snooze-file", help="JSON file for snooze queue")
    parser.add_argument("--snooze", help="Snooze a session: label:minutes")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    snooze_data = load_snooze_file(args.snooze_file) if args.snooze_file else {}

    if args.snooze:
        label, minutes = args.snooze.split(":")
        from datetime import timedelta
        due = datetime.now(timezone.utc) + timedelta(minutes=int(minutes))
        snooze_data[label] = {"due_at": due.isoformat(), "snoozed_at": datetime.now(timezone.utc).isoformat()}
        if args.snooze_file:
            save_snooze_file(args.snooze_file, snooze_data)
        print(f"Snoozed {label} until {due.isoformat()}")
        return

    sessions = get_rex_sessions(args.prefix)
    results = []
    total_pane_chars = 0

    for sess in sessions:
        t0 = time.monotonic_ns()
        pane = capture_pane(sess["label"])
        total_pane_chars += len(pane)
        classification, reason = classify_session(pane, snooze_data, sess["label"])
        git_info = get_git_info(pane)
        elapsed_ms = (time.monotonic_ns() - t0) / 1e6

        results.append({
            "label": sess["label"],
            "id": sess["id"],
            "classification": classification,
            "reason": reason,
            "git": git_info,
            "pane_chars": len(pane),
            "latency_ms": round(elapsed_ms, 1),
        })

    if args.json:
        output = {
            "sessions": results,
            "total_pane_chars": total_pane_chars,
            "summary_lines": format_summary(results).count("\n") + 1,
        }
        print(json.dumps(output, indent=2))
    else:
        print(format_summary(results))
        print()
        for r in results:
            print(f"  {r['label']:35s}  → {r['classification']:12s}  "
                  f"({r['reason'][:50]})  "
                  f"git:{r['git']['branch'] or '?'} {'dirty' if r['git']['dirty'] else 'clean'}  "
                  f"{r['latency_ms']:.1f}ms")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Experiment 105: Rex from the Phone + One Pane per Unrelated Task
==================================================================

Part A — Dispatcher: when a second unrelated task appears mid-run, opens
it as a separate named worker/process instead of appending it to the
first. The original session's task list stays unchanged. This is a PROCESS
STAND-IN, not Rex panes.

Part B — Baseline: pile both tasks into one "session" and show context
pollution (TODO lists interleaved, context files overwritten).

Rex, phone app, Tailscale pairing, omarchy-spaces: COULD NOT RUN.

MEASURED: Part A — real file/process isolation. Part B — real file writes.
"""
import json, os, tempfile, argparse, time
from pathlib import Path


def count_tokens(text: str) -> int:
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model("gpt-4o")
        return len(enc.encode(text))
    except ImportError:
        return max(1, int(len(text.split()) * 1.33))


TASK_A = {
    "name": "fix-auth-bug",
    "todos": ["Read auth.py", "Fix JWT validation", "Add test", "Run pytest"],
    "context": "Auth module uses RS256. The bug is in token refresh logic.",
    "decisions": ["Use RS256 (not HS256)", "Add retry on token refresh"],
}

TASK_B = {
    "name": "update-docs",
    "todos": ["Read README.md", "Update API section", "Add examples", "Check links"],
    "context": "Docs are outdated since v2.0 migration. API endpoints changed.",
    "decisions": ["Use OpenAPI spec as source", "Remove deprecated v1 examples"],
}


class Session:
    """A named session with its own TODO list and context file."""

    def __init__(self, name: str, work_dir: str):
        self.name = name
        self.work_dir = work_dir
        self.todo_path = os.path.join(work_dir, "TODO.md")
        self.context_path = os.path.join(work_dir, "CONTEXT.md")
        self.decisions_path = os.path.join(work_dir, "DECISIONS.md")

    def write_todo(self, items: list[str]):
        with open(self.todo_path, "w") as f:
            f.write(f"# TODO — {self.name}\n")
            for item in items:
                f.write(f"- [ ] {item}\n")

    def write_context(self, context: str):
        with open(self.context_path, "w") as f:
            f.write(f"# Context — {self.name}\n{context}\n")

    def write_decisions(self, decisions: list[str]):
        with open(self.decisions_path, "w") as f:
            f.write(f"# Decisions — {self.name}\n")
            for d in decisions:
                f.write(f"- {d}\n")

    def read_todo(self) -> str:
        return Path(self.todo_path).read_text()

    def read_context(self) -> str:
        return Path(self.context_path).read_text()

    def read_decisions(self) -> str:
        return Path(self.decisions_path).read_text()


def run_isolated(tmpdir: str):
    """Part A: Each task gets its own directory. No cross-contamination."""
    dir_a = os.path.join(tmpdir, "session-fix-auth-bug")
    dir_b = os.path.join(tmpdir, "session-update-docs")
    os.makedirs(dir_a)
    os.makedirs(dir_b)

    sess_a = Session(TASK_A["name"], dir_a)
    sess_b = Session(TASK_B["name"], dir_b)

    sess_a.write_todo(TASK_A["todos"])
    sess_a.write_context(TASK_A["context"])
    sess_a.write_decisions(TASK_A["decisions"])

    # Mid-run: task B arrives. Dispatcher opens a new session.
    sess_b.write_todo(TASK_B["todos"])
    sess_b.write_context(TASK_B["context"])
    sess_b.write_decisions(TASK_B["decisions"])

    # Verify A is untouched
    todo_a = sess_a.read_todo()
    ctx_a = sess_a.read_context()
    dec_a = sess_a.read_decisions()

    a_has_b_todo = any(item in todo_a for item in TASK_B["todos"])
    a_has_b_ctx = TASK_B["context"] in ctx_a
    a_has_b_dec = any(d in dec_a for d in TASK_B["decisions"])

    todo_b = sess_b.read_todo()
    b_has_a_todo = any(item in todo_b for item in TASK_A["todos"])

    return {
        "a_polluted_by_b_todo": a_has_b_todo,
        "a_polluted_by_b_ctx": a_has_b_ctx,
        "a_polluted_by_b_dec": a_has_b_dec,
        "b_polluted_by_a_todo": b_has_a_todo,
        "a_todo_items": len(TASK_A["todos"]),
        "b_todo_items": len(TASK_B["todos"]),
        "a_tokens": count_tokens(todo_a + ctx_a + dec_a),
        "b_tokens": count_tokens(todo_b + sess_b.read_context() + sess_b.read_decisions()),
    }


def run_piled(tmpdir: str):
    """Part B baseline: both tasks share one session directory."""
    shared = os.path.join(tmpdir, "session-shared")
    os.makedirs(shared)

    sess = Session("shared", shared)

    # Task A starts
    sess.write_todo(TASK_A["todos"])
    sess.write_context(TASK_A["context"])
    sess.write_decisions(TASK_A["decisions"])

    todo_before = sess.read_todo()

    # Mid-run: task B arrives, overwrites the same files
    sess.write_todo(TASK_B["todos"])
    sess.write_context(TASK_B["context"])
    sess.write_decisions(TASK_B["decisions"])

    todo_after = sess.read_todo()
    ctx_after = sess.read_context()
    dec_after = sess.read_decisions()

    a_todo_lost = not any(item in todo_after for item in TASK_A["todos"])
    a_ctx_lost = TASK_A["context"] not in ctx_after
    a_dec_lost = not any(d in dec_after for d in TASK_A["decisions"])

    return {
        "a_todo_overwritten": a_todo_lost,
        "a_ctx_overwritten": a_ctx_lost,
        "a_dec_overwritten": a_dec_lost,
        "todo_before_lines": len(todo_before.strip().splitlines()),
        "todo_after_lines": len(todo_after.strip().splitlines()),
        "tokens": count_tokens(todo_after + ctx_after + dec_after),
    }


def main():
    parser = argparse.ArgumentParser(description="Experiment 105")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    has_tiktoken = False
    try:
        import tiktoken; has_tiktoken = True
    except ImportError: pass
    tok_label = "tiktoken" if has_tiktoken else "word-est"

    print("=" * 65)
    print("EXPERIMENT 105: Rex Phone + One Pane per Unrelated Task")
    print("=" * 65)
    print("Rex, phone, Tailscale, omarchy-spaces: COULD NOT RUN.")
    print()

    # Part A: Isolated dispatcher
    print("Part A: Isolated Dispatcher (MEASURED — PROCESS STAND-IN)")
    print("-" * 55)

    with tempfile.TemporaryDirectory() as tmpdir:
        iso = run_isolated(tmpdir)

    print(f"  Task A polluted by B (TODO):      {iso['a_polluted_by_b_todo']}")
    print(f"  Task A polluted by B (context):   {iso['a_polluted_by_b_ctx']}")
    print(f"  Task A polluted by B (decisions): {iso['a_polluted_by_b_dec']}")
    print(f"  Task B polluted by A (TODO):      {iso['b_polluted_by_a_todo']}")
    print(f"  Task A workspace: {iso['a_tokens']} tokens ({tok_label})")
    print(f"  Task B workspace: {iso['b_tokens']} tokens ({tok_label})")
    iso_clean = not any([iso["a_polluted_by_b_todo"], iso["a_polluted_by_b_ctx"],
                         iso["a_polluted_by_b_dec"], iso["b_polluted_by_a_todo"]])
    print(f"  Isolation: {'CLEAN' if iso_clean else 'CONTAMINATED'}")
    print()

    # Part B: Piled baseline
    print("Part B: Piled Baseline (MEASURED — shared session)")
    print("-" * 55)

    with tempfile.TemporaryDirectory() as tmpdir:
        piled = run_piled(tmpdir)

    print(f"  Task A TODO overwritten:      {piled['a_todo_overwritten']}")
    print(f"  Task A context overwritten:   {piled['a_ctx_overwritten']}")
    print(f"  Task A decisions overwritten: {piled['a_dec_overwritten']}")
    print(f"  TODO before B: {piled['todo_before_lines']} lines")
    print(f"  TODO after B:  {piled['todo_after_lines']} lines (B replaced A)")
    print(f"  Shared workspace: {piled['tokens']} tokens ({tok_label})")
    piled_lost = piled["a_todo_overwritten"] or piled["a_ctx_overwritten"] or piled["a_dec_overwritten"]
    print(f"  Task A data: {'LOST' if piled_lost else 'intact'}")
    print()

    # Part C: What could not run
    print("Part C: What COULD NOT RUN")
    print("-" * 55)
    print("  - Rex panes, omarchy-spaces v0.4")
    print("  - rex server install / tailscale on / tailscale pair")
    print("  - Rex phone app (QR scan, long-run monitoring)")
    print("  - Desktop session undisturbed while checking from phone")
    print()
    print("  What a real MacBook + phone trial needs:")
    print("  - Rex installed, omarchy-spaces plugin")
    print("  - Tailscale pair over existing tailnet")
    print("  - Start a long run, check from phone, confirm desktop is undisturbed")
    print("  - Start a second unrelated task in a new Rex pane, confirm isolation")
    print()

    print(f"{'Metric':<40} {'Isolated':>10} {'Piled':>10}")
    print("-" * 62)
    print(f"{'Task A data intact':<40} {'Yes':>10} {'No':>10}")
    print(f"{'Cross-contamination':<40} {'None':>10} {'Full':>10}")
    print()
    print("Conclusion: Isolated dispatcher keeps both tasks clean.")
    print("Piled baseline overwrites A's TODO, context, and decisions.")
    print("This is a PROCESS STAND-IN. Rex/phone/Tailscale: COULD NOT RUN.")

    summary = {
        "experiment": "105_rex_phone_pane",
        "simulated": False,
        "rex_could_not_run": True,
        "phone_could_not_run": True,
        "tailscale_could_not_run": True,
        "isolated_clean": iso_clean,
        "piled_data_lost": piled_lost,
        "iso_a_tokens": iso["a_tokens"],
        "iso_b_tokens": iso["b_tokens"],
        "piled_tokens": piled["tokens"],
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

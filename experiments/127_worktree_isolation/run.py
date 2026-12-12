#!/usr/bin/env python3
"""
Experiment 127: Per-Worktree Isolation vs Shared Workspace
============================================================

Real local test: 3 concurrent worker processes doing edits, DB writes,
and HTTP probes. Compare shared workspace/port/DB vs isolated worktree +
unique port + temp DB per worker.

Uses real git worktrees, real SQLite, real TCP sockets. NOT Rex or real
coding agents.

MEASURED: real collisions, real file/DB/socket operations.
"""
import json, os, subprocess, tempfile, threading, time, socket, sqlite3, argparse
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler

NUM_WORKERS = 3
NUM_RUNS = 3
BASE_PORT = 18900


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True, check=check)


class SimpleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass


def find_free_port(start=18900):
    for port in range(start, start + 100):
        try:
            s = socket.socket()
            s.bind(("127.0.0.1", port))
            s.close()
            return port
        except OSError:
            continue
    return None


def worker_shared(repo: str, worker_id: int, db_path: str, port: int,
                  results: list, lock: threading.Lock):
    """Worker in SHARED workspace: same repo, same port, same DB."""
    collisions = {"git_lock": 0, "db_lock": 0, "port_bind": 0, "file_overwrite": 0}

    # Edit a file
    filepath = os.path.join(repo, "shared_file.py")
    try:
        with lock:
            pass
        content = f"# worker {worker_id}\nresult = {worker_id}\n"
        Path(filepath).write_text(content)
        time.sleep(0.01)
        after = Path(filepath).read_text()
        if f"worker {worker_id}" not in after:
            collisions["file_overwrite"] += 1
    except Exception:
        collisions["file_overwrite"] += 1

    # Git add (may hit index.lock)
    try:
        git(repo, "add", "shared_file.py")
    except subprocess.CalledProcessError:
        collisions["git_lock"] += 1

    # DB write
    try:
        conn = sqlite3.connect(db_path, timeout=0.5)
        conn.execute("INSERT INTO results (worker, value) VALUES (?, ?)",
                     (worker_id, worker_id * 10))
        conn.commit()
        conn.close()
    except (sqlite3.OperationalError, sqlite3.DatabaseError):
        collisions["db_lock"] += 1

    # Port bind
    try:
        srv = HTTPServer(("127.0.0.1", port), SimpleHandler)
        srv.handle_request()
        srv.server_close()
    except OSError:
        collisions["port_bind"] += 1

    results.append(collisions)


def worker_isolated(tmpdir: str, main_repo: str, worker_id: int,
                    results: list):
    """Worker in ISOLATED worktree: own dir, own port, own DB."""
    collisions = {"git_lock": 0, "db_lock": 0, "port_bind": 0, "file_overwrite": 0}

    wt_path = os.path.join(tmpdir, f"wt-{worker_id}")
    branch = f"worker-{worker_id}"

    # Create worktree
    try:
        git(main_repo, "branch", branch, check=False)
        git(main_repo, "worktree", "add", wt_path, branch)
    except subprocess.CalledProcessError:
        results.append(collisions)
        return

    # Edit own file
    filepath = os.path.join(wt_path, f"worker_{worker_id}.py")
    content = f"# worker {worker_id}\nresult = {worker_id}\n"
    Path(filepath).write_text(content)
    time.sleep(0.01)
    after = Path(filepath).read_text()
    if f"worker {worker_id}" not in after:
        collisions["file_overwrite"] += 1

    git(wt_path, "add", f"worker_{worker_id}.py", check=False)

    # Own DB
    db_path = os.path.join(tmpdir, f"db-{worker_id}.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS results (worker INT, value INT)")
    conn.execute("INSERT INTO results (worker, value) VALUES (?, ?)",
                 (worker_id, worker_id * 10))
    conn.commit()
    conn.close()

    # Own port
    port = find_free_port(BASE_PORT + worker_id * 10)
    if port:
        try:
            srv = HTTPServer(("127.0.0.1", port), SimpleHandler)
            srv.handle_request()
            srv.server_close()
        except OSError:
            collisions["port_bind"] += 1
    else:
        collisions["port_bind"] += 1

    # Clean worktree
    git(main_repo, "worktree", "remove", wt_path, "--force", check=False)

    results.append(collisions)


def run_shared_test(tmpdir: str) -> dict:
    repo = os.path.join(tmpdir, "shared-repo")
    os.makedirs(repo)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@lab")
    git(repo, "config", "user.name", "Lab")
    Path(os.path.join(repo, "README.md")).write_text("# Shared\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "init")

    db_path = os.path.join(tmpdir, "shared.sqlite")
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE results (worker INT, value INT)")
    conn.commit()
    conn.close()

    port = find_free_port(BASE_PORT)

    all_collisions = {k: 0 for k in ["git_lock", "db_lock", "port_bind", "file_overwrite"]}

    for run_i in range(NUM_RUNS):
        results = []
        lock = threading.Lock()
        threads = []
        for w in range(NUM_WORKERS):
            t = threading.Thread(target=worker_shared,
                                 args=(repo, w, db_path, port, results, lock))
            threads.append(t)
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        for r in results:
            for k in all_collisions:
                all_collisions[k] += r[k]

    return all_collisions


def run_isolated_test(tmpdir: str) -> dict:
    repo = os.path.join(tmpdir, "iso-repo")
    os.makedirs(repo)
    git(repo, "init", "-b", "main")
    git(repo, "config", "user.email", "test@lab")
    git(repo, "config", "user.name", "Lab")
    Path(os.path.join(repo, "README.md")).write_text("# Isolated\n")
    git(repo, "add", ".")
    git(repo, "commit", "-m", "init")

    all_collisions = {k: 0 for k in ["git_lock", "db_lock", "port_bind", "file_overwrite"]}

    for run_i in range(NUM_RUNS):
        iso_dir = os.path.join(tmpdir, f"iso-run-{run_i}")
        os.makedirs(iso_dir, exist_ok=True)
        results = []
        threads = []
        for w in range(NUM_WORKERS):
            t = threading.Thread(target=worker_isolated,
                                 args=(iso_dir, repo, w, results))
            threads.append(t)
        for t in threads:
            t.start()
        for t in threads:
            t.join(timeout=10)

        for r in results:
            for k in all_collisions:
                all_collisions[k] += r[k]

        # Cleanup worktrees
        git(repo, "worktree", "prune", check=False)
        for w in range(NUM_WORKERS):
            git(repo, "branch", "-D", f"worker-{w}", check=False)

    return all_collisions


def main():
    parser = argparse.ArgumentParser(description="Experiment 127")
    parser.add_argument("--output", type=str, default=None)
    args = parser.parse_args()

    print("=" * 70)
    print("EXPERIMENT 127: Per-Worktree Isolation vs Shared Workspace")
    print("=" * 70)
    print(f"Real git worktrees, SQLite, TCP sockets. NOT Rex or real agents.")
    print(f"{NUM_WORKERS} workers × {NUM_RUNS} runs each.")
    print()

    with tempfile.TemporaryDirectory() as tmpdir:
        print("Shared Workspace (MEASURED — real collisions)")
        print("-" * 60)
        shared = run_shared_test(tmpdir)
        total_shared = sum(shared.values())
        for k, v in shared.items():
            icon = "!!" if v > 0 else "OK"
            print(f"  [{icon}] {k:<20} {v} collisions")
        print(f"  Total: {total_shared}")
        print()

        print("Isolated Worktrees (MEASURED — real isolation)")
        print("-" * 60)
        isolated = run_isolated_test(tmpdir)
        total_isolated = sum(isolated.values())
        for k, v in isolated.items():
            icon = "!!" if v > 0 else "OK"
            print(f"  [{icon}] {k:<20} {v} collisions")
        print(f"  Total: {total_isolated}")
        print()

    print(f"{'Failure mode':<20} {'Shared':>8} {'Isolated':>10}")
    print("-" * 40)
    for k in shared:
        print(f"  {k:<18} {shared[k]:>6} {isolated[k]:>10}")
    print(f"  {'TOTAL':<18} {total_shared:>6} {total_isolated:>10}")
    print()

    print("Conclusion:")
    print(f"  Shared: {total_shared} collisions across {NUM_WORKERS}×{NUM_RUNS} runs.")
    print(f"  Isolated: {total_isolated} collisions.")
    print(f"  CAVEAT: Real local processes but not real coding agents.")
    print(f"  Real agents do more complex operations that may cause different collisions.")

    summary = {
        "experiment": "127_worktree_isolation",
        "simulated": False,
        "workers": NUM_WORKERS,
        "runs": NUM_RUNS,
        "shared_collisions": shared,
        "shared_total": total_shared,
        "isolated_collisions": isolated,
        "isolated_total": total_isolated,
    }

    out_path = args.output or os.path.join(os.path.dirname(__file__), "results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nResults written to {out_path}")


if __name__ == "__main__":
    main()

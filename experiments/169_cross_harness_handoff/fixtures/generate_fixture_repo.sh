#!/usr/bin/env bash
# Generate a throwaway multi-file repo for cross-harness handoff experiment
set -euo pipefail

REPO_DIR="${1:?Usage: generate_fixture_repo.sh <target-dir>}"
mkdir -p "$REPO_DIR"
cd "$REPO_DIR"

git init -q
mkdir -p src/scheduler src/api src/models src/utils src/config tests/scheduler tests/api tests/models

# src/scheduler/queue.ts — has an off-by-one bug
cat > src/scheduler/queue.ts << 'EOF'
export interface Task {
  id: string;
  priority: number;
  payload: unknown;
  retries: number;
}

export class TaskQueue {
  private items: Task[] = [];
  private maxSize: number;

  constructor(maxSize: number = 100) {
    this.maxSize = maxSize;
  }

  enqueue(task: Task): boolean {
    if (this.items.length >= this.maxSize) return false;
    this.items.push(task);
    this.items.sort((a, b) => b.priority - a.priority);
    return true;
  }

  // BUG: off-by-one — should be >= 0, not > 0
  processNext(): Task | null {
    if (this.items.length > 0) {
      const task = this.items.shift()!;
      // Should check index > 0 but checks >= 1 (skips first)
      for (let i = 1; i < this.items.length; i++) {
        if (this.items[i].priority === task.priority) {
          this.items[i].retries++;
        }
      }
      return task;
    }
    return null;
  }

  peek(): Task | null {
    return this.items[0] ?? null;
  }

  size(): number {
    return this.items.length;
  }

  clear(): void {
    this.items = [];
  }
}
EOF

# src/api/client.py — missing retry logic
cat > src/api/client.py << 'EOF'
"""API client for external service calls."""
import time
import json
from typing import Any, Optional
from urllib.request import urlopen, Request
from urllib.error import URLError, HTTPError


class APIClient:
    def __init__(self, base_url: str, timeout: int = 30):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session_token: Optional[str] = None

    def authenticate(self, api_key: str) -> bool:
        """Exchange API key for session token."""
        try:
            resp = self._raw_get(f"/auth?key={api_key}")
            self._session_token = resp.get("token")
            return self._session_token is not None
        except Exception:
            return False

    def fetch_data(self, endpoint: str, params: Optional[dict] = None) -> dict[str, Any]:
        """Fetch data from endpoint. No retry logic — fails on first error."""
        url = f"{self.base_url}{endpoint}"
        if params:
            qs = "&".join(f"{k}={v}" for k, v in params.items())
            url = f"{url}?{qs}"
        req = Request(url, headers=self._headers())
        try:
            with urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode())
        except (URLError, HTTPError) as e:
            raise ConnectionError(f"Failed to fetch {endpoint}: {e}") from e

    def post_data(self, endpoint: str, data: dict) -> dict[str, Any]:
        """Post data to endpoint."""
        url = f"{self.base_url}{endpoint}"
        payload = json.dumps(data).encode()
        req = Request(url, data=payload, headers=self._headers(), method="POST")
        with urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode())

    def _headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json"}
        if self._session_token:
            h["Authorization"] = f"Bearer {self._session_token}"
        return h

    def _raw_get(self, path: str) -> dict:
        url = f"{self.base_url}{path}"
        req = Request(url, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode())
EOF

# More files to reach ~30 files
for mod in user order product inventory; do
  cmod="$(echo "$mod" | awk '{print toupper(substr($0,1,1)) substr($0,2)}')"
  cat > "src/models/${mod}.py" << EOF
"""${cmod} model."""
from dataclasses import dataclass, field
from typing import Optional
from datetime import datetime

@dataclass
class ${cmod}:
    id: str
    name: str
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: Optional[datetime] = None

    def validate(self) -> bool:
        return bool(self.id and self.name)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "created_at": str(self.created_at)}
EOF
done

cat > src/utils/logger.py << 'EOF'
"""Structured logger utility."""
import json, sys, time

class Logger:
    def __init__(self, name: str, level: str = "INFO"):
        self.name = name
        self.level = level

    def info(self, msg: str, **ctx):
        self._emit("INFO", msg, ctx)

    def error(self, msg: str, **ctx):
        self._emit("ERROR", msg, ctx)

    def _emit(self, level: str, msg: str, ctx: dict):
        entry = {"ts": time.time(), "logger": self.name, "level": level, "msg": msg, **ctx}
        print(json.dumps(entry), file=sys.stderr)
EOF

cat > src/utils/retry.py << 'EOF'
"""Retry utilities (placeholder)."""
import time
from typing import Callable, TypeVar
T = TypeVar("T")

def with_retry(fn: Callable[[], T], max_attempts: int = 3, base_delay: float = 1.0) -> T:
    """Execute fn with exponential backoff retry."""
    for attempt in range(max_attempts):
        try:
            return fn()
        except Exception as e:
            if attempt == max_attempts - 1:
                raise
            time.sleep(base_delay * (2 ** attempt))
    raise RuntimeError("unreachable")
EOF

cat > src/config/settings.py << 'EOF'
"""Application settings."""
import os

class Settings:
    API_BASE_URL = os.getenv("API_BASE_URL", "https://api.example.com")
    API_TIMEOUT = int(os.getenv("API_TIMEOUT", "30"))
    MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
    QUEUE_MAX_SIZE = int(os.getenv("QUEUE_MAX_SIZE", "100"))
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
EOF

# Generate test files
cat > tests/scheduler/test_queue.ts << 'EOF'
import { TaskQueue, Task } from "../../src/scheduler/queue";

function test_enqueue_dequeue() {
  const q = new TaskQueue(10);
  q.enqueue({ id: "1", priority: 1, payload: null, retries: 0 });
  q.enqueue({ id: "2", priority: 5, payload: null, retries: 0 });
  const task = q.processNext();
  console.assert(task?.id === "2", "highest priority first");
  console.assert(q.size() === 1, "one remaining");
}

function test_off_by_one() {
  const q = new TaskQueue(10);
  q.enqueue({ id: "a", priority: 3, payload: null, retries: 0 });
  q.enqueue({ id: "b", priority: 3, payload: null, retries: 0 });
  q.enqueue({ id: "c", priority: 3, payload: null, retries: 0 });
  q.processNext();
  // BUG: first remaining item (index 0) skipped in retry increment
}

test_enqueue_dequeue();
test_off_by_one();
console.log("queue tests passed");
EOF

cat > tests/api/test_client.py << 'EOF'
"""Tests for API client."""
from unittest.mock import patch, MagicMock
from src.api.client import APIClient

def test_fetch_data_success():
    client = APIClient("https://api.example.com")
    # Would need mock server for real test
    assert client.base_url == "https://api.example.com"

def test_fetch_data_no_retry():
    """Verify fetch_data fails immediately without retry."""
    client = APIClient("https://nonexistent.example.com", timeout=1)
    try:
        client.fetch_data("/data")
        assert False, "should have raised"
    except ConnectionError:
        pass  # expected — no retry

if __name__ == "__main__":
    test_fetch_data_success()
    test_fetch_data_no_retry()
    print("api client tests passed")
EOF

for mod in user order product inventory; do
  cmod="$(echo "$mod" | awk '{print toupper(substr($0,1,1)) substr($0,2)}')"
  cat > "tests/models/test_${mod}.py" << EOF
"""Tests for ${mod} model."""
from src.models.${mod} import ${cmod}

def test_validate():
    obj = ${cmod}(id="1", name="test")
    assert obj.validate()

def test_to_dict():
    obj = ${cmod}(id="1", name="test")
    d = obj.to_dict()
    assert d["id"] == "1"

if __name__ == "__main__":
    test_validate()
    test_to_dict()
    print("${mod} tests passed")
EOF
done

# Additional padding files to reach ~30
for i in $(seq 1 8); do
  cat > "src/utils/helper_${i}.py" << EOF
"""Helper module ${i}."""
def helper_${i}_fn(x):
    return x * ${i}
EOF
done

cat > README.md << 'EOF'
# Task Queue Service
Multi-module service with scheduler, API client, models, and utilities.
EOF

cat > package.json << 'EOF'
{"name": "task-queue-service", "version": "1.0.0"}
EOF

cat > pyproject.toml << 'EOF'
[project]
name = "task-queue-service"
version = "1.0.0"
EOF

git add -A
git commit -q -m "initial: multi-module fixture repo"

FILE_COUNT=$(find . -name '*.py' -o -name '*.ts' -o -name '*.json' -o -name '*.toml' -o -name '*.md' | grep -v '.git' | wc -l | tr -d ' ')
echo "Generated fixture repo at $REPO_DIR with $FILE_COUNT files"

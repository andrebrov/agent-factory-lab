# .factory-handoff.md — Cross-Harness Repo Memory

## Repo: task-queue-service
## Last harness: claude-code (Sonnet 5.5)
## Handoff time: 2026-12-24T08:30:00Z

### Key Files
- `src/scheduler/queue.ts` — TaskQueue with priority sort + processNext (BUG: off-by-one at L33, loop starts at i=1 instead of i=0)
- `src/api/client.py` — APIClient.fetch_data (no retry logic — fails immediately on first error)
- `src/utils/retry.py` — with_retry() helper exists but is NOT wired into client.py
- `src/config/settings.py` — Settings.MAX_RETRIES=3, Settings.API_TIMEOUT=30

### Module Map
```
src/
  scheduler/queue.ts    — priority queue, enqueue/processNext/peek/size/clear
  api/client.py         — HTTP client, authenticate/fetch_data/post_data
  models/{user,order,product,inventory}.py — dataclass models with validate/to_dict
  utils/logger.py       — structured JSON logger
  utils/retry.py        — with_retry(fn, max_attempts, base_delay) exponential backoff
  config/settings.py    — env-based settings
tests/
  scheduler/test_queue.ts — enqueue/dequeue + off-by-one test (incomplete)
  api/test_client.py      — basic + no-retry verification
  models/test_*.py        — validate + to_dict per model
```

### Invariants
- Queue sorts by descending priority on enqueue
- processNext should update retries for ALL same-priority items (currently skips index 0)
- APIClient has no retry — needs exponential backoff via src/utils/retry.py
- Settings.MAX_RETRIES and Settings.API_TIMEOUT are already configured

### Compact Anchors
```
src/scheduler/queue.ts:33:for (let i = 1; i < this.items.length; i++) {
src/api/client.py:35:def fetch_data(self, endpoint, params=None):
src/utils/retry.py:7:def with_retry(fn, max_attempts=3, base_delay=1.0):
src/config/settings.py:6:MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))
```

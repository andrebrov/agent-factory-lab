# Task Manager Library

Implement a task-management library across the following files:

## Files to create

### `models.py`
- `class Priority(Enum)`: LOW=1, MEDIUM=2, HIGH=3, CRITICAL=4
- `class TaskStatus(Enum)`: TODO, IN_PROGRESS, DONE, BLOCKED
- `@dataclass class Task`:
  - `id: str` (uuid4 hex, auto-generated)
  - `title: str` (non-empty, stripped)
  - `priority: Priority` (default MEDIUM)
  - `status: TaskStatus` (default TODO)
  - `tags: list[str]` (default empty, stored lowercase, deduplicated)
  - `created_at: datetime` (auto UTC now)
  - `due_date: Optional[date]` (default None)
  - Validation: title must be non-empty after stripping. Tags must be unique (case-insensitive).

### `store.py`
- `class TaskStore`:
  - `__init__(self)` — empty in-memory store
  - `add(self, task: Task) -> Task` — adds task, returns it. Raises `ValueError` if duplicate id.
  - `get(self, task_id: str) -> Task` — raises `KeyError` if not found
  - `remove(self, task_id: str) -> Task` — removes and returns. Raises `KeyError` if not found.
  - `list_all(self) -> list[Task]` — returns all tasks sorted by priority (highest first), then created_at (oldest first)
  - `filter_by_status(self, status: TaskStatus) -> list[Task]` — same sort order
  - `filter_by_tag(self, tag: str) -> list[Task]` — case-insensitive match, same sort
  - `search(self, query: str) -> list[Task]` — substring match in title (case-insensitive), same sort
  - `bulk_update_status(self, task_ids: list[str], new_status: TaskStatus) -> int` — updates matching tasks, returns count updated. Skips missing ids silently.
  - `stats(self) -> dict` — returns `{"total": int, "by_status": {status_name: count}, "by_priority": {priority_name: count}, "overdue": int}` where overdue = tasks with due_date < today and status not DONE

### `serializer.py`
- `serialize_task(task: Task) -> dict` — JSON-safe dict (dates as ISO strings, enums as names)
- `deserialize_task(data: dict) -> Task` — reconstruct from dict. Must handle missing optional fields gracefully.
- `serialize_store(store: TaskStore) -> str` — JSON string of all tasks
- `deserialize_store(json_str: str) -> TaskStore` — reconstruct store from JSON string

## Requirements
- Python 3.10+ only, no external dependencies
- All validation in constructors / methods
- Use `uuid.uuid4().hex` for id generation
- Dates use `datetime.date.today()` for overdue checks

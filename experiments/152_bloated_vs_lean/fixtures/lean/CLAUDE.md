# Task Manager

## Commands
- Run tests: `python3 -m pytest test_basic.py -v`
- No external dependencies — stdlib only (Python 3.10+)

## Project files
- `spec.md` — full specification (read it first)
- `models.py` — Priority/TaskStatus enums + Task dataclass
- `store.py` — TaskStore class (in-memory, dict-backed)
- `serializer.py` — JSON round-trip functions

## Key behaviors
- Task.id uses `uuid4().hex`; title is stripped, non-empty
- Tags stored lowercase and deduplicated
- Sorting everywhere: priority DESC, then created_at ASC
- stats()["overdue"] counts only non-DONE tasks past due_date
- Duplicate add → ValueError; missing get/remove → KeyError
- bulk_update_status silently skips missing ids
- serialize dates as ISO strings, enums as `.name`
- deserialize handles missing optional fields (due_date)

## Skill files
- `.skills/tdd_workflow.md` — optional TDD/review checklist (load only if needed)

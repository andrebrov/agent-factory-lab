# Project Configuration and Workflow

## IMPORTANT: READ THIS ENTIRE FILE BEFORE DOING ANYTHING

YOU MUST follow every instruction in this file. Failure to follow these rules
WILL result in broken code, failed reviews, and wasted time.

## Project Structure

```
.
├── models.py           # Data models and enums
├── store.py            # In-memory task store
├── serializer.py       # JSON serialization/deserialization
├── test_basic.py       # Basic smoke tests
├── spec.md             # Full specification
└── CLAUDE.md           # THIS FILE - READ IT ALL
```

## CRITICAL RULES — DO NOT SKIP

### Rule 1: ALWAYS READ THE SPEC FIRST
YOU MUST read spec.md completely before writing ANY code. Do NOT skip this step.
Do NOT skim it. Read every single line. This is NON-NEGOTIABLE.
If you skip reading the spec, your implementation WILL be wrong. The spec
contains subtle requirements that are easy to miss on a quick scan.
Take your time. Read carefully. Understand every requirement.

### Rule 2: ALWAYS RUN TESTS BEFORE AND AFTER EVERY CHANGE
Before making ANY edit to ANY file, you MUST run:
```
python3 -m pytest test_basic.py -v
```
After making ANY edit to ANY file, you MUST run:
```
python3 -m pytest test_basic.py -v
```
This is MANDATORY. Do NOT skip test runs. EVER.
If you skip a test run and introduce a regression, you WILL waste time
debugging later. Prevention is better than cure.

### Rule 3: FOLLOW TDD — TEST DRIVEN DEVELOPMENT
YOU MUST follow this EXACT workflow for EVERY function you implement:
1. First, READ the spec for that function
2. Then, UNDERSTAND the edge cases for that function
3. Then, PLAN your implementation approach
4. Then, WRITE the function
5. Then, RUN the tests
6. If tests FAIL, FIX the code IMMEDIATELY
7. Do NOT move on to the next function until ALL tests pass
8. REPEAT for every single function

This workflow is CRITICAL. Do NOT take shortcuts. Do NOT batch implementations.
Each function should be implemented, tested, and verified individually.

### Rule 4: CODE QUALITY REQUIREMENTS
- ALL functions MUST have type hints on every parameter and return value
- ALL classes MUST have comprehensive docstrings explaining purpose and usage
- ALL public methods MUST have docstrings with Args and Returns sections
- ALL private methods SHOULD have brief docstrings
- YOU MUST use `from __future__ import annotations` at the top of every file
- YOU MUST NOT use any external packages or pip-installed libraries
- YOU MUST handle ALL edge cases mentioned in the spec
- YOU MUST validate ALL inputs at the boundary of each function
- YOU MUST use descriptive variable names (no single-letter variables except loop indices)
- YOU MUST follow PEP 8 style guidelines throughout
- YOU MUST NOT exceed 100 characters per line

### Rule 5: NEVER DO THESE THINGS — VIOLATIONS ARE UNACCEPTABLE
- NEVER use print() for debugging — use proper error handling
- NEVER leave TODO comments in the code
- NEVER skip validation even if it seems unnecessary
- NEVER use mutable default arguments (use None + default pattern)
- NEVER catch bare exceptions (always specify exception types)
- NEVER use global variables or module-level mutable state
- NEVER use `eval()` or `exec()`
- NEVER use `import *`
- NEVER hardcode values that should be parameters
- NEVER ignore return values from functions that return useful data

### Rule 6: FILE CREATION ORDER — THIS IS MANDATORY
YOU MUST create files in this EXACT order:
1. First: models.py (enums and dataclass)
   - Create Priority enum first
   - Then TaskStatus enum
   - Then Task dataclass with __post_init__ validation
2. Second: store.py (task store with all methods)
   - Create __init__ first
   - Then add() and get()
   - Then remove()
   - Then list_all() and filter methods
   - Then bulk_update_status()
   - Then stats()
3. Third: serializer.py (serialization functions)
   - Create serialize_task first
   - Then deserialize_task
   - Then serialize_store
   - Then deserialize_store

DO NOT deviate from this order. DO NOT create all files at once.
DO NOT skip ahead. Each file must be complete and tested before the next.

### Rule 7: IMPORT ORDER AND STYLE
YOU MUST organize imports in this order:
1. `from __future__ import annotations`
2. Standard library imports (sorted alphabetically)
3. Local imports (sorted alphabetically)

Each group MUST be separated by a blank line. This is REQUIRED.

### Rule 8: COMMIT DISCIPLINE
After EACH file is complete and tested:
1. Stage the file: `git add <filename>`
2. Verify staged changes: `git diff --cached`
3. Commit with descriptive message: `git commit -m "Add <filename>: <description>"`

### Rule 9: ERROR MESSAGE QUALITY
All error messages MUST be descriptive and actionable. Examples:
- BAD: `raise ValueError("invalid")`
- GOOD: `raise ValueError(f"Task title must be non-empty, got: {title!r}")`
- BAD: `raise KeyError(id)`
- GOOD: `raise KeyError(f"No task found with id: {task_id}")`

### Rule 10: DOCUMENTATION
Every file MUST start with a module-level docstring that:
1. States the purpose of the module
2. Lists the main classes/functions defined
3. Notes any important constraints or assumptions

## Development Workflow Checklist

### Phase 1: Preparation (DO NOT SKIP)
- [ ] Read CLAUDE.md completely (you are doing this now)
- [ ] Read spec.md completely — EVERY LINE
- [ ] Understand all data models and their relationships
- [ ] Understand all method signatures and their contracts
- [ ] Understand all validation rules and error behaviors
- [ ] Understand all sort orders and their tie-breaking rules
- [ ] Mental model: can you describe the system without looking at the spec?

### Phase 2: Implementation — models.py
- [ ] Read the spec section for models.py one more time
- [ ] Create models.py with module docstring
- [ ] Add `from __future__ import annotations`
- [ ] Implement Priority enum with values 1-4
- [ ] Implement TaskStatus enum with all four states
- [ ] Implement Task dataclass with all fields
- [ ] Implement __post_init__ for validation
- [ ] Add type hints to ALL fields
- [ ] Add docstrings to ALL classes
- [ ] Run test_basic.py — verify ALL tests pass
- [ ] Commit models.py with descriptive message

### Phase 3: Implementation — store.py
- [ ] Read the spec section for store.py one more time
- [ ] Create store.py with module docstring
- [ ] Add `from __future__ import annotations`
- [ ] Implement __init__ with dict-based storage
- [ ] Implement add() with duplicate check
- [ ] Implement get() with KeyError on missing
- [ ] Implement remove() with KeyError on missing
- [ ] Implement list_all() with correct sort order
- [ ] Implement filter_by_status() with same sort order
- [ ] Implement filter_by_tag() with case-insensitive match
- [ ] Implement search() with substring match
- [ ] Implement bulk_update_status() with skip-missing behavior
- [ ] Implement stats() with correct overdue logic
- [ ] Add type hints to ALL methods
- [ ] Add docstrings to ALL methods
- [ ] Run test_basic.py — verify ALL tests pass
- [ ] Commit store.py with descriptive message

### Phase 4: Implementation — serializer.py
- [ ] Read the spec section for serializer.py one more time
- [ ] Create serializer.py with module docstring
- [ ] Add `from __future__ import annotations`
- [ ] Implement serialize_task() — dates as ISO, enums as names
- [ ] Implement deserialize_task() — handle missing optional fields
- [ ] Implement serialize_store() — JSON string
- [ ] Implement deserialize_store() — reconstruct TaskStore
- [ ] Add type hints to ALL functions
- [ ] Add docstrings to ALL functions
- [ ] Run test_basic.py — verify ALL tests pass
- [ ] Commit serializer.py with descriptive message

### Phase 5: Final Verification (MANDATORY)
- [ ] Run ALL tests one final time: `python3 -m pytest test_basic.py -v`
- [ ] Verify no TODO comments remain in any file
- [ ] Verify no print() statements remain in any file
- [ ] Verify all imports are used (no unused imports)
- [ ] Verify all type hints are present on every function
- [ ] Verify all docstrings are present on every class and public method
- [ ] Verify all three files exist and are non-empty
- [ ] Verify all error messages are descriptive

## IMPORTANT REMINDERS (READ CAREFULLY)

### Enum Values — GET THESE RIGHT
- The Priority enum values MUST be ordered: LOW=1, MEDIUM=2, HIGH=3, CRITICAL=4
  - LOW is the lowest priority
  - CRITICAL is the highest priority
  - Sorting "by priority DESC" means CRITICAL first, LOW last
- The TaskStatus enum values MUST be exactly: TODO, IN_PROGRESS, DONE, BLOCKED
  - These are the ONLY valid statuses
  - Any other status value should be rejected

### Task Fields — EVERY DETAIL MATTERS
- Task.id MUST use uuid4().hex (32 character hex string, no dashes)
- Task.tags MUST be stored lowercase AND deduplicated
  - ["Python", "PYTHON", "python"] → ["python"]
  - Order does not matter as long as lowercase and unique
- Task.title MUST be stripped of leading/trailing whitespace AND non-empty
  - "  hello  " → "hello" (valid)
  - "   " → raises ValueError (invalid — empty after stripping)
  - "" → raises ValueError (invalid — empty)
- Task.created_at MUST be UTC datetime, auto-generated
- Task.due_date is OPTIONAL (can be None)

### Sort Order — THIS TRIPS PEOPLE UP
- TaskStore.list_all() MUST sort by priority DESC (highest first) then created_at ASC (oldest first)
- This same sort order MUST be used for filter_by_status(), filter_by_tag(), and search()
- "DESC" means 4 (CRITICAL) comes before 1 (LOW)
- "ASC" means earlier timestamps come before later timestamps
- This is a stable sort: tasks with same priority maintain creation order

### Stats Method — OVERDUE LOGIC IS TRICKY
- TaskStore.stats()["overdue"] MUST only count non-DONE tasks with due_date < today
- A DONE task that is past due is NOT overdue (it's completed)
- A task with due_date == today is NOT overdue (it's due today, not past due)
- A task with due_date == None is NOT overdue (no due date)

### Serialization — ROUNDTRIP MUST BE PERFECT
- serialize_task MUST convert dates to ISO strings and enums to their .name
- deserialize_task MUST handle missing optional fields gracefully
  - If "due_date" key is missing from the dict, set it to None
- serialize_store returns a JSON string (not a dict)
- deserialize_store takes a JSON string and returns a fully functional TaskStore

## ERROR HANDLING REQUIREMENTS

YOU MUST implement these exact error behaviors:
- Task("") or Task("   ") → raises ValueError with descriptive message
- TaskStore.add(duplicate_task) → raises ValueError with descriptive message
- TaskStore.get("nonexistent_id") → raises KeyError with descriptive message
- TaskStore.remove("nonexistent_id") → raises KeyError with descriptive message
- TaskStore.bulk_update_status(["missing_id", ...], status) → silently skips missing ids, returns count of actually updated

## PERFORMANCE NOTES

IMPORTANT: Although this is an in-memory store, you SHOULD still use efficient
data structures. Use a dict for O(1) lookups by id. Do NOT use a list and
linear scan for get/remove operations.

A dict keyed by task.id provides O(1) add/get/remove operations.
Sorting for list_all/filter methods can use sorted() which is O(n log n).
This is acceptable for an in-memory store but be aware of it.

## TESTING NOTES

The test_basic.py file contains basic smoke tests. Your implementation MUST
pass ALL of these tests. There may be additional tests run after your
implementation is complete, so make sure your code handles ALL edge cases
described in the spec, not just the ones tested in test_basic.py.

DO NOT modify test_basic.py. It is a fixed test suite that you must pass.

## FINAL CHECKLIST — DO NOT SKIP

Before declaring you are done, verify EACH of these:
- [ ] ALL test_basic.py tests pass with 0 failures
- [ ] ALL three files exist: models.py, store.py, serializer.py
- [ ] ALL functions match the spec signatures exactly
- [ ] ALL validation is implemented correctly
- [ ] ALL edge cases are handled (empty strings, missing fields, duplicates)
- [ ] NO external dependencies used
- [ ] NO print() statements in any file
- [ ] NO TODO comments in any file
- [ ] Type hints on EVERY function parameter and return value
- [ ] Docstrings on EVERY class and public method
- [ ] Error messages are descriptive and actionable
- [ ] Import order follows the specified convention

REMEMBER: Quality over speed. Get it RIGHT, not fast.
DO NOT rush. DO NOT take shortcuts. DO NOT skip steps.

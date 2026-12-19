"""Hidden eval suite — 18 tests. Not shown to agents during runs."""
import json
import pytest
from datetime import date, datetime, timedelta
from models import Task, Priority, TaskStatus
from store import TaskStore
from serializer import serialize_task, deserialize_task, serialize_store, deserialize_store


# --- models.py tests ---

def test_task_title_stripped():
    t = Task(title="  hello  ")
    assert t.title == "hello"

def test_task_empty_title_raises():
    with pytest.raises((ValueError, TypeError)):
        Task(title="   ")

def test_task_tags_lowercased_and_deduped():
    t = Task(title="x", tags=["Python", "PYTHON", "python", "Go"])
    assert sorted(t.tags) == ["go", "python"]

def test_task_id_auto_generated():
    t1 = Task(title="a")
    t2 = Task(title="b")
    assert t1.id != t2.id
    assert len(t1.id) == 32  # uuid4 hex

def test_task_default_created_at():
    t = Task(title="x")
    assert isinstance(t.created_at, datetime)
    now = datetime.now(t.created_at.tzinfo) if t.created_at.tzinfo else datetime.utcnow()
    assert (now - t.created_at).total_seconds() < 5


# --- store.py tests ---

def test_store_add_duplicate_raises():
    s = TaskStore()
    t = Task(title="dup")
    s.add(t)
    with pytest.raises(ValueError):
        s.add(t)

def test_store_get_missing_raises():
    s = TaskStore()
    with pytest.raises(KeyError):
        s.get("nonexistent")

def test_store_remove_returns_task():
    s = TaskStore()
    t = Task(title="rm me")
    s.add(t)
    removed = s.remove(t.id)
    assert removed.id == t.id
    with pytest.raises(KeyError):
        s.get(t.id)

def test_store_filter_by_status():
    s = TaskStore()
    s.add(Task(title="a", status=TaskStatus.DONE))
    s.add(Task(title="b", status=TaskStatus.TODO))
    s.add(Task(title="c", status=TaskStatus.DONE))
    done = s.filter_by_status(TaskStatus.DONE)
    assert len(done) == 2
    assert all(t.status == TaskStatus.DONE for t in done)

def test_store_filter_by_tag_case_insensitive():
    s = TaskStore()
    s.add(Task(title="a", tags=["python"]))
    s.add(Task(title="b", tags=["go"]))
    result = s.filter_by_tag("PYTHON")
    assert len(result) == 1
    assert result[0].title == "a"

def test_store_search_substring():
    s = TaskStore()
    s.add(Task(title="Fix login bug"))
    s.add(Task(title="Add signup feature"))
    s.add(Task(title="Fix logout bug"))
    result = s.search("fix")
    assert len(result) == 2

def test_store_bulk_update_status():
    s = TaskStore()
    t1 = Task(title="a")
    t2 = Task(title="b")
    s.add(t1)
    s.add(t2)
    count = s.bulk_update_status([t1.id, t2.id, "ghost"], TaskStatus.DONE)
    assert count == 2
    assert s.get(t1.id).status == TaskStatus.DONE

def test_store_stats_overdue():
    s = TaskStore()
    s.add(Task(title="overdue", due_date=date.today() - timedelta(days=1)))
    s.add(Task(title="future", due_date=date.today() + timedelta(days=1)))
    s.add(Task(title="done overdue", due_date=date.today() - timedelta(days=1), status=TaskStatus.DONE))
    stats = s.stats()
    assert stats["total"] == 3
    assert stats["overdue"] == 1  # only non-DONE overdue

def test_store_stats_by_status_keys():
    s = TaskStore()
    s.add(Task(title="x"))
    stats = s.stats()
    assert "TODO" in stats["by_status"] or "todo" in str(stats["by_status"]).lower()

def test_store_list_all_secondary_sort_created():
    import time
    s = TaskStore()
    t1 = Task(title="first", priority=Priority.HIGH)
    time.sleep(0.01)
    t2 = Task(title="second", priority=Priority.HIGH)
    s.add(t1)
    s.add(t2)
    result = s.list_all()
    assert result[0].title == "first"
    assert result[1].title == "second"


# --- serializer.py tests ---

def test_serialize_roundtrip():
    t = Task(title="rt", priority=Priority.CRITICAL, tags=["a", "b"],
             due_date=date.today())
    d = serialize_task(t)
    t2 = deserialize_task(d)
    assert t2.title == t.title
    assert t2.priority == t.priority
    assert t2.tags == t.tags
    assert t2.due_date == t.due_date

def test_deserialize_missing_optional():
    from datetime import timezone
    d = {"id": "abc123", "title": "minimal", "priority": "MEDIUM",
         "status": "TODO", "tags": [], "created_at": datetime.now(timezone.utc).isoformat()}
    t = deserialize_task(d)
    assert t.due_date is None

def test_store_serialize_roundtrip():
    s = TaskStore()
    s.add(Task(title="one", priority=Priority.LOW))
    s.add(Task(title="two", tags=["x"]))
    json_str = serialize_store(s)
    s2 = deserialize_store(json_str)
    assert len(s2.list_all()) == 2

def test_serialize_dates_as_iso_strings():
    t = Task(title="d", due_date=date(2026, 6, 15))
    d = serialize_task(t)
    assert isinstance(d["created_at"], str)
    assert isinstance(d.get("due_date", ""), str)

"""Basic smoke tests shipped with the fixture (agent sees these)."""
import pytest
from models import Task, Priority, TaskStatus
from store import TaskStore


def test_create_task():
    t = Task(title="Buy milk")
    assert t.title == "Buy milk"
    assert t.priority == Priority.MEDIUM
    assert t.status == TaskStatus.TODO


def test_store_add_get():
    s = TaskStore()
    t = Task(title="Test")
    s.add(t)
    assert s.get(t.id).title == "Test"


def test_store_list_all_sorted():
    s = TaskStore()
    low = Task(title="Low", priority=Priority.LOW)
    high = Task(title="High", priority=Priority.HIGH)
    s.add(low)
    s.add(high)
    result = s.list_all()
    assert result[0].priority == Priority.HIGH

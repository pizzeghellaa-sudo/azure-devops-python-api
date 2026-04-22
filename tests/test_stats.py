import pytest
from datetime import datetime
from azure_sprint_stats.models import WorkItem
from azure_sprint_stats.stats import (
    count_by_type,
    count_by_state,
    cycle_time_days,
    compute_developer_stats,
)


def make_item(**overrides):
    defaults = dict(
        id=1, title="T", type="User Story", state="Active",
        assigned_to="Alice", story_points=3.0,
        created_date=datetime(2024, 1, 1),
        activated_date=datetime(2024, 1, 3),
        closed_date=None,
        sprint_name="Sprint 1", project="P",
    )
    defaults.update(overrides)
    return WorkItem(**defaults)


# --- count_by_type ---

def test_count_by_type_groups_correctly():
    items = [
        make_item(id=1, type="User Story"),
        make_item(id=2, type="Bug"),
        make_item(id=3, type="User Story"),
        make_item(id=4, type="Task"),
    ]
    result = count_by_type(items)
    assert result == {"User Story": 2, "Bug": 1, "Task": 1}


def test_count_by_type_empty_list():
    assert count_by_type([]) == {}


# --- count_by_state ---

def test_count_by_state_groups_correctly():
    items = [
        make_item(id=1, state="To Do"),
        make_item(id=2, state="Active"),
        make_item(id=3, state="Active"),
        make_item(id=4, state="Closed"),
    ]
    result = count_by_state(items)
    assert result == {"To Do": 1, "Active": 2, "Closed": 1}


# --- cycle_time_days ---

def test_cycle_time_returns_correct_days():
    item = make_item(
        activated_date=datetime(2024, 1, 3),
        closed_date=datetime(2024, 1, 8),
    )
    assert cycle_time_days(item) == pytest.approx(5.0)


def test_cycle_time_returns_none_when_activated_missing():
    item = make_item(activated_date=None, closed_date=datetime(2024, 1, 8))
    assert cycle_time_days(item) is None


def test_cycle_time_returns_none_when_closed_missing():
    item = make_item(activated_date=datetime(2024, 1, 3), closed_date=None)
    assert cycle_time_days(item) is None


# --- compute_developer_stats ---

def test_developer_stats_counts_assigned_and_completed():
    items = [
        make_item(id=1, assigned_to="Alice", state="Closed", story_points=3.0,
                  activated_date=datetime(2024, 1, 1), closed_date=datetime(2024, 1, 4)),
        make_item(id=2, assigned_to="Alice", state="Active", story_points=5.0),
        make_item(id=3, assigned_to="Bob", state="Resolved", story_points=2.0,
                  activated_date=datetime(2024, 1, 2), closed_date=datetime(2024, 1, 6)),
    ]
    stats = compute_developer_stats(items, "P", "Sprint 1")
    alice = next(s for s in stats if s.name == "Alice")
    bob = next(s for s in stats if s.name == "Bob")

    assert alice.assigned_count == 2
    assert alice.completed_count == 1
    assert alice.total_points == 8.0
    assert alice.completed_points == 3.0
    assert alice.avg_cycle_time_days == pytest.approx(3.0)

    assert bob.assigned_count == 1
    assert bob.completed_count == 1
    assert bob.avg_cycle_time_days == pytest.approx(4.0)


def test_developer_stats_avg_cycle_time_none_when_no_dates():
    items = [
        make_item(id=1, assigned_to="Alice", state="Closed",
                  activated_date=None, closed_date=None, story_points=3.0),
    ]
    stats = compute_developer_stats(items, "P", "Sprint 1")
    alice = next(s for s in stats if s.name == "Alice")
    assert alice.avg_cycle_time_days is None


def test_developer_stats_unassigned_grouped():
    items = [
        make_item(id=1, assigned_to="Unassigned", state="To Do", story_points=1.0),
    ]
    stats = compute_developer_stats(items, "P", "Sprint 1")
    assert any(s.name == "Unassigned" for s in stats)

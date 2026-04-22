from datetime import datetime
from azure_sprint_stats.models import WorkItem, DeveloperStats, SprintSummary


def make_work_item(**overrides):
    defaults = dict(
        id=1,
        title="Story A",
        type="User Story",
        state="Active",
        assigned_to="Alice",
        story_points=3.0,
        created_date=datetime(2024, 1, 1),
        activated_date=datetime(2024, 1, 2),
        closed_date=None,
        sprint_name="Sprint 1",
        project="ProjectA",
    )
    defaults.update(overrides)
    return WorkItem(**defaults)


def test_work_item_created_with_all_fields():
    item = make_work_item()
    assert item.id == 1
    assert item.title == "Story A"
    assert item.type == "User Story"
    assert item.state == "Active"
    assert item.assigned_to == "Alice"
    assert item.story_points == 3.0
    assert item.created_date == datetime(2024, 1, 1)
    assert item.activated_date == datetime(2024, 1, 2)
    assert item.closed_date is None
    assert item.sprint_name == "Sprint 1"
    assert item.project == "ProjectA"


def test_work_item_optional_dates_can_be_none():
    item = make_work_item(activated_date=None, closed_date=None)
    assert item.activated_date is None
    assert item.closed_date is None


def test_developer_stats_fields():
    stats = DeveloperStats(
        name="Alice",
        project="ProjectA",
        sprint_name="Sprint 1",
        assigned_count=5,
        completed_count=3,
        total_points=13.0,
        completed_points=8.0,
        avg_cycle_time_days=2.5,
    )
    assert stats.name == "Alice"
    assert stats.avg_cycle_time_days == 2.5


def test_developer_stats_avg_cycle_time_can_be_none():
    stats = DeveloperStats(
        name="Bob",
        project="ProjectA",
        sprint_name="Sprint 1",
        assigned_count=2,
        completed_count=0,
        total_points=5.0,
        completed_points=0.0,
        avg_cycle_time_days=None,
    )
    assert stats.avg_cycle_time_days is None


def test_sprint_summary_holds_items_and_dev_stats():
    item = make_work_item()
    summary = SprintSummary(
        project="ProjectA",
        sprint_name="Sprint 1",
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 14),
        items=[item],
        developer_stats=[],
    )
    assert summary.project == "ProjectA"
    assert len(summary.items) == 1
    assert summary.developer_stats == []

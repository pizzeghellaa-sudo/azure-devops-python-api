import logging
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from azure_sprint_stats.config import Config
from azure_sprint_stats.fetcher import (
    _parse_date,
    _team_name,
    _work_item_from_api,
    fetch_sprint_summaries,
)


# --- Helpers ---

def make_config(**overrides):
    defaults = dict(
        pat="test-pat",
        org_url="https://dev.azure.com/org",
        projects=["ProjectA"],
        past_sprints=0,
        output_dir="./output",
        formats=["csv"],
        team_overrides={},
    )
    defaults.update(overrides)
    return Config(**defaults)


def make_raw_item(id=1, title="Story", item_type="User Story", state="Active",
                   assigned_to="Alice", story_points=3.0,
                   activated=datetime(2024, 1, 3), closed=datetime(2024, 1, 8)):
    raw = MagicMock()
    raw.id = id
    identity = MagicMock()
    identity.display_name = assigned_to
    raw.fields = {
        "System.Title": title,
        "System.WorkItemType": item_type,
        "System.State": state,
        "System.AssignedTo": identity,
        "Microsoft.VSTS.Scheduling.StoryPoints": story_points,
        "System.CreatedDate": datetime(2024, 1, 1),
        "System.ActivatedDate": activated,
        "Microsoft.VSTS.Common.ClosedDate": closed,
        "System.IterationPath": "ProjectA\\Sprint 1",
    }
    return raw


def make_iteration(name="Sprint 1", timeframe="current", id="iter-1",
                    start=datetime(2024, 1, 1), finish=datetime(2024, 1, 14)):
    iteration = MagicMock()
    iteration.id = id
    iteration.name = name
    iteration.attributes.time_frame = timeframe
    iteration.attributes.start_date = start
    iteration.attributes.finish_date = finish
    return iteration


def make_work_item_relation(item_id):
    rel = MagicMock()
    rel.target.id = item_id
    return rel


# --- _parse_date ---

def test_parse_date_returns_datetime_unchanged():
    dt = datetime(2024, 1, 5)
    assert _parse_date(dt) == dt


def test_parse_date_returns_none_for_none():
    assert _parse_date(None) is None


def test_parse_date_parses_iso_string():
    result = _parse_date("2024-01-05T10:00:00Z")
    assert result is not None
    assert result.year == 2024


# --- _team_name ---

def test_team_name_default():
    config = make_config()
    assert _team_name("ProjectA", config) == "ProjectA Team"


def test_team_name_override():
    config = make_config(team_overrides={"ProjectA": "Custom Team"})
    assert _team_name("ProjectA", config) == "Custom Team"


# --- _work_item_from_api ---

def test_work_item_from_api_maps_fields():
    raw = make_raw_item()
    item = _work_item_from_api(raw, "Sprint 1", "ProjectA")
    assert item.id == 1
    assert item.title == "Story"
    assert item.assigned_to == "Alice"
    assert item.story_points == 3.0
    assert item.activated_date == datetime(2024, 1, 3)
    assert item.closed_date == datetime(2024, 1, 8)


def test_work_item_from_api_unassigned_when_none():
    raw = make_raw_item()
    raw.fields["System.AssignedTo"] = None
    item = _work_item_from_api(raw, "Sprint 1", "ProjectA")
    assert item.assigned_to == "Unassigned"


def test_work_item_from_api_story_points_defaults_to_zero():
    raw = make_raw_item()
    raw.fields["Microsoft.VSTS.Scheduling.StoryPoints"] = None
    item = _work_item_from_api(raw, "Sprint 1", "ProjectA")
    assert item.story_points == 0.0


# --- fetch_sprint_summaries ---

def test_fetch_sprint_summaries_returns_summaries():
    config = make_config()
    iteration = make_iteration()
    relation = make_work_item_relation(1)
    raw_item = make_raw_item()

    mock_work_client = MagicMock()
    mock_work_client.get_team_iterations.return_value = [iteration]
    mock_iteration_items = MagicMock()
    mock_iteration_items.work_item_relations = [relation]
    mock_work_client.get_iteration_work_items.return_value = mock_iteration_items

    mock_wit_client = MagicMock()
    mock_wit_client.get_work_items.return_value = [raw_item]

    mock_connection = MagicMock()
    mock_connection.clients.get_work_client.return_value = mock_work_client
    mock_connection.clients.get_work_item_tracking_client.return_value = mock_wit_client

    with patch("azure_sprint_stats.fetcher.Connection", return_value=mock_connection):
        summaries = fetch_sprint_summaries(config)

    assert len(summaries) == 1
    assert summaries[0].project == "ProjectA"
    assert summaries[0].sprint_name == "Sprint 1"
    assert len(summaries[0].items) == 1


def test_fetch_sprint_summaries_skips_project_with_no_active_sprint(caplog):
    config = make_config()

    mock_work_client = MagicMock()
    mock_work_client.get_team_iterations.return_value = []

    mock_connection = MagicMock()
    mock_connection.clients.get_work_client.return_value = mock_work_client
    mock_connection.clients.get_work_item_tracking_client.return_value = MagicMock()

    with patch("azure_sprint_stats.fetcher.Connection", return_value=mock_connection):
        with caplog.at_level(logging.WARNING):
            summaries = fetch_sprint_summaries(config)

    assert summaries == []
    assert "No active sprint" in caplog.text


def test_fetch_sprint_summaries_paginates_over_200_items():
    config = make_config()
    iteration = make_iteration()

    # 250 work item relations
    relations = [make_work_item_relation(i) for i in range(1, 251)]
    raw_items_page1 = [make_raw_item(id=i) for i in range(1, 201)]
    raw_items_page2 = [make_raw_item(id=i) for i in range(201, 251)]

    mock_work_client = MagicMock()
    mock_work_client.get_team_iterations.return_value = [iteration]
    mock_iteration_items = MagicMock()
    mock_iteration_items.work_item_relations = relations
    mock_work_client.get_iteration_work_items.return_value = mock_iteration_items

    mock_wit_client = MagicMock()
    mock_wit_client.get_work_items.side_effect = [raw_items_page1, raw_items_page2]

    mock_connection = MagicMock()
    mock_connection.clients.get_work_client.return_value = mock_work_client
    mock_connection.clients.get_work_item_tracking_client.return_value = mock_wit_client

    with patch("azure_sprint_stats.fetcher.Connection", return_value=mock_connection):
        summaries = fetch_sprint_summaries(config)

    assert mock_wit_client.get_work_items.call_count == 2
    assert len(summaries[0].items) == 250

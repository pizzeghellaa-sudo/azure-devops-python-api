import csv
import json
import os
from datetime import datetime

import openpyxl
import pytest

from azure_sprint_stats.models import SprintSummary, WorkItem
from azure_sprint_stats.exporters import export_csv, export_json, export_excel


def make_item(id, state="Closed", assigned_to="Alice", story_points=3.0):
    return WorkItem(
        id=id, title=f"Item {id}", type="User Story", state=state,
        assigned_to=assigned_to, story_points=story_points,
        created_date=datetime(2024, 1, 1),
        activated_date=datetime(2024, 1, 3),
        closed_date=datetime(2024, 1, 8) if state == "Closed" else None,
        sprint_name="Sprint 1", project="ProjectA",
    )


def make_summary():
    return SprintSummary(
        project="ProjectA",
        sprint_name="Sprint 1",
        start_date=datetime(2024, 1, 1),
        end_date=datetime(2024, 1, 14),
        items=[make_item(1), make_item(2, state="Active")],
    )


def test_export_csv_creates_expected_files(tmp_path):
    summaries = [make_summary()]
    export_csv(summaries, str(tmp_path))

    files = os.listdir(tmp_path)
    assert any("items" in f for f in files)
    assert any("developers" in f for f in files)
    assert any("cycle_time" in f for f in files)


def test_export_csv_items_file_has_correct_columns(tmp_path):
    summaries = [make_summary()]
    export_csv(summaries, str(tmp_path))

    items_file = next(f for f in os.listdir(tmp_path) if "items" in f)
    with open(tmp_path / items_file) as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 2
    assert "project" in rows[0]
    assert "type" in rows[0]
    assert "assigned_to" in rows[0]
    assert "story_points" in rows[0]


def test_export_csv_cycle_time_only_includes_closed_items(tmp_path):
    summaries = [make_summary()]
    export_csv(summaries, str(tmp_path))

    ct_file = next(f for f in os.listdir(tmp_path) if "cycle_time" in f)
    with open(tmp_path / ct_file) as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 1
    assert rows[0]["cycle_time_days"] == "5.0"


def test_export_json_creates_report_file(tmp_path):
    summaries = [make_summary()]
    export_json(summaries, str(tmp_path), "2024-01-14")

    report_file = tmp_path / "report_2024-01-14.json"
    assert report_file.exists()

    data = json.loads(report_file.read_text())
    assert "items" in data
    assert "developers" in data
    assert "cycle_time" in data
    assert len(data["items"]) == 2


def test_export_excel_creates_workbook_with_three_sheets(tmp_path):
    summaries = [make_summary()]
    export_excel(summaries, str(tmp_path), "2024-01-14")

    report_file = tmp_path / "report_2024-01-14.xlsx"
    assert report_file.exists()

    wb = openpyxl.load_workbook(report_file)
    assert "Items" in wb.sheetnames
    assert "Developers" in wb.sheetnames
    assert "Cycle Time" in wb.sheetnames


def test_export_excel_items_sheet_has_header_and_data(tmp_path):
    summaries = [make_summary()]
    export_excel(summaries, str(tmp_path), "2024-01-14")

    wb = openpyxl.load_workbook(tmp_path / "report_2024-01-14.xlsx")
    ws = wb["Items"]
    rows = list(ws.iter_rows(values_only=True))

    assert rows[0][0] == "project"
    assert len(rows) == 3  # header + 2 items


def test_export_creates_output_dir_if_missing(tmp_path):
    new_dir = str(tmp_path / "new" / "nested")
    export_json([make_summary()], new_dir, "2024-01-14")
    assert os.path.isdir(new_dir)

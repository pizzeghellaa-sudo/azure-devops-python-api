import csv
import json
import os
from typing import List

import openpyxl

from .models import SprintSummary, WorkItem
from .stats import compute_developer_stats, cycle_time_days


def _ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def _items_row(item: WorkItem) -> dict:
    return {
        "project": item.project,
        "sprint": item.sprint_name,
        "id": item.id,
        "title": item.title,
        "type": item.type,
        "state": item.state,
        "assigned_to": item.assigned_to,
        "story_points": item.story_points,
    }


def _dev_row(d) -> dict:
    return {
        "project": d.project,
        "sprint": d.sprint_name,
        "developer": d.name,
        "assigned_count": d.assigned_count,
        "completed_count": d.completed_count,
        "total_points": d.total_points,
        "completed_points": d.completed_points,
        "avg_cycle_time_days": d.avg_cycle_time_days,
    }


def _cycle_time_row(item: WorkItem) -> dict:
    return {
        "project": item.project,
        "sprint": item.sprint_name,
        "id": item.id,
        "title": item.title,
        "assigned_to": item.assigned_to,
        "activated_date": item.activated_date.isoformat() if item.activated_date else None,
        "closed_date": item.closed_date.isoformat() if item.closed_date else None,
        "cycle_time_days": cycle_time_days(item),
    }


def _write_csv(path: str, rows: list) -> None:
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _write_sheet(wb: openpyxl.Workbook, name: str, rows: list) -> None:
    ws = wb.create_sheet(name)
    if not rows:
        return
    headers = list(rows[0].keys())
    ws.append(headers)
    for row in rows:
        ws.append([row[h] for h in headers])


def export_csv(summaries: List[SprintSummary], output_dir: str) -> None:
    _ensure_dir(output_dir)
    for summary in summaries:
        dev_stats = compute_developer_stats(summary.items, summary.project, summary.sprint_name)
        safe = f"{summary.project}_{summary.sprint_name}".replace(" ", "_").replace("/", "_")

        _write_csv(
            os.path.join(output_dir, f"{safe}_items.csv"),
            [_items_row(i) for i in summary.items],
        )
        _write_csv(
            os.path.join(output_dir, f"{safe}_developers.csv"),
            [_dev_row(d) for d in dev_stats],
        )
        _write_csv(
            os.path.join(output_dir, f"{safe}_cycle_time.csv"),
            [_cycle_time_row(i) for i in summary.items if cycle_time_days(i) is not None],
        )


def export_json(summaries: List[SprintSummary], output_dir: str, date_str: str) -> None:
    _ensure_dir(output_dir)
    all_items, all_devs, all_cycle = [], [], []

    for summary in summaries:
        dev_stats = compute_developer_stats(summary.items, summary.project, summary.sprint_name)
        all_items.extend(_items_row(i) for i in summary.items)
        all_devs.extend(_dev_row(d) for d in dev_stats)
        all_cycle.extend(
            _cycle_time_row(i) for i in summary.items if cycle_time_days(i) is not None
        )

    path = os.path.join(output_dir, f"report_{date_str}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"items": all_items, "developers": all_devs, "cycle_time": all_cycle},
                  f, indent=2, default=str)


def export_excel(summaries: List[SprintSummary], output_dir: str, date_str: str) -> None:
    _ensure_dir(output_dir)
    all_items, all_devs, all_cycle = [], [], []

    for summary in summaries:
        dev_stats = compute_developer_stats(summary.items, summary.project, summary.sprint_name)
        all_items.extend(_items_row(i) for i in summary.items)
        all_devs.extend(_dev_row(d) for d in dev_stats)
        all_cycle.extend(
            _cycle_time_row(i) for i in summary.items if cycle_time_days(i) is not None
        )

    wb = openpyxl.Workbook()
    _write_sheet(wb, "Items", all_items)
    _write_sheet(wb, "Developers", all_devs)
    _write_sheet(wb, "Cycle Time", all_cycle)

    if "Sheet" in wb.sheetnames:
        del wb["Sheet"]

    wb.save(os.path.join(output_dir, f"report_{date_str}.xlsx"))

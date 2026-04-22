from collections import defaultdict
from statistics import mean
from typing import Dict, List, Optional

from .models import DeveloperStats, WorkItem

COMPLETED_STATES = {"Resolved", "Closed", "Done"}


def count_by_type(items: List[WorkItem]) -> Dict[str, int]:
    counts: Dict[str, int] = defaultdict(int)
    for item in items:
        counts[item.type] += 1
    return dict(counts)


def count_by_state(items: List[WorkItem]) -> Dict[str, int]:
    counts: Dict[str, int] = defaultdict(int)
    for item in items:
        counts[item.state] += 1
    return dict(counts)


def cycle_time_days(item: WorkItem) -> Optional[float]:
    if item.activated_date is None or item.closed_date is None:
        return None
    delta = item.closed_date - item.activated_date
    return delta.total_seconds() / 86400


def compute_developer_stats(
    items: List[WorkItem], project: str, sprint_name: str
) -> List[DeveloperStats]:
    by_dev: Dict[str, List[WorkItem]] = defaultdict(list)
    for item in items:
        by_dev[item.assigned_to].append(item)

    result = []
    for name, dev_items in by_dev.items():
        completed = [i for i in dev_items if i.state in COMPLETED_STATES]
        cycle_times = [
            ct for i in completed if (ct := cycle_time_days(i)) is not None
        ]
        result.append(
            DeveloperStats(
                name=name,
                project=project,
                sprint_name=sprint_name,
                assigned_count=len(dev_items),
                completed_count=len(completed),
                total_points=sum(i.story_points for i in dev_items),
                completed_points=sum(i.story_points for i in completed),
                avg_cycle_time_days=mean(cycle_times) if cycle_times else None,
            )
        )
    return result

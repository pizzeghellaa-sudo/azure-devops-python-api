from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class WorkItem:
    id: int
    title: str
    type: str
    state: str
    assigned_to: str
    story_points: float
    created_date: datetime
    activated_date: Optional[datetime]
    closed_date: Optional[datetime]
    sprint_name: str
    project: str


@dataclass
class DeveloperStats:
    name: str
    project: str
    sprint_name: str
    assigned_count: int
    completed_count: int
    total_points: float
    completed_points: float
    avg_cycle_time_days: Optional[float]


@dataclass
class SprintSummary:
    project: str
    sprint_name: str
    start_date: datetime
    end_date: datetime
    items: List[WorkItem]
    developer_stats: List[DeveloperStats] = field(default_factory=list)

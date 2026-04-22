# Azure Sprint Stats — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a Python CLI utility that fetches Azure DevOps sprint work items across multiple projects and exports statistics to CSV, JSON, and Excel.

**Architecture:** Layered package — `fetcher.py` owns all SDK calls, `stats.py` owns pure computation (no I/O), `exporters.py` owns all file writing. The CLI wires them together via `cli.py`. This separation allows Phase 2 (web dashboard) to reuse `stats.py` and `models.py` without changes.

**Tech Stack:** Python 3.11+, azure-devops SDK (v7.1), python-dotenv, openpyxl, pytest

---

## File Map

| File | Responsibility |
|---|---|
| `azure_sprint_stats/__init__.py` | Package marker |
| `azure_sprint_stats/__main__.py` | `python -m azure_sprint_stats` entry |
| `azure_sprint_stats/models.py` | `WorkItem`, `DeveloperStats`, `SprintSummary` dataclasses |
| `azure_sprint_stats/config.py` | Load `.env` into typed `Config` dataclass |
| `azure_sprint_stats/stats.py` | Pure functions: counts, cycle time, developer breakdown |
| `azure_sprint_stats/exporters.py` | CSV / JSON / Excel writers |
| `azure_sprint_stats/fetcher.py` | All Azure DevOps SDK interactions |
| `azure_sprint_stats/cli.py` | `argparse` + wiring |
| `tests/test_models.py` | Model instantiation tests |
| `tests/test_config.py` | Config loading and validation tests |
| `tests/test_stats.py` | Stats computation tests |
| `tests/test_exporters.py` | File export tests (tmp dir) |
| `tests/test_fetcher.py` | Fetcher tests (mocked SDK) |
| `tests/test_cli.py` | CLI argument parsing and wiring tests |
| `requirements.txt` | Runtime deps |
| `requirements-dev.txt` | Test/dev deps |
| `.env.example` | Template for `.env` |
| `pyproject.toml` | Pytest configuration |

---

## Setup (run once before any task)

```bash
# Install the local Azure DevOps SDK
pip install -e azure-devops/

# Install runtime + dev dependencies (created in Task 1)
pip install -r requirements.txt -r requirements-dev.txt
```

---

## Task 1: Project Scaffold

**Files:**
- Create: `azure_sprint_stats/__init__.py`
- Create: `azure_sprint_stats/__main__.py`
- Create: `tests/__init__.py`
- Create: `requirements.txt`
- Create: `requirements-dev.txt`
- Create: `.env.example`
- Create: `pyproject.toml`

- [ ] **Step 1: Create package directories**

```bash
mkdir -p azure_sprint_stats tests
```

- [ ] **Step 2: Create `azure_sprint_stats/__init__.py`**

```python
```
(empty file — package marker)

- [ ] **Step 3: Create `azure_sprint_stats/__main__.py`**

```python
from .cli import main

main()
```

- [ ] **Step 4: Create `tests/__init__.py`**

```python
```
(empty file)

- [ ] **Step 5: Create `requirements.txt`**

```
azure-devops>=7.1.0b4
python-dotenv>=1.0.0
openpyxl>=3.1.0
```

- [ ] **Step 6: Create `requirements-dev.txt`**

```
pytest>=7.4
pytest-cov>=4.0
```

- [ ] **Step 7: Create `.env.example`**

```env
AZURE_DEVOPS_PAT=your_personal_access_token_here
AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-org
AZURE_DEVOPS_PROJECTS=ProjectA,ProjectB
AZURE_DEVOPS_PAST_SPRINTS=3
AZURE_DEVOPS_OUTPUT_DIR=./output
AZURE_DEVOPS_FORMATS=csv,json,xlsx
# Optional per-project team name override:
# AZURE_DEVOPS_TEAM_ProjectA=Custom Team Name
```

- [ ] **Step 8: Create `pyproject.toml`**

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
```

- [ ] **Step 9: Install dependencies**

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

- [ ] **Step 10: Verify pytest discovers tests (none yet)**

```bash
pytest --collect-only
```
Expected: `no tests ran`

- [ ] **Step 11: Commit**

```bash
git add azure_sprint_stats/ tests/ requirements.txt requirements-dev.txt .env.example pyproject.toml
git commit -m "feat: scaffold azure_sprint_stats package"
```

---

## Task 2: Data Models (`models.py`)

**Files:**
- Create: `azure_sprint_stats/models.py`
- Create: `tests/test_models.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_models.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_models.py -v
```
Expected: `ImportError: cannot import name 'WorkItem' from 'azure_sprint_stats.models'`

- [ ] **Step 3: Implement `azure_sprint_stats/models.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_models.py -v
```
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add azure_sprint_stats/models.py tests/test_models.py
git commit -m "feat: add WorkItem, DeveloperStats, SprintSummary models"
```

---

## Task 3: Config Loader (`config.py`)

**Files:**
- Create: `azure_sprint_stats/config.py`
- Create: `tests/test_config.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_config.py`:

```python
import os
import pytest
from azure_sprint_stats.config import load_config, Config


def set_env(monkeypatch, **kwargs):
    monkeypatch.setenv("AZURE_DEVOPS_PAT", kwargs.get("pat", "test-pat"))
    monkeypatch.setenv("AZURE_DEVOPS_ORG_URL", kwargs.get("org_url", "https://dev.azure.com/myorg"))
    if "projects" in kwargs:
        monkeypatch.setenv("AZURE_DEVOPS_PROJECTS", kwargs["projects"])
    if "past_sprints" in kwargs:
        monkeypatch.setenv("AZURE_DEVOPS_PAST_SPRINTS", str(kwargs["past_sprints"]))
    if "output_dir" in kwargs:
        monkeypatch.setenv("AZURE_DEVOPS_OUTPUT_DIR", kwargs["output_dir"])
    if "formats" in kwargs:
        monkeypatch.setenv("AZURE_DEVOPS_FORMATS", kwargs["formats"])


def test_load_config_raises_when_pat_missing(monkeypatch):
    monkeypatch.delenv("AZURE_DEVOPS_PAT", raising=False)
    monkeypatch.setenv("AZURE_DEVOPS_ORG_URL", "https://dev.azure.com/myorg")
    with pytest.raises(ValueError, match="AZURE_DEVOPS_PAT"):
        load_config()


def test_load_config_raises_when_org_url_missing(monkeypatch):
    monkeypatch.setenv("AZURE_DEVOPS_PAT", "test-pat")
    monkeypatch.delenv("AZURE_DEVOPS_ORG_URL", raising=False)
    with pytest.raises(ValueError, match="AZURE_DEVOPS_ORG_URL"):
        load_config()


def test_load_config_parses_projects(monkeypatch):
    set_env(monkeypatch, projects="Alpha,Beta, Gamma")
    config = load_config()
    assert config.projects == ["Alpha", "Beta", "Gamma"]


def test_load_config_defaults(monkeypatch):
    set_env(monkeypatch)
    monkeypatch.delenv("AZURE_DEVOPS_PROJECTS", raising=False)
    monkeypatch.delenv("AZURE_DEVOPS_PAST_SPRINTS", raising=False)
    monkeypatch.delenv("AZURE_DEVOPS_OUTPUT_DIR", raising=False)
    monkeypatch.delenv("AZURE_DEVOPS_FORMATS", raising=False)
    config = load_config()
    assert config.projects == []
    assert config.past_sprints == 0
    assert config.output_dir == "./output"
    assert config.formats == ["csv", "json", "xlsx"]


def test_load_config_past_sprints(monkeypatch):
    set_env(monkeypatch, past_sprints=3)
    config = load_config()
    assert config.past_sprints == 3


def test_load_config_team_override(monkeypatch):
    set_env(monkeypatch)
    monkeypatch.setenv("AZURE_DEVOPS_TEAM_MyProject", "Custom Team")
    config = load_config()
    assert config.team_overrides.get("MyProject") == "Custom Team"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_config.py -v
```
Expected: `ImportError: cannot import name 'load_config'`

- [ ] **Step 3: Implement `azure_sprint_stats/config.py`**

```python
import os
from dataclasses import dataclass, field
from typing import Dict, List

from dotenv import load_dotenv


@dataclass
class Config:
    pat: str
    org_url: str
    projects: List[str] = field(default_factory=list)
    past_sprints: int = 0
    output_dir: str = "./output"
    formats: List[str] = field(default_factory=lambda: ["csv", "json", "xlsx"])
    team_overrides: Dict[str, str] = field(default_factory=dict)


def load_config(env_file: str = ".env") -> Config:
    load_dotenv(env_file)

    pat = os.environ.get("AZURE_DEVOPS_PAT")
    org_url = os.environ.get("AZURE_DEVOPS_ORG_URL")

    if not pat:
        raise ValueError("AZURE_DEVOPS_PAT environment variable is required")
    if not org_url:
        raise ValueError("AZURE_DEVOPS_ORG_URL environment variable is required")

    projects_raw = os.environ.get("AZURE_DEVOPS_PROJECTS", "")
    projects = [p.strip() for p in projects_raw.split(",") if p.strip()]

    past_sprints = int(os.environ.get("AZURE_DEVOPS_PAST_SPRINTS", "0"))
    output_dir = os.environ.get("AZURE_DEVOPS_OUTPUT_DIR", "./output")
    formats_raw = os.environ.get("AZURE_DEVOPS_FORMATS", "csv,json,xlsx")
    formats = [f.strip() for f in formats_raw.split(",") if f.strip()]

    team_overrides: Dict[str, str] = {}
    for key, value in os.environ.items():
        if key.startswith("AZURE_DEVOPS_TEAM_"):
            project_name = key[len("AZURE_DEVOPS_TEAM_"):]
            team_overrides[project_name] = value

    return Config(
        pat=pat,
        org_url=org_url,
        projects=projects,
        past_sprints=past_sprints,
        output_dir=output_dir,
        formats=formats,
        team_overrides=team_overrides,
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_config.py -v
```
Expected: `6 passed`

- [ ] **Step 5: Commit**

```bash
git add azure_sprint_stats/config.py tests/test_config.py
git commit -m "feat: add config loader with .env support"
```

---

## Task 4: Stats Computation (`stats.py`)

**Files:**
- Create: `azure_sprint_stats/stats.py`
- Create: `tests/test_stats.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_stats.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_stats.py -v
```
Expected: `ImportError: cannot import name 'count_by_type'`

- [ ] **Step 3: Implement `azure_sprint_stats/stats.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_stats.py -v
```
Expected: `9 passed`

- [ ] **Step 5: Commit**

```bash
git add azure_sprint_stats/stats.py tests/test_stats.py
git commit -m "feat: add stats computation (counts, cycle time, developer breakdown)"
```

---

## Task 5: Exporters (`exporters.py`)

**Files:**
- Create: `azure_sprint_stats/exporters.py`
- Create: `tests/test_exporters.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_exporters.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_exporters.py -v
```
Expected: `ImportError: cannot import name 'export_csv'`

- [ ] **Step 3: Implement `azure_sprint_stats/exporters.py`**

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_exporters.py -v
```
Expected: `7 passed`

- [ ] **Step 5: Commit**

```bash
git add azure_sprint_stats/exporters.py tests/test_exporters.py
git commit -m "feat: add CSV, JSON, and Excel exporters"
```

---

## Task 6: Fetcher (`fetcher.py`)

**Files:**
- Create: `azure_sprint_stats/fetcher.py`
- Create: `tests/test_fetcher.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_fetcher.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_fetcher.py -v
```
Expected: `ImportError: cannot import name '_parse_date'`

- [ ] **Step 3: Implement `azure_sprint_stats/fetcher.py`**

```python
import logging
from datetime import datetime
from typing import List, Optional

from azure.devops.connection import Connection
from azure.devops.v7_1.work.models import TeamContext
from msrest.authentication import BasicAuthentication

from .config import Config
from .models import SprintSummary, WorkItem

logger = logging.getLogger(__name__)

WORK_ITEM_FIELDS = [
    "System.Title",
    "System.WorkItemType",
    "System.State",
    "System.AssignedTo",
    "Microsoft.VSTS.Scheduling.StoryPoints",
    "System.CreatedDate",
    "System.ActivatedDate",
    "Microsoft.VSTS.Common.ClosedDate",
    "System.IterationPath",
]


def _parse_date(value) -> Optional[datetime]:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _team_name(project: str, config: Config) -> str:
    return config.team_overrides.get(project, f"{project} Team")


def _work_item_from_api(raw, sprint_name: str, project: str) -> WorkItem:
    fields = raw.fields
    assigned_ref = fields.get("System.AssignedTo")
    assigned_to = assigned_ref.display_name if assigned_ref else "Unassigned"
    story_points = fields.get("Microsoft.VSTS.Scheduling.StoryPoints") or 0.0

    return WorkItem(
        id=raw.id,
        title=fields.get("System.Title", ""),
        type=fields.get("System.WorkItemType", ""),
        state=fields.get("System.State", ""),
        assigned_to=assigned_to,
        story_points=float(story_points),
        created_date=_parse_date(fields.get("System.CreatedDate")),
        activated_date=_parse_date(fields.get("System.ActivatedDate")),
        closed_date=_parse_date(fields.get("Microsoft.VSTS.Common.ClosedDate")),
        sprint_name=sprint_name,
        project=project,
    )


def fetch_sprint_summaries(config: Config) -> List[SprintSummary]:
    credentials = BasicAuthentication("", config.pat)
    connection = Connection(base_url=config.org_url, creds=credentials)
    work_client = connection.clients.get_work_client()
    wit_client = connection.clients.get_work_item_tracking_client()

    summaries = []
    for project in config.projects:
        try:
            summaries.extend(
                _fetch_project_sprints(project, config, work_client, wit_client)
            )
        except Exception as exc:
            logger.warning(f"Skipping project {project!r}: {exc}")

    return summaries


def _fetch_project_sprints(project, config, work_client, wit_client) -> List[SprintSummary]:
    team_context = TeamContext(project=project, team=_team_name(project, config))

    current = work_client.get_team_iterations(team_context, timeframe="current")
    if not current:
        logger.warning(f"No active sprint found for project {project!r}")
        return []

    iterations = [current[0]]

    if config.past_sprints > 0:
        all_iterations = work_client.get_team_iterations(team_context)
        past = sorted(
            [i for i in all_iterations if i.attributes.time_frame == "past"],
            key=lambda i: i.attributes.finish_date or datetime.min,
            reverse=True,
        )
        iterations.extend(past[: config.past_sprints])

    summaries = []
    for iteration in iterations:
        try:
            summary = _fetch_iteration(project, iteration, team_context, work_client, wit_client)
            if summary:
                summaries.append(summary)
        except Exception as exc:
            logger.warning(f"Skipping iteration {iteration.name!r} in {project!r}: {exc}")

    return summaries


def _fetch_iteration(project, iteration, team_context, work_client, wit_client) -> Optional[SprintSummary]:
    iteration_items = work_client.get_iteration_work_items(team_context, iteration.id)
    if not iteration_items or not iteration_items.work_item_relations:
        return None

    item_ids = [rel.target.id for rel in iteration_items.work_item_relations if rel.target]

    work_items = []
    for i in range(0, len(item_ids), 200):
        chunk = item_ids[i : i + 200]
        batch = wit_client.get_work_items(
            ids=chunk, fields=WORK_ITEM_FIELDS, error_policy="omit"
        )
        for raw in batch or []:
            try:
                work_items.append(_work_item_from_api(raw, iteration.name, project))
            except Exception as exc:
                logger.error(f"Skipping work item {raw.id}: {exc}")

    return SprintSummary(
        project=project,
        sprint_name=iteration.name,
        start_date=iteration.attributes.start_date,
        end_date=iteration.attributes.finish_date,
        items=work_items,
        developer_stats=[],
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_fetcher.py -v
```
Expected: `13 passed`

- [ ] **Step 5: Commit**

```bash
git add azure_sprint_stats/fetcher.py tests/test_fetcher.py
git commit -m "feat: add Azure DevOps fetcher with pagination and error handling"
```

---

## Task 7: CLI Entry Point (`cli.py`)

**Files:**
- Create: `azure_sprint_stats/cli.py`
- Create: `tests/test_cli.py`

- [ ] **Step 1: Write failing tests**

Create `tests/test_cli.py`:

```python
import sys
from unittest.mock import MagicMock, patch

import pytest

from azure_sprint_stats.cli import parse_args, main
from azure_sprint_stats.config import Config


def make_config(**overrides):
    defaults = dict(
        pat="test-pat",
        org_url="https://dev.azure.com/org",
        projects=["ProjectA"],
        past_sprints=0,
        output_dir="./output",
        formats=["csv", "json", "xlsx"],
        team_overrides={},
    )
    defaults.update(overrides)
    return Config(**defaults)


# --- parse_args ---

def test_parse_args_defaults():
    args = parse_args([])
    assert args.past is None
    assert args.format is None
    assert args.project is None
    assert args.output is None


def test_parse_args_past():
    args = parse_args(["--past", "3"])
    assert args.past == 3


def test_parse_args_format():
    args = parse_args(["--format", "csv", "json"])
    assert args.format == ["csv", "json"]


def test_parse_args_project():
    args = parse_args(["--project", "Alpha", "Beta"])
    assert args.project == ["Alpha", "Beta"]


def test_parse_args_output():
    args = parse_args(["--output", "./reports"])
    assert args.output == "./reports"


# --- main ---

def test_main_exits_1_when_config_raises(monkeypatch):
    monkeypatch.delenv("AZURE_DEVOPS_PAT", raising=False)
    monkeypatch.delenv("AZURE_DEVOPS_ORG_URL", raising=False)
    with pytest.raises(SystemExit) as exc_info:
        main([])
    assert exc_info.value.code == 1


def test_main_exits_1_when_no_projects():
    config = make_config(projects=[])
    with patch("azure_sprint_stats.cli.load_config", return_value=config):
        with pytest.raises(SystemExit) as exc_info:
            main([])
    assert exc_info.value.code == 1


def test_main_applies_cli_overrides():
    config = make_config()
    summaries = [MagicMock()]
    summaries[0].items = []

    with patch("azure_sprint_stats.cli.load_config", return_value=config), \
         patch("azure_sprint_stats.cli.fetch_sprint_summaries", return_value=summaries) as mock_fetch, \
         patch("azure_sprint_stats.cli.export_csv") as mock_csv, \
         patch("azure_sprint_stats.cli.export_json") as mock_json, \
         patch("azure_sprint_stats.cli.export_excel") as mock_excel:
        main(["--past", "2", "--format", "csv", "--output", "./out"])

    assert config.past_sprints == 2
    assert config.formats == ["csv"]
    assert config.output_dir == "./out"
    mock_csv.assert_called_once()
    mock_json.assert_not_called()
    mock_excel.assert_not_called()


def test_main_calls_all_exporters_by_default():
    config = make_config()
    summaries = [MagicMock()]
    summaries[0].items = []

    with patch("azure_sprint_stats.cli.load_config", return_value=config), \
         patch("azure_sprint_stats.cli.fetch_sprint_summaries", return_value=summaries), \
         patch("azure_sprint_stats.cli.export_csv") as mock_csv, \
         patch("azure_sprint_stats.cli.export_json") as mock_json, \
         patch("azure_sprint_stats.cli.export_excel") as mock_excel:
        main([])

    mock_csv.assert_called_once()
    mock_json.assert_called_once()
    mock_excel.assert_called_once()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_cli.py -v
```
Expected: `ImportError: cannot import name 'parse_args'`

- [ ] **Step 3: Implement `azure_sprint_stats/cli.py`**

```python
import argparse
import logging
import sys
from datetime import date
from typing import List, Optional

from .config import load_config
from .exporters import export_csv, export_excel, export_json
from .fetcher import fetch_sprint_summaries

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Azure DevOps sprint statistics exporter")
    parser.add_argument("--past", type=int, help="Number of past sprints to include")
    parser.add_argument(
        "--format", nargs="+", choices=["csv", "json", "xlsx"], help="Output formats"
    )
    parser.add_argument("--project", nargs="+", help="Override project list from .env")
    parser.add_argument("--output", help="Output directory")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> None:
    args = parse_args(argv)

    try:
        config = load_config()
    except ValueError as exc:
        logger.error(str(exc))
        sys.exit(1)

    if args.past is not None:
        config.past_sprints = args.past
    if args.format:
        config.formats = args.format
    if args.project:
        config.projects = args.project
    if args.output:
        config.output_dir = args.output

    if not config.projects:
        logger.error("No projects configured. Set AZURE_DEVOPS_PROJECTS or use --project.")
        sys.exit(1)

    logger.info(f"Fetching sprint data for {len(config.projects)} project(s)...")
    summaries = fetch_sprint_summaries(config)

    if not summaries:
        logger.warning("No sprint data found.")
        sys.exit(0)

    date_str = date.today().isoformat()

    if "csv" in config.formats:
        export_csv(summaries, config.output_dir)
        logger.info(f"CSV files written to {config.output_dir}/")

    if "json" in config.formats:
        export_json(summaries, config.output_dir, date_str)
        logger.info(f"JSON report: {config.output_dir}/report_{date_str}.json")

    if "xlsx" in config.formats:
        export_excel(summaries, config.output_dir, date_str)
        logger.info(f"Excel report: {config.output_dir}/report_{date_str}.xlsx")
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_cli.py -v
```
Expected: `9 passed`

- [ ] **Step 5: Run all tests to verify nothing is broken**

```bash
pytest -v
```
Expected: all tests pass (target: ~44 passed)

- [ ] **Step 6: Commit**

```bash
git add azure_sprint_stats/cli.py tests/test_cli.py
git commit -m "feat: add CLI entry point with argparse and exporter wiring"
```

---

## Final Verification

- [ ] **Run full test suite**

```bash
pytest -v --tb=short
```
Expected: all tests pass, 0 failures

- [ ] **Smoke test the CLI help**

```bash
python -m azure_sprint_stats --help
```
Expected output:
```
usage: __main__.py [-h] [--past PAST] [--format {csv,json,xlsx} ...]
                   [--project PROJECT [PROJECT ...]] [--output OUTPUT]

Azure DevOps sprint statistics exporter
...
```

- [ ] **Final commit**

```bash
git add -A
git commit -m "feat: complete azure_sprint_stats utility - fetch, compute, export sprint stats"
```

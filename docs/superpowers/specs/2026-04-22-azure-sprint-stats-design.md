# Azure Sprint Stats — Design Spec

**Date:** 2026-04-22  
**Status:** Approved  
**Author:** andrea pizzeghella

---

## Overview

A Python utility that connects to one Azure DevOps organization, fetches work item data from the current sprint (and optionally past sprints) across multiple projects, and exports statistics to CSV, JSON, and Excel. Designed as Phase 1 of a two-phase project; Phase 2 will add a web dashboard (Flask/FastAPI) that reuses the same data layer.

---

## Goals

- Authenticate via Personal Access Token (PAT) stored in `.env`
- Fetch sprint data (current + configurable number of past sprints) from multiple projects in one org
- Compute: work item counts by type/status, per-developer breakdown, cycle time per item
- Export results to CSV, JSON, and/or Excel
- Clean CLI interface with sensible defaults

---

## Package Structure

```
azure_sprint_stats/
├── __init__.py
├── config.py          # Loads .env (PAT, org URL, project list, past_sprints count)
├── models.py          # Dataclasses: WorkItem, SprintSummary, DeveloperStats
├── fetcher.py         # Wraps azure-devops-python-api: gets iterations + work items
├── stats.py           # Pure functions: compute counts, cycle time, developer breakdown
├── exporters.py       # Writes CSV / JSON / Excel from stats output
└── cli.py             # argparse entry point

.env                   # AZURE_DEVOPS_PAT, AZURE_DEVOPS_ORG_URL, etc.
requirements.txt
CLAUDE.md
```

---

## Data Flow

```
.env
  └─▶ config.py
        └─▶ fetcher.py  ──▶  Azure DevOps API
              │               (WorkClient + WorkItemTrackingClient)
              ▼
           models.py (SprintSummary, WorkItem, DeveloperStats)
              │
              ▼
           stats.py  (pure computation, no I/O)
              │
              ▼
           exporters.py  ──▶  output/
                               ├── {project}_{sprint}_items.csv
                               ├── {project}_{sprint}_developers.csv
                               ├── {project}_{sprint}_cycle_time.csv
                               ├── report_{date}.json
                               └── report_{date}.xlsx
```

---

## Configuration (`.env`)

```env
AZURE_DEVOPS_PAT=your_personal_access_token
AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-org
AZURE_DEVOPS_PROJECTS=ProjectA,ProjectB,ProjectC
AZURE_DEVOPS_PAST_SPRINTS=3
AZURE_DEVOPS_OUTPUT_DIR=./output
AZURE_DEVOPS_FORMATS=csv,json,xlsx
```

All values can be overridden via CLI flags at runtime.

---

## Data Models (`models.py`)

```python
@dataclass
class WorkItem:
    id: int
    title: str
    type: str               # "User Story", "Bug", "Task", "Issue"
    state: str              # "To Do", "Active", "Resolved", "Closed"
    assigned_to: str        # extracted from IdentityRef.display_name
    story_points: float     # defaults to 0.0 if unestimated
    created_date: datetime
    activated_date: datetime | None   # System.ActivatedDate
    closed_date: datetime | None      # Microsoft.VSTS.Common.ClosedDate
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
    avg_cycle_time_days: float | None

@dataclass
class SprintSummary:
    project: str
    sprint_name: str
    start_date: datetime
    end_date: datetime
    items: list[WorkItem]
    developer_stats: list[DeveloperStats]
```

---

## Statistics (`stats.py`)

All functions are pure (no I/O, no side effects).

| Stat | Computation |
|---|---|
| Counts by type | Group `items` by `type`, count per group |
| Counts by status | Group `items` by `state`, count per group |
| Per-developer assigned | Group by `assigned_to`, count all items |
| Per-developer completed | Group by `assigned_to`, filter `state in {Resolved, Closed}` |
| Per-developer points | Sum `story_points` for closed items per developer |
| Cycle time (per item) | `closed_date - activated_date` in days (only for items with both dates) |
| Avg cycle time (per developer) | Mean of per-item cycle times, grouped by `assigned_to` |

---

## Exporters (`exporters.py`)

### CSV — one file per report type per sprint
```
output/
  {Project}_{Sprint}_items.csv
  {Project}_{Sprint}_developers.csv
  {Project}_{Sprint}_cycle_time.csv
```

### JSON — all projects merged, one file per run
```
output/report_{YYYY-MM-DD}.json
```

### Excel — one workbook per run, one sheet per report type
```
output/report_{YYYY-MM-DD}.xlsx
  Sheets: Items | Developers | Cycle Time
```

---

## CLI Interface (`cli.py`)

```bash
# Current sprint, all configured projects, all formats
python -m azure_sprint_stats

# Include last 3 sprints
python -m azure_sprint_stats --past 3

# Specific formats only
python -m azure_sprint_stats --format json csv

# Override project list
python -m azure_sprint_stats --project ProjectA ProjectB

# Override output directory
python -m azure_sprint_stats --output ./reports
```

---

## Error Handling

| Scenario | Behavior |
|---|---|
| Missing PAT or org URL | Fail fast with descriptive message at startup |
| Project not found | Log warning, skip project, continue with others |
| No active sprint for a project | Log warning, skip project |
| Work item fetch failure | Log error with item ID, skip item, continue |
| Output directory missing | Create automatically |
| Invalid date fields on work item | Treat `activated_date` / `closed_date` as `None`, exclude from cycle time |

---

## Azure DevOps API Usage

Uses `azure-devops` Python SDK (`azure-devops-python-api`):

- **`WorkClient.get_team_iterations(team_context, timeframe='current')`** — get current iteration
- **`WorkClient.get_team_iterations(team_context)`** — get all iterations to resolve past sprints by date
- **`WorkClient.get_iteration_work_items(team_context, iteration_id)`** — get work item refs in a sprint
- **`WorkItemTrackingClient.get_work_items_batch(ids, fields=[...])`** — fetch full item data in one call; **max 200 IDs per call** — fetcher must paginate in chunks of 200

**Team context:** Each API call requires a `TeamContext(project=project_name, team=f"{project_name} Team")`. The default team name follows the `{ProjectName} Team` convention. If a project uses a custom default team name, it can be configured via `AZURE_DEVOPS_TEAM_{PROJECT}=CustomTeamName` env var.

**`assigned_to` field:** The API returns an `IdentityRef` object. Extract the display name via `identity_ref.display_name`. Treat `None` (unassigned items) as the string `"Unassigned"`.

Fields requested per work item:
`System.Title`, `System.WorkItemType`, `System.State`, `System.AssignedTo`,
`Microsoft.VSTS.Scheduling.StoryPoints`, `System.CreatedDate`,
`System.ActivatedDate`, `Microsoft.VSTS.Common.ClosedDate`,
`System.IterationPath`

---

## Dependencies

```
azure-devops>=7.1.0b4
python-dotenv>=1.0.0
openpyxl>=3.1.0          # Excel export
```

---

## Phase 2 Notes (Web Dashboard)

The `stats.py` and `models.py` modules are intentionally I/O-free so a Flask/FastAPI layer can import and call them directly. The dashboard will call `fetcher.py` + `stats.py` and serve the results as JSON to a frontend. No changes to the core data layer will be needed.

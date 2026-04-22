# Azure Sprint Stats

Python utility that connects to an Azure DevOps organization, fetches sprint work item data across multiple projects, and exports statistics to CSV, JSON, and Excel.

## Purpose

- Pull current sprint (+ configurable past sprints) data from multiple Azure DevOps projects
- Compute: item counts by type/status, per-developer breakdown, cycle time
- Export to CSV, JSON, Excel
- Phase 2 (future): Flask/FastAPI web dashboard reusing the same data layer

## Tech Stack

- Python 3.11+
- `azure-devops` SDK (`azure-devops-python-api` v7.1)
- `python-dotenv` — `.env` config loading
- `openpyxl` — Excel export
- `argparse` — CLI interface

## Package Structure

```
azure_sprint_stats/
├── __init__.py
├── config.py       # Loads .env into a typed Config dataclass
├── models.py       # WorkItem, SprintSummary, DeveloperStats dataclasses
├── fetcher.py      # Azure DevOps API calls (WorkClient + WorkItemTrackingClient)
├── stats.py        # Pure computation — no I/O, no side effects
├── exporters.py    # CSV / JSON / Excel writers
└── cli.py          # argparse entry point, wires everything together
```

## Key Patterns

- `stats.py` is pure — it takes models, returns models/dicts. No file I/O, no API calls.
- `fetcher.py` owns all Azure DevOps SDK interactions. Never call the SDK from other modules.
- `exporters.py` owns all file writing. Never write files from `cli.py` directly.
- Config is loaded once at startup in `cli.py` and passed explicitly — no global state.

## Configuration (`.env`)

```env
AZURE_DEVOPS_PAT=your_personal_access_token
AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-org
AZURE_DEVOPS_PROJECTS=ProjectA,ProjectB,ProjectC
AZURE_DEVOPS_PAST_SPRINTS=3
AZURE_DEVOPS_OUTPUT_DIR=./output
AZURE_DEVOPS_FORMATS=csv,json,xlsx
```

Never commit `.env`. It is in `.gitignore`.

## Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run with defaults (current sprint, all projects, all formats)
python -m azure_sprint_stats

# Include past sprints
python -m azure_sprint_stats --past 3

# Specific output formats
python -m azure_sprint_stats --format json csv

# Override projects
python -m azure_sprint_stats --project ProjectA ProjectB

# Override output dir
python -m azure_sprint_stats --output ./reports
```

## Output Files

```
output/
  {Project}_{Sprint}_items.csv
  {Project}_{Sprint}_developers.csv
  {Project}_{Sprint}_cycle_time.csv
  report_{YYYY-MM-DD}.json
  report_{YYYY-MM-DD}.xlsx        # sheets: Items, Developers, Cycle Time
```

## Azure DevOps API

- `WorkClient.get_team_iterations()` — resolve current and past sprints
- `WorkClient.get_iteration_work_items()` — get work item IDs in a sprint
- `WorkItemTrackingClient.get_work_items_batch()` — fetch full item data

Work item fields fetched:
`System.Title`, `System.WorkItemType`, `System.State`, `System.AssignedTo`,
`Microsoft.VSTS.Scheduling.StoryPoints`, `System.CreatedDate`,
`System.ActivatedDate`, `Microsoft.VSTS.Common.ClosedDate`, `System.IterationPath`

**Important SDK details:**
- `System.AssignedTo` returns an `IdentityRef` — extract `.display_name`. Treat `None` as `"Unassigned"`.
- `get_work_items_batch` is limited to 200 IDs per call — paginate in chunks of 200.
- API calls require `TeamContext(project=name, team=f"{name} Team")`. Custom team names configurable via `AZURE_DEVOPS_TEAM_{PROJECT}` env var.
- `story_points` may be `None` for unestimated items — default to `0.0`.

## Cycle Time

Computed as `closed_date - activated_date` in days.
Uses `System.ActivatedDate` and `Microsoft.VSTS.Common.ClosedDate` fields directly.
Items missing either date are excluded from cycle time calculations.

## Error Handling Rules

- Missing PAT or org URL → fail fast at startup
- Project not found / no active sprint → log warning, skip, continue
- Individual work item fetch failure → log error, skip item, continue
- Output dir missing → create automatically

## Design Spec

Full design document: `docs/superpowers/specs/2026-04-22-azure-sprint-stats-design.md`

## Execution
 To use the utility, copy .env.example to .env, fill in your PAT and org details, then:

  python -m azure_sprint_stats                      # current sprint, all formats
  python -m azure_sprint_stats --past 3             # include last 3 sprints
  python -m azure_sprint_stats --format csv json    # specific formats only


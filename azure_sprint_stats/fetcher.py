import logging
from datetime import datetime
from typing import List, Optional

from azure.devops.v7_1.work.models import TeamContext
from azure.devops.v7_1.work.work_client import WorkClient
from azure.devops.v7_1.work_item_tracking.work_item_tracking_client import WorkItemTrackingClient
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
    if assigned_ref is None:
        assigned_to = "Unassigned"
    elif isinstance(assigned_ref, dict):
        assigned_to = assigned_ref.get("displayName") or "Unassigned"
    else:
        assigned_to = assigned_ref.display_name or "Unassigned"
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
    base_url = config.org_url.rstrip("/") + "/"
    work_client = WorkClient(base_url=base_url, creds=credentials)
    wit_client = WorkItemTrackingClient(base_url=base_url, creds=credentials)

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

    fields = list(WORK_ITEM_FIELDS)  # mutable — shrinks if a field is unavailable
    summaries = []
    for iteration in iterations:
        try:
            summary = _fetch_iteration(project, iteration, team_context, work_client, wit_client, fields)
            if summary:
                summaries.append(summary)
        except Exception as exc:
            logger.warning(f"Skipping iteration {iteration.name!r} in {project!r}: {exc}")

    return summaries


def _fetch_iteration(project, iteration, team_context, work_client, wit_client, fields: list) -> Optional[SprintSummary]:
    iteration_items = work_client.get_iteration_work_items(team_context, iteration.id)
    if not iteration_items or not iteration_items.work_item_relations:
        return None

    item_ids = [rel.target.id for rel in iteration_items.work_item_relations if rel.target]

    work_items = []
    for i in range(0, len(item_ids), 200):
        chunk = item_ids[i : i + 200]
        try:
            batch = wit_client.get_work_items(ids=chunk, fields=fields, error_policy="omit")
        except Exception as exc:
            if "System.ActivatedDate" in fields and "TF51535" in str(exc):
                fields.remove("System.ActivatedDate")
                logger.info(
                    f"Field 'System.ActivatedDate' unavailable in '{project}'; "
                    "cycle time will not be computed for this project"
                )
                batch = wit_client.get_work_items(ids=chunk, fields=fields, error_policy="omit")
            else:
                raise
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

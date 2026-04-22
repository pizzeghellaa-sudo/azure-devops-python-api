# Azure DevOps SDK v7.1 — Available Endpoints for Performance Data

All clients are under `azure-devops/azure/devops/v7_1/`.
The utility currently uses `WorkClient` and `WorkItemTrackingClient`. Everything below is available to expand coverage.

---

## Sprint & Work Item Performance

**`WorkClient`** *(already used — expand usage)*
- `get_capacities_with_identity_ref_and_totals(team_context, iteration_id)` — team member capacity (hours) vs. actual workload per sprint
- `get_capacity_with_identity_ref(team_context, iteration_id, team_member_id)` — individual capacity
- `get_total_iteration_capacities(project, iteration_id)` — rolled-up capacity totals per sprint
- `get_team_days_off(team_context, iteration_id)` — team holidays/absences (affects capacity math)
- `get_board_chart(team_context, board, chart_id)` — velocity chart, CFD (cumulative flow diagram)
- `get_board_charts(team_context, board)` — all available board charts
- `get_board_columns(team_context, board)` — WIP limits per column
- `get_delivery_timeline_data(project, id, revision, start_date, end_date)` — cross-team delivery plan view
- `get_team_settings(team_context)` — sprint cadence, backlog iteration, working days

**`WorkItemTrackingClient`** *(already used — expand usage)*
- `get_updates(id, top, skip)` — full revision history of a work item (every field change, every state transition with timestamp and author)
- `get_update(id, update_number)` — single revision detail
- `get_revisions(id, top, skip, expand)` — all field snapshots for a work item over time
- `query_by_wiql(wiql, team_context, ...)` — WIQL queries for custom filters (e.g. items reopened more than once, items unassigned at close)
- `read_reporting_revisions_get(project, fields, types, continuation_token, ...)` — bulk incremental export of all work item revisions (designed for data warehousing/reporting)
- `read_reporting_discussions(project, ...)` — bulk export of all work item comments
- `get_recent_activity_data()` — items recently viewed/modified by the current user

---

## Build & Pipeline Performance

**`BuildClient`**
- `get_builds(project, definitions, queues, build_number, min_time, max_time, result, status, ...)` — full build history with duration, result, queue time, start/finish
- `get_project_metrics(project, metric_aggregations_type)` — aggregate build metrics per project (pass rate, duration trends)
- `get_definition_metrics(project, definition_id, min_metrics_time)` — aggregate metrics per pipeline definition
- `get_build_timeline(project, build_id)` — per-stage/step durations within a build (where time is spent)
- `get_build_logs(project, build_id)` — list of all log files for a build
- `get_resource_usage(project)` — agent pool resource consumption

**`PipelinesClient`**
- `list_runs(project, pipeline_id, ...)` — all runs of a YAML pipeline with state, result, timing
- `get_run(project, pipeline_id, run_id)` — detailed run info including variables and resources

**`TaskAgentClient`**
- `get_agent_pools(pool_name, properties, pool_type, action_filter)` — agent pool inventory
- `get_agents(pool_id, agent_name, include_capabilities, ...)` — agent details, online/offline status
- `get_environment_deployment_execution_records(project, environment_id, ...)` — deployment history per environment

---

## Release & Deployment Performance

**`ReleaseClient`**
- `get_deployments(project, definition_id, definition_environment_id, created_by, min_modified_time, max_modified_time, deployment_status, ...)` — full deployment history (deployment frequency metric, lead time)
- `get_releases(project, definition_id, environment_id, ...)` — release history
- `get_release_environment(project, release_id, environment_id)` — per-environment deployment result and duration

---

## Code Review / PR Metrics

**`GitClientBase`**
- `get_pull_requests_by_project(project, search_criteria, ...)` — all PRs across all repos: creation date, completion date, status → PR cycle time (time to merge)
- `get_pull_request_reviewers(repository_id, pull_request_id, project)` — who reviewed, when, what vote
- `get_pull_request_threads(repository_id, pull_request_id, project, ...)` — review comment threads (review thoroughness)
- `get_commits(repository_id, search_criteria, project)` — commit frequency, committer breakdown
- `get_pushes(repository_id, project, skip, top, search_criteria)` — push history
- `get_stats(repository_id, project, branch_name)` — repo-level commit statistics per branch

---

## Test & Quality Performance

**`TestClient`**
- `get_test_runs(project, build_uri, owner, plan_id, ...)` — all test runs with pass/fail/total counts
- `query_test_runs(project, min_last_updated_date, max_last_updated_date, ...)` — filtered test run queries
- `get_test_run_statistics(project, run_id)` — breakdown of passed/failed/not executed/blocked per run
- `get_build_code_coverage(project, build_id, flags)` — code coverage % per build
- `get_test_run_code_coverage(project, run_id, flags)` — coverage at the test-run level
- `query_test_history(project, filter)` — pass/fail trend for a specific test over time (flaky test detection)

---

## Project Activity & Health

**`ProjectAnalysisClient`**
- `get_project_activity_metrics(project, from_date, aggregation_type)` — commits, PRs, and work item activity aggregated over time
- `get_git_repositories_activity_metrics(project, from_date, aggregation_type, skip, top)` — per-repo activity breakdown
- `get_repository_activity_metrics(project, repository_id, from_date, aggregation_type)` — single-repo activity
- `get_project_language_analytics(project)` — language composition of the codebase

---

## Team Membership & Entitlements

**`CoreClient`**
- `get_team_members_with_extended_properties(project_id, team_id, ...)` — full team roster with identity details (links developer names to license/role)
- `get_teams(project_id, mine, top, skip, expand_identity)` — all teams in a project

**`MemberEntitlementManagementClient`**
- `get_users_summary(select, project_ids, license_id)` — summary of user access levels (Basic, Stakeholder, etc.)
- `search_member_entitlements(...)` — full user entitlement list with project assignments

---

## Audit Trail

**`AuditClient`**
- `query_log(start_time, end_time, batch_size, continuation_token, skip_aggregation)` — full audit log: who changed what, when (policy changes, permission changes, etc.)

---

## Priority Ranking for Sprint Reporting

| Priority | Client | Method | Value |
|---|---|---|---|
| 1 | `WorkItemTrackingClient` | `get_updates(id)` | Exact timestamps of every state transition — accurate cycle time without relying on `System.ActivatedDate` |
| 2 | `BuildClient` | `get_builds` / `get_definition_metrics` | Build pass rate and duration per sprint |
| 3 | `GitClientBase` | `get_pull_requests_by_project` | PR lead time (created → merged) per developer |
| 4 | `WorkClient` | `get_capacities_with_identity_ref_and_totals` | Planned capacity vs. actual story points delivered |
| 5 | `TestClient` | `get_test_run_statistics` | Automated test health per build/sprint |
| 6 | `ReleaseClient` | `get_deployments` | Deployment frequency (core DORA metric) |

---

## Wiki Management

**`WikiClient`** *(resource area `bf7d82a0-8aa5-4613-94ef-6172a5ea01f3` — all endpoints are `[Preview API]`)*

### Wiki (Collection) — CRUD
*API version `7.1-preview.2`*
- `create_wiki(wiki_create_params, project=None)` — `POST` — Creates a new wiki (project wiki or code wiki backed by a Git repo).
- `get_all_wikis(project=None)` — `GET` — Lists all wikis in a project or collection.
- `get_wiki(wiki_identifier, project=None)` — `GET` — Gets a single wiki by ID or name.
- `update_wiki(update_parameters, wiki_identifier, project=None)` — `PATCH` — Updates wiki metadata (e.g. display name, mapped Git path).
- `delete_wiki(wiki_identifier, project=None)` — `DELETE` — Deletes the wiki corresponding to the given ID or name.

### Pages by Path
*API version `7.1-preview.1`*
- `create_or_update_page(parameters, project, wiki_identifier, path, version, comment=None, version_descriptor=None)` — `PUT` — Creates or edits a wiki page at a given path; `version` is sent as `If-Match` header for edit-conflict safety.
- `get_page(project, wiki_identifier, path=None, recursion_level=None, version_descriptor=None, include_content=None)` — `GET` — Gets page metadata/content as JSON; supports optional subtree recursion.
- `get_page_text(project, wiki_identifier, path=None, recursion_level=None, version_descriptor=None, include_content=None)` — `GET` (`Accept: text/plain`) — Streams raw Markdown content of a page.
- `get_page_zip(project, wiki_identifier, path=None, recursion_level=None, version_descriptor=None, include_content=None)` — `GET` (`Accept: application/zip`) — Streams a page (and optional subtree) as a zip archive.
- `delete_page(project, wiki_identifier, path, comment=None, version_descriptor=None)` — `DELETE` — Deletes a page by path.

### Pages by ID
*API version `7.1-preview.1`*
- `get_page_by_id(project, wiki_identifier, id, recursion_level=None, include_content=None)` — `GET` — Gets page metadata/content as JSON by page ID.
- `get_page_by_id_text(project, wiki_identifier, id, recursion_level=None, include_content=None)` — `GET` (`Accept: text/plain`) — Streams raw Markdown by page ID.
- `get_page_by_id_zip(project, wiki_identifier, id, recursion_level=None, include_content=None)` — `GET` (`Accept: application/zip`) — Streams a zip by page ID.
- `update_page_by_id(parameters, project, wiki_identifier, id, version, comment=None)` — `PATCH` — Edits a page by ID; `If-Match` required.
- `delete_page_by_id(project, wiki_identifier, id, comment=None)` — `DELETE` — Deletes a page by ID.

### Page Operations
*API version `7.1-preview.1`*
- `create_page_move(page_move_parameters, project, wiki_identifier, comment=None, version_descriptor=None)` — `POST` — Moves or renames a page and updates its sort order within the parent.
- `get_pages_batch(pages_batch_request, project, wiki_identifier, version_descriptor=None)` — `POST` — Returns a pageable list of all wiki pages with their details (bulk/paginated retrieval).
- `get_page_data(project, wiki_identifier, page_id, page_views_for_days=None)` — `GET` — Returns page detail including **page view statistics** for the last N days (useful for documentation analytics).

### Attachments
*API version `7.1-preview.1`*
- `create_attachment(upload_stream, project, wiki_identifier, name, version_descriptor=None)` — `PUT` — Uploads a binary attachment (image, file) to the wiki and returns its URL.

> **Not in this client:** wiki security/permissions, page comments/discussions, and PR-based edits for code wikis — those go through `GitClient` against the backing repository.

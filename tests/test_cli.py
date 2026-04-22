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
    with patch("azure_sprint_stats.config.load_dotenv"):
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

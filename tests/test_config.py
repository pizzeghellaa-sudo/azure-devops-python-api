import os
import pytest
from unittest.mock import patch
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
    with patch("azure_sprint_stats.config.load_dotenv"):
        with pytest.raises(ValueError, match="AZURE_DEVOPS_PAT"):
            load_config()


def test_load_config_raises_when_org_url_missing(monkeypatch):
    monkeypatch.setenv("AZURE_DEVOPS_PAT", "test-pat")
    monkeypatch.delenv("AZURE_DEVOPS_ORG_URL", raising=False)
    with patch("azure_sprint_stats.config.load_dotenv"):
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
    with patch("azure_sprint_stats.config.load_dotenv"):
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
    monkeypatch.setenv("AZURE_DEVOPS_TEAM_MYPROJECT", "Custom Team")
    config = load_config()
    assert config.team_overrides.get("MYPROJECT") == "Custom Team"

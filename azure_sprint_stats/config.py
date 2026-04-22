import os
from dataclasses import dataclass, field
from typing import Dict, List

from dotenv import load_dotenv


class CaseInsensitiveDict(dict):
    """Dictionary that allows case-insensitive key access."""

    def get(self, key, default=None):
        """Get value using case-insensitive key lookup."""
        for k, v in self.items():
            if k.lower() == key.lower():
                return v
        return default

    def __getitem__(self, key):
        """Get value using case-insensitive key lookup."""
        for k, v in self.items():
            if k.lower() == key.lower():
                return v
        raise KeyError(key)


@dataclass
class Config:
    pat: str
    org_url: str
    projects: List[str] = field(default_factory=list)
    past_sprints: int = 0
    output_dir: str = "./output"
    formats: List[str] = field(default_factory=lambda: ["csv", "json", "xlsx"])
    team_overrides: Dict[str, str] = field(default_factory=CaseInsensitiveDict)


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

    team_overrides: CaseInsensitiveDict = CaseInsensitiveDict()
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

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

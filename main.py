"""Log Inference -- Root-cause analysis CLI.

Usage:
    python main.py --jira-id PROJ-1234
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import datetime, timezone

from src.analyzer import run
from src.api_client import post_fix_request
from src.config import Settings


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )


def main() -> None:
    _configure_logging()
    logger = logging.getLogger(__name__)

    parser = argparse.ArgumentParser(description="Analyse logs and identify root-cause system")
    parser.add_argument("--jira-id", required=True, help="JIRA ticket key (e.g. PROJ-1234)")
    args = parser.parse_args()

    try:
        logger.info("[Init] Loading environment configuration")
        settings = Settings.from_env()
    except Exception as exc:
        logger.error("Failed to load configuration: %s", exc)
        sys.exit(1)

    logger.info("[Run] Starting log analysis for JIRA ticket: %s", args.jira_id)
    result = run(args.jira_id, settings)

    # Write output file
    logger.info("[Output] Writing analysis JSON file")
    settings.output_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = settings.output_dir / f"analysis_{args.jira_id}_{timestamp}.json"
    output_path.write_text(json.dumps(result.model_dump(), indent=2), encoding="utf-8")

    # Also print to stdout
    print(json.dumps(result.model_dump(), indent=2))
    logger.info("Analysis written to %s", output_path)

    # Post result to fix-error service
    logger.info("[Post] Sending analysis result to fix-error service")
    api_response = post_fix_request(settings.fix_service_url, result.model_dump())
    logger.info("[Post] Service responded with status: %s", api_response.get("status"))
    print(json.dumps(api_response, indent=2))


if __name__ == "__main__":
    main()

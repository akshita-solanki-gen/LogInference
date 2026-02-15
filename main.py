"""
CLI entry point for the Log Analyzer.

Usage
-----
    # Run with default paths (Logs/, Context/, Prompt/)
    python main.py

    # Override input files
    python main.py \
        --full-logs  path/to/general.json \
        --error-logs path/to/error.json \
        --source-map path/to/source-category.json

    # Override the LLM model
    python main.py --model gpt-4o-mini
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from src.analyzer import run_analysis
from src.config import AppConfig, LLMConfig, PathConfig


def _configure_logging(verbose: bool) -> None:
    """Set up structured logging to stderr."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stderr,
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="log-analyzer",
        description="Analyse distributed-system logs and produce an incident report via LLM.",
    )

    # --- Input overrides -----------------------------------------------------
    parser.add_argument(
        "--full-logs",
        type=Path,
        default=None,
        help="Path to the full sequential log file (default: Logs/general.json)",
    )
    parser.add_argument(
        "--error-logs",
        type=Path,
        default=None,
        help="Path to the error-only log file (default: Logs/error.json)",
    )
    parser.add_argument(
        "--source-map",
        type=Path,
        default=None,
        help="Path to source-category-to-system mapping (default: Context/source-category.json)",
    )

    # --- Jira enrichment ------------------------------------------------------
    parser.add_argument(
        "--jira-id",
        type=str,
        default=None,
        metavar="PROJ-1234",
        help="Jira issue key whose title and description will be included as analysis context",
    )

    # --- LLM overrides -------------------------------------------------------
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="LLM model name override (e.g. gpt-4o, gpt-4o-mini)",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=None,
        help="LLM sampling temperature (default: 0.0 for deterministic output)",
    )

    # --- Output options ------------------------------------------------------
    parser.add_argument(
        "--print-json",
        action="store_true",
        default=False,
        help="Also print the JSON report to stdout (useful for piping)",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        default=False,
        help="Enable debug-level logging",
    )

    return parser


def _print_report_summary(report_data: dict) -> None:
    """Print a human-readable summary to stderr."""
    divider = "=" * 72
    print(f"\n{divider}", file=sys.stderr)
    print("  INCIDENT REPORT SUMMARY", file=sys.stderr)
    print(f"{divider}\n", file=sys.stderr)

    print(f"  Root-cause system    : {report_data.get('root_cause_system', 'N/A')}", file=sys.stderr)
    print(f"  Source category      : {report_data.get('root_cause_source_category', 'N/A')}", file=sys.stderr)
    print(f"  Root-cause event idx : {report_data.get('root_cause_event_index', 'N/A')}", file=sys.stderr)
    print(f"  Confidence           : {report_data.get('confidence', 'N/A')}", file=sys.stderr)
    print(f"  Owner team           : {report_data.get('recommended_owner_team', 'N/A')}", file=sys.stderr)
    print(file=sys.stderr)
    print(f"  Summary  : {report_data.get('incident_summary', 'N/A')}", file=sys.stderr)
    print(f"  Impact   : {report_data.get('user_impact', 'N/A')}", file=sys.stderr)
    print(f"  Fix hint : {report_data.get('fix_direction', 'N/A')}", file=sys.stderr)
    print(file=sys.stderr)

    secondaries = report_data.get("secondary_candidate_systems", [])
    if secondaries:
        print("  Secondary candidates:", file=sys.stderr)
        for s in secondaries:
            print(f"    - {s['system']} ({s['source_category']}) "
                  f"confidence={s['confidence']}  {s['reason']}", file=sys.stderr)
        print(file=sys.stderr)

    print(f"  Reasoning: {report_data.get('reasoning', 'N/A')}", file=sys.stderr)
    print(f"\n{divider}\n", file=sys.stderr)


def main() -> None:
    parser = _build_parser()
    args = parser.parse_args()

    _configure_logging(args.verbose)

    # --- Build config with optional CLI overrides ----------------------------
    path_cfg = PathConfig()
    llm_kwargs: dict = {}
    if args.model:
        llm_kwargs["model"] = args.model
    if args.temperature is not None:
        llm_kwargs["temperature"] = args.temperature
    llm_cfg = LLMConfig(**llm_kwargs) if llm_kwargs else LLMConfig()
    cfg = AppConfig(paths=path_cfg, llm=llm_cfg)

    # --- Run -----------------------------------------------------------------
    try:
        report = run_analysis(
            cfg,
            full_logs_path=args.full_logs,
            error_logs_path=args.error_logs,
            source_category_path=args.source_map,
            jira_issue_key=args.jira_id,
        )
    except FileNotFoundError as exc:
        logging.error("Missing input file: %s", exc)
        sys.exit(1)
    except RuntimeError as exc:
        logging.error("Analysis failed: %s", exc)
        sys.exit(2)

    # --- Output --------------------------------------------------------------
    report_data = report.model_dump(mode="json")
    _print_report_summary(report_data)

    if args.print_json:
        print(json.dumps(report_data, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

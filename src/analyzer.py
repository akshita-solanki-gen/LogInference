"""
Analyzer orchestrator – the single entry point that ties every module together.

    load logs  →  build prompt  →  call LLM  →  validate & persist report
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from src.config import AppConfig
from src.llm_client import analyse
from src.loader import load_logs
from src.models import IncidentReport
from src.prompt_builder import build_prompt

logger = logging.getLogger(__name__)


def run_analysis(
    cfg: AppConfig,
    *,
    full_logs_path: Path | None = None,
    error_logs_path: Path | None = None,
    source_category_path: Path | None = None,
) -> IncidentReport:
    """
    Execute the full analysis pipeline.

    Parameters
    ----------
    cfg:
        Application configuration (paths, LLM settings).
    full_logs_path:
        Override path for the full log file.
    error_logs_path:
        Override path for the error-only log file.
    source_category_path:
        Override path for the source-category mapping file.

    Returns
    -------
    IncidentReport
        The structured incident report produced by the LLM.
    """
    # 1. Resolve paths (CLI overrides > defaults)
    full_path = full_logs_path or cfg.paths.default_full_logs
    error_path = error_logs_path or cfg.paths.default_error_logs
    sc_path = source_category_path or cfg.paths.default_source_category_map

    logger.info("=== Log Analyzer — starting analysis ===")
    logger.info("Full logs  : %s", full_path)
    logger.info("Error logs : %s", error_path)
    logger.info("SC mapping : %s", sc_path)

    # 2. Load & validate
    payload = load_logs(full_path, error_path, sc_path)

    # 3. Build the prompt
    prompt = build_prompt(cfg.paths.prompt_template, payload)

    # 4. Call the LLM
    report = analyse(prompt, cfg.llm)

    # 5. Persist output
    _save_report(report, cfg.paths.output_dir)

    return report


def _save_report(report: IncidentReport, output_dir: Path) -> Path:
    """Write the report to a timestamped JSON file and return its path."""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    filename = f"incident_report_{timestamp}.json"
    out_path = output_dir / filename

    out_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger.info("Report saved to %s", out_path)
    return out_path

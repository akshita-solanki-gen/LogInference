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
from src.jira_client import JiraConfig, fetch_jira_issue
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
    jira_issue_key: str | None = None,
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
    jira_issue_key:
        Optional Jira issue key (e.g. ``"PROJ-1234"``).  When provided
        the ticket title and description are fetched and sent to the LLM
        as additional context.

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

    # 3. Optionally enrich with Jira context
    if jira_issue_key:
        payload = _attach_jira_context(payload, jira_issue_key, cfg)

    # 4. Build the prompt
    prompt = build_prompt(cfg.paths.prompt_template, payload)

    # 5. Call the LLM
    report = analyse(prompt, cfg.llm)

    # 6. Persist output
    _save_report(report, cfg.paths.output_dir)

    return report


def _attach_jira_context(payload, jira_issue_key: str, cfg: AppConfig):
    """Fetch Jira issue details and attach them to the payload."""
    from src.models import LogPayload

    if not cfg.jira.is_configured:
        logger.warning(
            "Jira issue key %s was provided but JIRA_BASE_URL / "
            "JIRA_API_TOKEN are not configured — skipping Jira enrichment.",
            jira_issue_key,
        )
        return payload

    jira_cfg = JiraConfig(
        base_url=cfg.jira.base_url,
        email=cfg.jira.email,
        api_token=cfg.jira.api_token,
        timeout_seconds=cfg.jira.timeout_seconds,
        ca_bundle=cfg.jira.ca_bundle,
        verify_ssl=cfg.jira.verify_ssl,
    )

    try:
        jira_context = fetch_jira_issue(jira_issue_key, jira_cfg)
    except RuntimeError:
        logger.exception(
            "Failed to fetch Jira issue %s — continuing without Jira context.",
            jira_issue_key,
        )
        return payload

    logger.info("Jira context attached for %s", jira_issue_key)

    return LogPayload(
        full_log_sequence=payload.full_log_sequence,
        error_log_sequence=payload.error_log_sequence,
        source_category_to_system=payload.source_category_to_system,
        jira_context=jira_context,
    )


def _save_report(report: IncidentReport, output_dir: Path) -> Path:
    """Write the report to a timestamped JSON file and markdown summary, return JSON path."""
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    
    # Save JSON report
    json_filename = f"incident_report_{timestamp}.json"
    json_path = output_dir / json_filename
    json_path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    logger.info("Report saved to %s", json_path)
    
    # Save Markdown summary
    md_filename = f"incident_report_{timestamp}.md"
    md_path = output_dir / md_filename
    md_content = _generate_markdown_summary(report)
    md_path.write_text(md_content, encoding="utf-8")
    logger.info("Summary saved to %s", md_path)
    
    return json_path


def _generate_markdown_summary(report: IncidentReport) -> str:
    """Generate a formatted markdown summary from the incident report."""
    lines = [
        "# Incident Report Summary",
        "",
        "## Overview",
        "",
        f"**Root Cause System:** {report.root_cause_system}",
        f"**Source Category:** {report.root_cause_source_category}",
        f"**Root Cause Event Index:** {report.root_cause_event_index}",
        f"**Confidence:** {report.confidence}",
        f"**Recommended Owner Team:** {report.recommended_owner_team}",
        "",
        "## Incident Details",
        "",
        f"**Summary:** {report.incident_summary}",
        "",
        f"**User Impact:** {report.user_impact}",
        "",
        f"**Fix Direction:** {report.fix_direction}",
        "",
        "## Root Cause Log Excerpt",
        "",
        f"```",
        f"{report.root_cause_log_excerpt}",
        f"```",
        "",
    ]
    
    # Add secondary candidates if any
    if report.secondary_candidate_systems:
        lines.extend([
            "## Secondary Candidate Systems",
            "",
        ])
        for candidate in report.secondary_candidate_systems:
            lines.extend([
                f"### {candidate.system}",
                f"- **Source Category:** {candidate.source_category}",
                f"- **Confidence:** {candidate.confidence}",
                f"- **Reason:** {candidate.reason}",
                "",
            ])
    
    # Add timeline
    lines.extend([
        "## Timeline",
        "",
    ])
    for event in report.timeline:
        lines.append(
            f"**[{event.index}]** `{event.timestamp}` - **{event.system}** ({event.source_category}) "
            f"- {event.level} - *{event.role}*"
        )
        lines.append(f"  - {event.note}")
        lines.append("")
    
    # Add reasoning
    lines.extend([
        "## Reasoning",
        "",
        report.reasoning,
        "",
    ])
    
    return "\n".join(lines)

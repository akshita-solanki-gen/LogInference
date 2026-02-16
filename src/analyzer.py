from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta, timezone

from src.config import Settings
from src.jira_client import extract_account_id, fetch_jira_context
from src.llm_client import call_llm
from src.loader import (
    extract_correlations,
    extract_error_logs,
    fetch_logs_from_server,
    load_source_mapping,
)
from src.models import AnalysisResult, LogRequest
from src.prompt_builder import build_system_prompt, build_user_prompt

logger = logging.getLogger(__name__)


def _compute_log_timestamps(created: str | None) -> tuple[str, str]:
    """Derive timestamp_start (-1 day) and timestamp_end (+1 day) from the JIRA created date.

    Returns ISO 8601 UTC strings. Falls back to empty strings if parsing fails.
    """
    if not created:
        logger.warning("No JIRA created date available; timestamps will be empty")
        return "", ""

    try:
        # JIRA returns dates like "2026-02-13T10:30:45.000+0000"
        cleaned = created.replace("+0000", "+00:00").replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned).astimezone(timezone.utc)
        start = (dt - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        end = (dt + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        logger.info("JIRA created: %s -> log window: %s to %s", created, start, end)
        return start, end
    except (ValueError, TypeError) as exc:
        logger.warning("Failed to parse JIRA created date '%s': %s", created, exc)
        return "", ""


def _parse_llm_response(raw: str) -> AnalysisResult:
    """Extract the JSON object from the LLM response.

    Handles both clean JSON and responses wrapped in markdown code fences.
    """
    text = raw.strip()

    # Strip markdown code fences if present
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
    if fence_match:
        text = fence_match.group(1).strip()

    data = json.loads(text)
    return AnalysisResult(**data)


def run(
    jira_id: str,
    settings: Settings | None = None,
) -> AnalysisResult:
    """Execute the full log-analysis pipeline.

    1. Fetch JIRA ticket context, extract account ID and derive log timestamps
    2. Fetch logs from the log server using account ID and query params
    3. Load source-category mapping
    4. Build prompts
    5. Call LLM
    6. Parse and return structured result
    """
    if settings is None:
        settings = Settings.from_env()

    # 1 -- Fetch JIRA context first to extract account ID and timestamps
    logger.info("[Step 1/6] Fetching JIRA context for %s", jira_id)
    jira_context = fetch_jira_context(jira_id, settings)

    account_id = extract_account_id(jira_context.description)
    if account_id:
        logger.info("Extracted account_id from JIRA description: %s", account_id)
    else:
        logger.warning("No account_id found in JIRA description; using empty value")
        account_id = ""

    timestamp_start, timestamp_end = _compute_log_timestamps(jira_context.created)

    # 2 -- Fetch logs from server with account ID and query params
    log_request = LogRequest(
        account_id=account_id,
        timestamp_start=timestamp_start,
        timestamp_end=timestamp_end,
        teams=[],
    )
    logger.info("[Step 2/6] Fetching logs from server at %s", settings.log_server_url)
    raw_payload = fetch_logs_from_server(settings.log_server_url, log_request)
    error_logs = extract_error_logs(raw_payload)
    correlations_found = extract_correlations(raw_payload)

    logger.info("Extracted %d error log entries, correlations: %s",
                len(error_logs), list(correlations_found.keys()))

    # 3 -- Load source mapping
    logger.info("[Step 3/6] Loading source-category mapping")
    source_mapping = load_source_mapping(settings.source_mapping_path)

    # 4 -- Build prompts
    logger.info("[Step 4/6] Building analysis prompts")
    system_prompt = build_system_prompt(settings.system_prompt_path)
    user_prompt = build_user_prompt(
        error_logs, correlations_found, source_mapping, jira_context,
    )

    # 5 -- Call LLM
    logger.info("[Step 5/6] Sending analysis request to LLM")
    raw_response = call_llm(system_prompt, user_prompt, settings)

    # 6 -- Parse response
    logger.info("[Step 6/6] Parsing LLM response")
    result = _parse_llm_response(raw_response)

    logger.info("Analysis complete. Root cause attributed to repository: %s", result.repository)
    return result

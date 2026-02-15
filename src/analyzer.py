from __future__ import annotations

import json
import logging
import re

from src.config import Settings
from src.jira_client import fetch_jira_context
from src.llm_client import call_llm
from src.loader import load_error_logs, load_general_logs, load_source_mapping
from src.models import AnalysisResult
from src.prompt_builder import build_system_prompt, build_user_prompt

logger = logging.getLogger(__name__)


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


def run(jira_id: str, settings: Settings | None = None) -> AnalysisResult:
    """Execute the full log-analysis pipeline.

    1. Load logs and source-category mapping
    2. Fetch JIRA ticket context
    3. Build prompts
    4. Call LLM
    5. Parse and return structured result
    """
    if settings is None:
        settings = Settings.from_env()

    # 1 -- Load data
    logger.info("[Step 1/5] Loading logs and source-category mapping")
    general_logs = load_general_logs(settings.general_logs_path)
    error_logs = load_error_logs(settings.error_logs_path)
    source_mapping = load_source_mapping(settings.source_mapping_path)

    logger.info("Loaded %d general log entries, %d error log entries",
                len(general_logs), len(error_logs))

    # 2 -- Fetch JIRA context
    logger.info("[Step 2/5] Fetching JIRA context for %s", jira_id)
    jira_context = fetch_jira_context(jira_id, settings)

    # 3 -- Build prompts
    logger.info("[Step 3/5] Building analysis prompts")
    system_prompt = build_system_prompt(settings.system_prompt_path)
    user_prompt = build_user_prompt(
        general_logs, error_logs, source_mapping, jira_context,
    )

    # 4 -- Call LLM
    logger.info("[Step 4/5] Sending analysis request to LLM")
    raw_response = call_llm(system_prompt, user_prompt, settings)

    # 5 -- Parse response
    logger.info("[Step 5/5] Parsing LLM response")
    result = _parse_llm_response(raw_response)

    logger.info("Analysis complete. Root cause attributed to repository: %s", result.repository)
    return result

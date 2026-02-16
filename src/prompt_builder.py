from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from src.models import JiraContext, LogEntry


def build_system_prompt(prompt_path: Path) -> str:
    """Load the system prompt from the external markdown file."""
    return prompt_path.read_text(encoding="utf-8")


def build_user_prompt(
    error_logs: list[LogEntry],
    correlations_found: dict[str, Any],
    source_mapping: dict[str, str],
    jira_context: JiraContext,
) -> str:
    """Assemble the user message that carries all analysis inputs."""

    error_dicts = [entry.model_dump() for entry in error_logs]

    sections = [
        "## JIRA Ticket",
        json.dumps(jira_context.model_dump(), indent=2),
        "",
        "## Source-Category-to-System Mapping",
        json.dumps(source_mapping, indent=2),
        "",
        "## Error Log Sequence (ERROR-level only)",
        json.dumps(error_dicts, indent=2),
        "",
        "## Correlations Found",
        json.dumps(correlations_found, indent=2),
    ]

    return "\n".join(sections)

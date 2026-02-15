from __future__ import annotations

import json
from pathlib import Path

from src.models import JiraContext, LogEntry


def build_system_prompt(prompt_path: Path) -> str:
    """Load the system prompt from the external markdown file."""
    return prompt_path.read_text(encoding="utf-8")


def build_user_prompt(
    general_logs: list[LogEntry],
    error_logs: list[LogEntry],
    source_mapping: dict[str, str],
    jira_context: JiraContext,
) -> str:
    """Assemble the user message that carries all analysis inputs."""

    general_dicts = [entry.model_dump() for entry in general_logs]
    error_dicts = [entry.model_dump() for entry in error_logs]

    sections = [
        "## JIRA Ticket",
        json.dumps(jira_context.model_dump(), indent=2),
        "",
        "## Source-Category-to-System Mapping",
        json.dumps(source_mapping, indent=2),
        "",
        "## Error Log Sequence (ERROR-level only, chronological)",
        json.dumps(error_dicts, indent=2),
        "",
        "## Full Log Sequence (all levels, chronological)",
        json.dumps(general_dicts, indent=2),
    ]

    return "\n".join(sections)

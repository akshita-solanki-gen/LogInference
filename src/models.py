from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    """Single structured log line from either the full or error-only sequence."""

    index: int
    timestamp: str
    level: str
    source_category: str
    message: str
    trace_id: str
    span_id: str
    extras: dict[str, Any] = Field(default_factory=dict)


class JiraContext(BaseModel):
    """Relevant fields pulled from a JIRA ticket."""

    key: str
    summary: str
    description: str | None = None
    priority: str | None = None
    status: str | None = None
    labels: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    """Output produced by the log analyser -- input for the downstream fix agent."""

    error_message: str
    repository: str
    file_context: str | None = None
    create_pr: bool = True

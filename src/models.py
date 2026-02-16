from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    """Single structured log line from the unified log payload."""

    message: str
    level: str
    timestamp: str
    team: str
    correlations: dict[str, str] = Field(default_factory=dict)


class JiraContext(BaseModel):
    """Relevant fields pulled from a JIRA ticket."""

    key: str
    summary: str
    description: str | None = None
    priority: str | None = None
    status: str | None = None
    created: str | None = None
    labels: list[str] = Field(default_factory=list)


class LogRequest(BaseModel):
    """Parameters sent to the log server when fetching logs."""

    account_id: str
    timestamp_start: str
    timestamp_end: str
    teams: list[str] = Field(default_factory=list)


class AnalysisResult(BaseModel):
    """Output produced by the log analyser -- input for the downstream fix agent."""

    error_message: str
    repository: str
    final_error_log: str | None = None
    file_context: str | None = None
    create_pr: bool = True

"""
Pydantic models for the log analyzer.

Defines strict schemas for log entries, the combined input payload
sent to the LLM, and the structured incident report returned by the LLM.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Input models
# ---------------------------------------------------------------------------

class LogEntry(BaseModel):
    """A single log line from either the full or error-only stream."""

    index: int
    timestamp: str
    level: str
    source_category: str
    message: str
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    extras: dict[str, Any] = Field(default_factory=dict)


class LogPayload(BaseModel):
    """The complete input bundle sent to the LLM prompt."""

    full_log_sequence: list[LogEntry]
    error_log_sequence: list[LogEntry]
    source_category_to_system: dict[str, str]


# ---------------------------------------------------------------------------
# Output models  (mirrors the JSON schema in prompt.md)
# ---------------------------------------------------------------------------

class SecondaryCandidate(BaseModel):
    """A secondary root-cause candidate returned by the LLM."""

    system: str
    source_category: str
    reason: str
    confidence: float = Field(ge=0.0, le=1.0)


class TimelineEvent(BaseModel):
    """One entry in the incident timeline."""

    index: int
    timestamp: str
    source_category: str
    system: str
    level: str
    role: str  # root_cause | propagation | noise
    note: str


class IncidentReport(BaseModel):
    """Structured incident report produced by the LLM analysis."""

    root_cause_system: Optional[str] = None
    root_cause_source_category: Optional[str] = None
    root_cause_event_index: Optional[int] = None
    root_cause_log_excerpt: Optional[str] = None
    secondary_candidate_systems: list[SecondaryCandidate] = Field(default_factory=list)
    incident_summary: str
    user_impact: str
    timeline: list[TimelineEvent] = Field(default_factory=list)
    recommended_owner_team: Optional[str] = None
    fix_direction: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str

"""
Centralised configuration for the log analyzer.

All tunables live here — loaded from environment variables with sensible
defaults so the tool works out of the box for local development.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# Load .env file from project root if present
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / ".env")


def _project_root() -> Path:
    """Return the repository root (parent of ``src/``)."""
    return Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class PathConfig:
    """File-system paths used by the analyzer."""

    project_root: Path = field(default_factory=_project_root)

    @property
    def prompt_template(self) -> Path:
        return self.project_root / "Prompt" / "prompt.md"

    @property
    def default_full_logs(self) -> Path:
        return self.project_root / "Logs" / "general.json"

    @property
    def default_error_logs(self) -> Path:
        return self.project_root / "Logs" / "error.json"

    @property
    def default_source_category_map(self) -> Path:
        return self.project_root / "Context" / "source-category.json"

    @property
    def output_dir(self) -> Path:
        return self.project_root / "Output"


@dataclass(frozen=True)
class LLMConfig:
    """Settings for the LLM provider (OpenAI-compatible API)."""

    api_key: str = field(
        default_factory=lambda: os.environ.get("LLM_API_KEY", "")
    )
    model: str = field(
        default_factory=lambda: os.environ.get("LLM_MODEL", "gpt-4o")
    )
    base_url: str | None = field(
        default_factory=lambda: os.environ.get("LLM_BASE_URL") or None
    )
    temperature: float = field(
        default_factory=lambda: float(os.environ.get("LLM_TEMPERATURE", "0.0"))
    )
    max_tokens: int = field(
        default_factory=lambda: int(os.environ.get("LLM_MAX_TOKENS", "4096"))
    )
    timeout_seconds: int = field(
        default_factory=lambda: int(os.environ.get("LLM_TIMEOUT_SECONDS", "120"))
    )


@dataclass(frozen=True)
class JiraEnvConfig:
    """Jira connection settings read from environment variables.

    Environment variables
    ---------------------
    JIRA_BASE_URL : str
        Base URL of your Jira instance (e.g. ``https://yourorg.atlassian.net``).
    JIRA_EMAIL : str, optional
        Account email — required for **Jira Cloud** basic-auth.
    JIRA_API_TOKEN : str
        API token (Cloud) or Personal Access Token (Server/DC).
    JIRA_TIMEOUT_SECONDS : int, optional
        HTTP request timeout (default ``30``).
    """

    base_url: str = field(
        default_factory=lambda: os.environ.get("JIRA_BASE_URL", "")
    )
    email: str | None = field(
        default_factory=lambda: os.environ.get("JIRA_EMAIL") or None
    )
    api_token: str | None = field(
        default_factory=lambda: os.environ.get("JIRA_API_TOKEN") or None
    )
    timeout_seconds: int = field(
        default_factory=lambda: int(os.environ.get("JIRA_TIMEOUT_SECONDS", "30"))
    )
    ca_bundle: str | None = field(
        default_factory=lambda: os.environ.get("JIRA_CA_BUNDLE") or None
    )
    verify_ssl: bool = field(
        default_factory=lambda: os.environ.get("JIRA_VERIFY_SSL", "true").lower()
        not in ("false", "0", "no")
    )

    @property
    def is_configured(self) -> bool:
        """Return ``True`` if minimum credentials are present."""
        return bool(self.base_url and self.api_token)


@dataclass(frozen=True)
class AppConfig:
    """Top-level application configuration."""

    paths: PathConfig = field(default_factory=PathConfig)
    llm: LLMConfig = field(default_factory=LLMConfig)
    jira: JiraEnvConfig = field(default_factory=JiraEnvConfig)

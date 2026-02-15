"""
Jira REST API client – fetches issue details (title, description) for a given key.

Supports:
- **Jira Cloud**: authenticate with email + API token.
- **Jira Server / Data Center**: authenticate with a Personal Access Token (PAT).

All credentials are read from ``JiraConfig`` (populated via environment variables).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import requests

from src.models import JiraContext

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class JiraConfig:
    """Connection settings for a Jira instance."""

    base_url: str          # e.g. "https://yourorg.atlassian.net"
    email: str | None       # Jira Cloud only
    api_token: str | None   # Jira Cloud: API token; Server/DC: PAT
    timeout_seconds: int = 30
    ca_bundle: str | None = None   # path to a custom CA bundle (.pem/.crt)
    verify_ssl: bool = True        # set False to skip SSL verification entirely

    @property
    def is_cloud(self) -> bool:
        """Heuristic: Cloud instances use ``atlassian.net``."""
        return "atlassian.net" in self.base_url

    @property
    def _auth(self) -> tuple[str, str] | None:
        """Return basic-auth tuple for Jira Cloud, or ``None`` for PAT auth."""
        if self.email and self.api_token:
            return (self.email, self.api_token)
        return None

    @property
    def _headers(self) -> dict[str, str]:
        """Build request headers (including Bearer token for Server/DC)."""
        headers = {"Accept": "application/json"}
        if not self._auth and self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token}"
        return headers

    @property
    def _verify(self) -> bool | str:
        """Return the ``verify`` kwarg for ``requests.get()``.

        - Custom CA bundle path if ``ca_bundle`` is set.
        - ``False`` if ``verify_ssl`` is disabled.
        - ``True`` (system default) otherwise.
        """
        if not self.verify_ssl:
            return False
        if self.ca_bundle:
            return self.ca_bundle
        return True


def fetch_jira_issue(issue_key: str, cfg: JiraConfig) -> JiraContext:
    """
    Fetch a Jira issue and return its key fields as a ``JiraContext``.

    Parameters
    ----------
    issue_key:
        The Jira issue key, e.g. ``"PROJ-1234"``.
    cfg:
        Jira connection settings.

    Raises
    ------
    RuntimeError
        If the Jira API call fails or returns an unexpected response.
    """
    url = f"{cfg.base_url.rstrip('/')}/rest/api/2/issue/{issue_key}"
    params = {"fields": "summary,description,status,priority,issuetype,labels"}

    logger.info("Fetching Jira issue %s from %s", issue_key, cfg.base_url)

    if cfg._verify is False:
        logger.warning("SSL verification is disabled for Jira — NOT recommended for production.")
        import urllib3
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

    try:
        response = requests.get(
            url,
            params=params,
            auth=cfg._auth,
            headers=cfg._headers,
            timeout=cfg.timeout_seconds,
            verify=cfg._verify,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise RuntimeError(
            f"Failed to fetch Jira issue {issue_key}: {exc}"
        ) from exc

    data = response.json()
    fields = data.get("fields", {})

    context = JiraContext(
        issue_key=issue_key,
        title=fields.get("summary") or "",
        description=fields.get("description") or "",
        status=_nested(fields, "status", "name"),
        priority=_nested(fields, "priority", "name"),
        issue_type=_nested(fields, "issuetype", "name"),
        labels=fields.get("labels") or [],
    )

    logger.info(
        "Fetched Jira context for %s — title: %s",
        issue_key,
        context.title[:80],
    )
    return context


def _nested(data: dict, outer: str, inner: str) -> str | None:
    """Safely extract ``data[outer][inner]`` returning ``None`` on miss."""
    obj = data.get(outer)
    if isinstance(obj, dict):
        return obj.get(inner)
    return None

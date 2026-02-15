from __future__ import annotations

import logging

import requests

from src.config import Settings
from src.models import JiraContext

logger = logging.getLogger(__name__)


def fetch_jira_context(jira_id: str, settings: Settings) -> JiraContext:
    """Fetch relevant fields from a JIRA ticket via the REST API.

    Falls back to a minimal JiraContext with just the key when the
    request fails so the pipeline can still proceed with log-only analysis.
    """
    url = f"{settings.jira_base_url.rstrip('/')}/rest/api/2/issue/{jira_id}"
    headers = {
        "Authorization": f"Bearer {settings.jira_api_token}",
        "Accept": "application/json",
    }

    try:
        resp = requests.get(
            url,
            headers=headers,
            verify=settings.jira_verify_ssl,
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()
        fields = data.get("fields", {})

        return JiraContext(
            key=data.get("key", jira_id),
            summary=fields.get("summary", ""),
            description=fields.get("description"),
            priority=fields.get("priority", {}).get("name") if fields.get("priority") else None,
            status=fields.get("status", {}).get("name") if fields.get("status") else None,
            labels=fields.get("labels", []),
        )
    except requests.RequestException as exc:
        logger.warning("Failed to fetch JIRA ticket %s: %s. Continuing with log-only analysis.", jira_id, exc)
        return JiraContext(key=jira_id, summary="(unavailable)")

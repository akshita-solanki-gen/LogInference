from __future__ import annotations

import logging
import re

import requests

from src.config import Settings
from src.models import AnalysisResult, JiraContext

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
            created=fields.get("created"),
            labels=fields.get("labels", []),
        )
    except requests.RequestException as exc:
        logger.warning("Failed to fetch JIRA ticket %s: %s. Continuing with log-only analysis.", jira_id, exc)
        return JiraContext(key=jira_id, summary="(unavailable)")


def extract_account_id(description: str | None) -> str | None:
    """Extract an account ID from the JIRA ticket description.

    The account ID is a long numeric string that may start with a minus sign.
    Looks for patterns like 'account id = -12345' or 'account_id: -12345'.
    """
    if not description:
        return None

    match = re.search(
        r"account[\s_-]*id\s*[=:]\s*(-?\d+)",
        description,
        re.IGNORECASE,
    )
    if match:
        return match.group(1)

    logger.warning("No account ID found in JIRA description")
    return None


def _build_comment_body(result: AnalysisResult) -> str:
    """Format the analysis result into a readable JIRA comment."""
    lines = [
        "*Log Inference Analysis Result*",
        "",
        f"*Root-cause repository:* {{{{monospace}}}}{result.repository}{{{{monospace}}}}",
        "",
        f"*Error summary:*",
        f"{{quote}}{result.error_message}{{quote}}",
    ]

    if result.final_error_log:
        lines += [
            "",
            "*Final error log:*",
            f"{{noformat}}{result.final_error_log}{{noformat}}",
        ]

    return "\n".join(lines)


def add_jira_comment(
    jira_id: str,
    result: AnalysisResult,
    settings: Settings,
    *,
    timeout: int = 30,
) -> bool:
    """Post the inference result as a comment on the JIRA ticket.

    Returns True on success, False otherwise. Failures are logged but
    do not halt the pipeline.
    """
    url = f"{settings.jira_base_url.rstrip('/')}/rest/api/2/issue/{jira_id}/comment"
    headers = {
        "Authorization": f"Bearer {settings.jira_api_token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    body = {"body": _build_comment_body(result)}

    try:
        resp = requests.post(
            url,
            json=body,
            headers=headers,
            verify=settings.jira_verify_ssl,
            timeout=timeout,
        )
        resp.raise_for_status()
        logger.info("Comment added to %s (comment id: %s)", jira_id, resp.json().get("id"))
        return True
    except requests.RequestException as exc:
        logger.warning("Failed to add comment to %s: %s", jira_id, exc)
        return False


def add_pr_url_comment(
    jira_id: str,
    pr_url: str,
    settings: Settings,
    *,
    timeout: int = 30,
) -> bool:
    """Post the PR URL as a comment on the JIRA ticket.

    Returns True on success, False otherwise.
    """
    url = f"{settings.jira_base_url.rstrip('/')}/rest/api/2/issue/{jira_id}/comment"
    headers = {
        "Authorization": f"Bearer {settings.jira_api_token}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    comment_body = (
        "*Fix PR Raised*\n"
        "\n"
        f"A pull request has been created to address this issue:\n"
        f"[{pr_url}|{pr_url}]"
    )
    body = {"body": comment_body}

    try:
        resp = requests.post(
            url,
            json=body,
            headers=headers,
            verify=settings.jira_verify_ssl,
            timeout=timeout,
        )
        resp.raise_for_status()
        logger.info("PR URL comment added to %s (comment id: %s)", jira_id, resp.json().get("id"))
        return True
    except requests.RequestException as exc:
        logger.warning("Failed to add PR URL comment to %s: %s", jira_id, exc)
        return False

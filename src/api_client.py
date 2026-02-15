"""Thin HTTP client for posting analysis results to the fix-error service."""
from __future__ import annotations

import logging
from typing import Any

import requests

logger = logging.getLogger(__name__)


def post_fix_request(
    service_url: str,
    payload: dict[str, Any],
    *,
    timeout: int = 30,
) -> dict[str, Any]:
    """POST *payload* to the fix-error endpoint and return the response JSON.

    Returns a dict with at least ``status`` (``"success"`` | ``"fail"``)
    and the full response body.
    """
    url = f"{service_url.rstrip('/')}/api/fix-error"
    logger.info("[API] Posting analysis result to %s", url)

    try:
        resp = requests.post(url, json=payload, timeout=timeout)
        resp.raise_for_status()
        data: dict[str, Any] = resp.json()
        logger.info("[API] Response status: %s", data.get("status"))
        return data
    except requests.RequestException as exc:
        logger.error("[API] Request failed: %s", exc)
        return {"status": "fail", "message": str(exc)}

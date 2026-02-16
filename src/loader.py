from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import requests

from src.models import LogEntry, LogRequest

logger = logging.getLogger(__name__)


def fetch_logs_from_server(
    log_server_url: str,
    log_request: LogRequest,
    *,
    timeout: int = 30,
) -> dict[str, Any]:
    """Fetch the raw log payload from the log server.

    Sends the log query parameters (account_id, timestamps, teams) as
    a POST body and returns the full JSON response containing ``logs``
    and ``correlations_found``.
    """
    url = f"{log_server_url.rstrip('/')}/api/logs"
    logger.info("[Loader] Fetching logs from %s for account_id=%s", url, log_request.account_id)
    resp = requests.post(url, json=log_request.model_dump(), timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def extract_error_logs(raw_payload: dict[str, Any]) -> list[LogEntry]:
    """Filter only ERROR-level entries from the raw log payload."""
    all_logs = raw_payload.get("logs", [])
    return [
        LogEntry(**entry)
        for entry in all_logs
        if entry.get("level", "").upper() == "ERROR"
    ]


def extract_correlations(raw_payload: dict[str, Any]) -> dict[str, list[str]]:
    """Extract the ``correlations_found`` mapping from the log payload."""
    return raw_payload.get("correlations_found", {})


def load_source_mapping(path: Path) -> dict[str, str]:
    """Load source_category -> system name mapping.

    Returns e.g. {"inventory-db": "Inventory Database", ...}
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw["source_category_to_system"]

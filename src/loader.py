from __future__ import annotations

import json
from pathlib import Path

from src.models import LogEntry


def load_general_logs(path: Path) -> list[LogEntry]:
    """Load the full sequential log file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [LogEntry(**entry) for entry in raw["full_log_sequence"]]


def load_error_logs(path: Path) -> list[LogEntry]:
    """Load the error-only sequential log file."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [LogEntry(**entry) for entry in raw["error_log_sequence"]]


def load_source_mapping(path: Path) -> dict[str, str]:
    """Load source_category -> system name mapping.

    Returns e.g. {"inventory-db": "Inventory Database", ...}
    """
    raw = json.loads(path.read_text(encoding="utf-8"))
    return raw["source_category_to_system"]

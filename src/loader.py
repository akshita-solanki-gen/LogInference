"""
Log loader – reads, validates, and structures the input data.

Handles reading from JSON files and converting raw dicts into typed
Pydantic models with basic sanity checks.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from src.models import LogEntry, LogPayload

logger = logging.getLogger(__name__)


def _read_json(path: Path) -> dict | list:
    """Read and parse a JSON file, raising a clear error on failure."""
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _parse_log_entries(raw_entries: list[dict], label: str) -> list[LogEntry]:
    """Convert a list of raw dicts into validated ``LogEntry`` objects."""
    entries: list[LogEntry] = []
    for idx, raw in enumerate(raw_entries):
        try:
            entries.append(LogEntry.model_validate(raw))
        except Exception as exc:
            logger.warning("Skipping malformed %s entry at position %d: %s", label, idx, exc)
    return entries


def _validate_ordering(entries: list[LogEntry], label: str) -> None:
    """Warn if indices are not strictly increasing (contract from the prompt)."""
    for prev, curr in zip(entries, entries[1:]):
        if curr.index <= prev.index:
            logger.warning(
                "%s: index %d is not strictly after %d — ordering contract may be broken",
                label, curr.index, prev.index,
            )


def load_logs(
    full_logs_path: Path,
    error_logs_path: Path,
    source_category_path: Path,
) -> LogPayload:
    """
    Load the three input files and return a single validated ``LogPayload``.

    Parameters
    ----------
    full_logs_path:
        Path to the full sequential log file (``general.json``).
    error_logs_path:
        Path to the error-only log file (``error.json``).
    source_category_path:
        Path to the source-category-to-system mapping (``source-category.json``).

    Returns
    -------
    LogPayload
        A fully validated payload ready to be injected into the prompt.
    """
    # --- Full logs -----------------------------------------------------------
    full_raw = _read_json(full_logs_path)
    full_entries_raw = full_raw.get("full_log_sequence") if isinstance(full_raw, dict) else full_raw
    if not full_entries_raw:
        raise ValueError(f"No 'full_log_sequence' found in {full_logs_path}")
    full_entries = _parse_log_entries(full_entries_raw, "full_log_sequence")
    _validate_ordering(full_entries, "full_log_sequence")

    # --- Error logs ----------------------------------------------------------
    error_raw = _read_json(error_logs_path)
    error_entries_raw = error_raw.get("error_log_sequence") if isinstance(error_raw, dict) else error_raw
    if not error_entries_raw:
        raise ValueError(f"No 'error_log_sequence' found in {error_logs_path}")
    error_entries = _parse_log_entries(error_entries_raw, "error_log_sequence")
    _validate_ordering(error_entries, "error_log_sequence")

    # --- Source-category mapping ---------------------------------------------
    sc_raw = _read_json(source_category_path)
    sc_map: dict[str, str] = sc_raw.get("source_category_to_system", sc_raw)
    if not isinstance(sc_map, dict):
        raise ValueError(f"Expected a dict for source_category_to_system in {source_category_path}")

    # --- Cross-validation: warn about unmapped categories --------------------
    known_categories = set(sc_map.keys())
    all_categories = {e.source_category for e in full_entries} | {e.source_category for e in error_entries}
    unmapped = all_categories - known_categories
    if unmapped:
        logger.warning("Source categories without a system mapping: %s", unmapped)

    logger.info(
        "Loaded %d full log entries, %d error entries, %d source-category mappings",
        len(full_entries), len(error_entries), len(sc_map),
    )

    return LogPayload(
        full_log_sequence=full_entries,
        error_log_sequence=error_entries,
        source_category_to_system=sc_map,
    )

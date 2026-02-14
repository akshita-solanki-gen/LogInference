"""
Prompt builder – hydrates the Markdown prompt template with actual log data.

The template in ``Prompt/prompt.md`` contains a placeholder
``{{INPUT_JSON_GOES_HERE}}`` which gets replaced by the serialised
``LogPayload`` JSON.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from src.models import LogPayload

logger = logging.getLogger(__name__)

_PLACEHOLDER = "{{INPUT_JSON_GOES_HERE}}"


def _read_template(template_path: Path) -> str:
    """Read the prompt template from disk."""
    if not template_path.exists():
        raise FileNotFoundError(f"Prompt template not found: {template_path}")
    return template_path.read_text(encoding="utf-8")


def build_prompt(template_path: Path, payload: LogPayload) -> str:
    """
    Build the final prompt string by injecting log data into the template.

    Parameters
    ----------
    template_path:
        Path to the ``prompt.md`` template file.
    payload:
        The validated log payload to serialise into the template.

    Returns
    -------
    str
        The fully hydrated prompt ready to be sent to the LLM.
    """
    template = _read_template(template_path)

    if _PLACEHOLDER not in template:
        raise ValueError(
            f"Prompt template at {template_path} does not contain "
            f"the required placeholder '{_PLACEHOLDER}'"
        )

    payload_json = json.dumps(
        payload.model_dump(mode="json"),
        indent=2,
        ensure_ascii=False,
    )

    prompt = template.replace(_PLACEHOLDER, payload_json)

    logger.info(
        "Built prompt: %d characters, payload contains %d full / %d error entries",
        len(prompt),
        len(payload.full_log_sequence),
        len(payload.error_log_sequence),
    )

    return prompt

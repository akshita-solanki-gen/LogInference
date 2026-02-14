"""
LLM client – sends the prompt to an OpenAI-compatible API and returns
a validated ``IncidentReport``.

Uses the ``openai`` SDK so it works with OpenAI, Azure OpenAI, or any
provider that exposes a compatible chat-completions endpoint.
"""

from __future__ import annotations

import json
import logging
import re

from openai import OpenAI

from src.config import LLMConfig
from src.models import IncidentReport

logger = logging.getLogger(__name__)


def _build_client(cfg: LLMConfig) -> OpenAI:
    """Instantiate an OpenAI client from config."""
    if not cfg.api_key:
        raise RuntimeError(
            "LLM_API_KEY is not set. "
            "Please export it as an environment variable or add it to a .env file."
        )
    return OpenAI(
        api_key=cfg.api_key,
        base_url=cfg.base_url,
        timeout=cfg.timeout_seconds,
    )


def _extract_json_from_response(text: str) -> str:
    """
    Extract a JSON object from the LLM response.

    The model may wrap its output in a Markdown code fence
    (```json ... ```) — this helper strips that away.
    """
    # Try to find a fenced JSON block first
    fence_match = re.search(r"```(?:json)?\s*\n?(.*?)```", text, re.DOTALL)
    if fence_match:
        return fence_match.group(1).strip()

    # Fall back to finding the outermost { ... }
    brace_match = re.search(r"\{.*\}", text, re.DOTALL)
    if brace_match:
        return brace_match.group(0).strip()

    # Nothing recognisable — return the raw text and let the caller fail loudly
    return text.strip()


def analyse(prompt: str, cfg: LLMConfig) -> IncidentReport:
    """
    Send the fully-hydrated prompt to the LLM and return a parsed report.

    Parameters
    ----------
    prompt:
        The complete system+user prompt string.
    cfg:
        LLM configuration (model name, temperature, etc.).

    Returns
    -------
    IncidentReport
        The validated, structured incident report.

    Raises
    ------
    RuntimeError
        If the LLM response cannot be parsed into an ``IncidentReport``.
    """
    client = _build_client(cfg)

    logger.info("Calling model=%s  temperature=%.2f  max_tokens=%d", cfg.model, cfg.temperature, cfg.max_tokens)

    response = client.chat.completions.create(
        model=cfg.model,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an expert distributed-systems incident analyst. "
                    "Respond ONLY with a single JSON object matching the requested schema."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        temperature=cfg.temperature,
        max_tokens=cfg.max_tokens,
    )

    raw_content = response.choices[0].message.content or ""
    logger.debug("Raw LLM response (%d chars): %.200s…", len(raw_content), raw_content)

    json_str = _extract_json_from_response(raw_content)

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"LLM returned invalid JSON: {exc}\n\nRaw response:\n{raw_content[:1000]}"
        ) from exc

    try:
        report = IncidentReport.model_validate(data)
    except Exception as exc:
        raise RuntimeError(
            f"LLM JSON did not match IncidentReport schema: {exc}\n\nParsed JSON:\n{json.dumps(data, indent=2)[:1000]}"
        ) from exc

    logger.info(
        "Analysis complete — root_cause_system=%s  confidence=%.2f",
        report.root_cause_system,
        report.confidence,
    )

    return report

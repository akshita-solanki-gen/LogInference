from __future__ import annotations

import logging

from openai import OpenAI

from src.config import Settings

logger = logging.getLogger(__name__)


def call_llm(system_prompt: str, user_prompt: str, settings: Settings) -> str:
    """Send a chat completion request to an OpenAI-compatible LLM endpoint.

    Returns the raw assistant message content.
    """
    client = OpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        timeout=settings.llm_timeout_seconds,
    )

    logger.info("Calling LLM model=%s temperature=%.2f max_tokens=%d",
                settings.llm_model, settings.llm_temperature, settings.llm_max_tokens)

    response = client.chat.completions.create(
        model=settings.llm_model,
        temperature=settings.llm_temperature,
        max_tokens=settings.llm_max_tokens,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )

    content = response.choices[0].message.content
    logger.debug("LLM response length: %d characters", len(content))
    return content

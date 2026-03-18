"""
LLM client — sends masked text to Groq and returns the completion.
"""

from __future__ import annotations

import logging
from typing import Optional

from groq import Groq

from config.settings import settings

logger = logging.getLogger(__name__)

# Default system prompt instructs the LLM to preserve placeholder tags
_DEFAULT_SYSTEM_PROMPT = (
    "You are a helpful assistant. "
    "IMPORTANT: The user message may contain placeholders like [NAME_1], [EMAIL_1], etc. "
    "Do NOT modify, remove, or reveal these placeholders. "
    "Treat them as opaque references and include them as-is in your response."
)


class LLMClient:
    """Thin wrapper around the Groq chat-completion API."""

    def __init__(self):
        if not settings.GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not set. "
                "Add it to your .env file or set the environment variable."
            )
        self._client = Groq(api_key=settings.GROQ_API_KEY)
        self._model = settings.GROQ_MODEL
        logger.info("Groq LLM client ready (model=%s)", self._model)

    def generate(
        self,
        masked_prompt: str,
        system_prompt: Optional[str] = None,
    ) -> str:
        """
        Send the masked prompt to Groq and return the LLM's text response.
        """
        sys_prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT

        logger.debug("LLM request (model=%s): %s", self._model, masked_prompt[:120])

        response = self._client.chat.completions.create(
            model=self._model,
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": masked_prompt},
            ],
            temperature=0.7,
            max_tokens=1024,
        )

        text = response.choices[0].message.content
        logger.debug("LLM response: %s", text[:120] if text else "<empty>")
        return text or ""

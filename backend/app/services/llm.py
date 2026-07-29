"""Groq LLM client wrapper.

Centralises all interaction with the Groq API. Two entry points are exposed:

  * ``complete_json`` - forces a JSON object response (used by the extraction,
    editing and risk-assessment nodes that need structured output).
  * ``complete_text`` - free-form text response (used by the chat assistant).

All reasoning is done by the LLM: we never keyword-match. The prompts instruct
the model to infer structured pharmaceutical complaint data from arbitrary
input. A model fallback is attempted if the primary model errors.
"""
from __future__ import annotations

import json
from typing import Any

from groq import Groq

from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class LLMError(RuntimeError):
    """Raised when the LLM cannot produce a usable response."""


class LLMClient:
    """Thin, resilient wrapper around the Groq chat completions API."""

    def __init__(self) -> None:
        if not settings.groq_api_key:
            logger.warning(
                "GROQ_API_KEY is not set - LLM calls will fail until configured."
            )
        self._client = Groq(api_key=settings.groq_api_key or "missing")

    # ------------------------------------------------------------------ #
    # Public helpers
    # ------------------------------------------------------------------ #
    def complete_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Return a free-form text completion."""
        content = self._chat(
            system_prompt,
            user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=False,
        )
        return content.strip()

    def complete_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        """Return a parsed JSON object from the model.

        Uses Groq's JSON response format. Includes a defensive parse in case
        the model wraps the JSON in prose or code fences.
        """
        content = self._chat(
            system_prompt,
            user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=True,
        )
        return self._safe_json(content)

    # ------------------------------------------------------------------ #
    # Internals
    # ------------------------------------------------------------------ #
    def _chat(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None,
        max_tokens: int | None,
        json_mode: bool,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
        kwargs: dict[str, Any] = {
            "messages": messages,
            "temperature": settings.llm_temperature
            if temperature is None
            else temperature,
            "max_tokens": max_tokens or settings.llm_max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}

        for model in (settings.llm_model, settings.llm_fallback_model):
            try:
                logger.info("Calling Groq model=%s json_mode=%s", model, json_mode)
                resp = self._client.chat.completions.create(model=model, **kwargs)
                return resp.choices[0].message.content or ""
            except Exception as exc:  # noqa: BLE001 - want fallback on any error
                logger.warning("Groq model %s failed: %s", model, exc)
                last_error = exc
        raise LLMError(f"All Groq models failed: {last_error}")

    @staticmethod
    def _safe_json(content: str) -> dict[str, Any]:
        content = content.strip()
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            # Strip markdown fences / surrounding prose and retry on the
            # largest {...} block we can find.
            start = content.find("{")
            end = content.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(content[start : end + 1])
                except json.JSONDecodeError:
                    pass
            logger.error("Failed to parse LLM JSON output: %s", content[:500])
            raise LLMError("Model did not return valid JSON.")


# Singleton used across the app / workflow nodes.
llm_client = LLMClient()

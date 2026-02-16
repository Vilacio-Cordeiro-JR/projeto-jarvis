from __future__ import annotations

import logging
import time
from typing import Protocol

from fastapi import HTTPException
from openai import OpenAI

from app.core.prompt import load_system_prompt
from app.core.settings import Settings
from app.services.ollama_client import OllamaClient


class LLMClient(Protocol):
    def reply(self, message: str) -> str:
        raise NotImplementedError


class OpenAIClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = OpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            timeout=settings.openai_timeout_seconds,
        )
        self._logger = logging.getLogger("jarvis.llm")

    def reply(self, message: str) -> str:
        if not self._settings.openai_api_key:
            return "LLM not configured. Set OPENAI_API_KEY to enable responses."

        system_prompt = load_system_prompt(self._settings.system_prompt_path)

        try:
            start = time.perf_counter()
            response = self._client.responses.create(
                model=self._settings.openai_model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
            )
            duration_ms = (time.perf_counter() - start) * 1000
            self._logger.info("llm.reply duration_ms=%.2f", duration_ms)
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("llm.reply failed")
            raise HTTPException(status_code=500, detail=f"LLM error: {exc}") from exc

        return response.output_text or ""


def create_llm_client(settings: Settings) -> LLMClient:
    if settings.openai_api_key:
        return OpenAIClient(settings=settings)
    return OllamaClient(settings=settings)

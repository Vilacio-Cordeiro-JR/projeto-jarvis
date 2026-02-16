from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any

from fastapi import HTTPException
from openai import OpenAI

from app.core.prompt import load_system_prompt
from app.core.settings import Settings
from app.tools.registry import get_tool_definitions
from app.services.ollama_client import OllamaClient


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class AgentResult:
    reply: str | None
    tool_call: ToolCall | None


class AgentClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = OpenAI(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            timeout=settings.openai_timeout_seconds,
        )
        self._logger = logging.getLogger("jarvis.agent")

    def decide(self, message: str) -> AgentResult:
        if not self._settings.openai_api_key:
            return self._decide_with_ollama(message)

        system_prompt = load_system_prompt(self._settings.system_prompt_path)
        tools = get_tool_definitions()

        try:
            start = time.perf_counter()
            response = self._client.responses.create(
                model=self._settings.openai_model,
                input=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": message},
                ],
                tools=tools,
                tool_choice="auto",
            )
            duration_ms = (time.perf_counter() - start) * 1000
            self._logger.info("agent.decide duration_ms=%.2f", duration_ms)
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("agent.decide failed")
            raise HTTPException(status_code=500, detail=f"LLM error: {exc}") from exc

        tool_call = _extract_tool_call(response.output)
        if tool_call:
            return AgentResult(reply=None, tool_call=tool_call)

        return AgentResult(reply=response.output_text or "", tool_call=None)

    def _decide_with_ollama(self, message: str) -> AgentResult:
        client = OllamaClient(settings=self._settings)
        decision = client.decide(message)
        tool_call = decision.get("tool_call")
        if tool_call:
            return AgentResult(
                reply=None,
                tool_call=ToolCall(
                    name=str(tool_call.get("name", "")),
                    arguments=tool_call.get("arguments") or {},
                ),
            )
        return AgentResult(reply=str(decision.get("reply") or ""), tool_call=None)


def _extract_tool_call(output_items: list[Any]) -> ToolCall | None:
    for item in output_items or []:
        if getattr(item, "type", None) != "tool_call":
            continue
        name = getattr(item, "name", "")
        raw_args = getattr(item, "arguments", {})
        arguments = _parse_arguments(raw_args)
        if name:
            return ToolCall(name=name, arguments=arguments)
    return None


def _parse_arguments(raw_args: Any) -> dict[str, Any]:
    if isinstance(raw_args, dict):
        return raw_args
    if isinstance(raw_args, str) and raw_args.strip():
        try:
            return json.loads(raw_args)
        except json.JSONDecodeError:
            return {"raw": raw_args}
    return {}

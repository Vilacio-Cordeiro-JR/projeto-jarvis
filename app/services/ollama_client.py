from __future__ import annotations

import json
import logging
import time
from typing import Any

import httpx
from fastapi import HTTPException

from app.core.prompt import load_system_prompt
from app.core.settings import Settings


class OllamaClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = httpx.Client(timeout=settings.openai_timeout_seconds)
        self._logger = logging.getLogger("jarvis.ollama")

    def reply(self, message: str) -> str:
        system_prompt = load_system_prompt(self._settings.system_prompt_path)
        chat_payload = {
            "model": self._settings.ollama_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message},
            ],
            "stream": False,
        }

        try:
            start = time.perf_counter()
            response = self._client.post(f"{self._settings.ollama_base_url}/api/chat", json=chat_payload)
            if response.status_code == 404:
                if not self._model_exists():
                    return self._model_error_message()
                response = self._post_generate(_build_prompt(system_prompt, message))
            if response.status_code == 404:
                return self._model_error_message()
            response.raise_for_status()
            duration_ms = (time.perf_counter() - start) * 1000
            self._logger.info("ollama.reply duration_ms=%.2f", duration_ms)
        except httpx.ConnectError:
            self._logger.exception("ollama.reply failed")
            return f"Ollama is not running at {self._settings.ollama_base_url}. Start Ollama and try again."
        except httpx.HTTPStatusError as exc:
            self._logger.exception("ollama.reply failed")
            if exc.response.status_code == 404:
                return self._model_error_message()
            raise HTTPException(status_code=500, detail=f"Ollama error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("ollama.reply failed")
            raise HTTPException(status_code=500, detail=f"Ollama error: {exc}") from exc

        data = response.json()
        return _extract_message_content(data)

    def decide(self, message: str) -> dict[str, Any]:
        system_prompt = load_system_prompt(self._settings.system_prompt_path)
        decision_prompt = (
            "Return JSON only. Schema: {\"reply\": string|null, "
            "\"tool_call\": {\"name\": string, \"arguments\": object}|null}. "
            "If action is needed, set tool_call and reply=null. "
            "If conversation, set reply and tool_call=null."
        )
        chat_payload = {
            "model": self._settings.ollama_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "system", "content": decision_prompt},
                {"role": "user", "content": message},
            ],
            "stream": False,
        }

        try:
            start = time.perf_counter()
            response = self._client.post(f"{self._settings.ollama_base_url}/api/chat", json=chat_payload)
            if response.status_code == 404:
                if not self._model_exists():
                    return {"reply": self._model_error_message(), "tool_call": None}
                prompt = _build_prompt(system_prompt, decision_prompt, message)
                response = self._post_generate(prompt)
            if response.status_code == 404:
                return {"reply": self._model_error_message(), "tool_call": None}
            response.raise_for_status()
            duration_ms = (time.perf_counter() - start) * 1000
            self._logger.info("ollama.decide duration_ms=%.2f", duration_ms)
        except httpx.ConnectError:
            self._logger.exception("ollama.decide failed")
            return {
                "reply": f"Ollama is not running at {self._settings.ollama_base_url}. Start Ollama and try again.",
                "tool_call": None,
            }
        except httpx.HTTPStatusError as exc:
            self._logger.exception("ollama.decide failed")
            if exc.response.status_code == 404:
                return {"reply": self._model_error_message(), "tool_call": None}
            raise HTTPException(status_code=500, detail=f"Ollama error: {exc}") from exc
        except Exception as exc:  # noqa: BLE001
            self._logger.exception("ollama.decide failed")
            raise HTTPException(status_code=500, detail=f"Ollama error: {exc}") from exc

        data = response.json()
        content = _extract_message_content(data)
        return _parse_decision(content)

    def _post_generate(self, prompt: str) -> httpx.Response:
        payload = {"model": self._settings.ollama_model, "prompt": prompt, "stream": False}
        return self._client.post(f"{self._settings.ollama_base_url}/api/generate", json=payload)

    def _model_exists(self) -> bool:
        models = self._get_model_names()
        if not models:
            return False
        return self._settings.ollama_model in models

    def _model_error_message(self) -> str:
        models = self._get_model_names()
        if not models:
            return "Ollama is running but has no models. Run `ollama pull llama3.1` and try again."
        if self._settings.ollama_model not in models:
            return (
                "Ollama model not found: "
                f"{self._settings.ollama_model}. Available: {', '.join(models)}."
            )
        return "Ollama endpoint not available. Check your Ollama version."

    def _get_model_names(self) -> list[str]:
        try:
            response = self._client.get(f"{self._settings.ollama_base_url}/api/tags", timeout=2.0)
            if response.status_code != 200:
                return []
            data = response.json()
            models = data.get("models", [])
            return [
                model.get("name")
                for model in models
                if isinstance(model, dict) and isinstance(model.get("name"), str)
            ]
        except Exception:  # noqa: BLE001
            return []


def _extract_message_content(payload: dict[str, Any]) -> str:
    message = payload.get("message") or {}
    content = message.get("content")
    if isinstance(content, str):
        return content
    response = payload.get("response")
    if isinstance(response, str):
        return response
    return ""


def _build_prompt(*parts: str) -> str:
    return "\n\n".join(part.strip() for part in parts if part.strip())


def _parse_decision(content: str) -> dict[str, Any]:
    try:
        parsed = json.loads(content)
    except json.JSONDecodeError:
        return {"reply": content, "tool_call": None}

    reply = parsed.get("reply")
    tool_call = parsed.get("tool_call")
    if tool_call is not None and not isinstance(tool_call, dict):
        tool_call = None
    if reply is not None and not isinstance(reply, str):
        reply = None
    return {"reply": reply, "tool_call": tool_call}

from __future__ import annotations

from pathlib import Path

import httpx
import pytest

from app.core.settings import Settings
from app.services.ollama_client import OllamaClient, _parse_decision


def _settings() -> Settings:
    root = Path(__file__).resolve().parents[1]
    return Settings(
        openai_api_key="",
        openai_model="gpt-4.1-mini",
        openai_base_url=None,
        openai_timeout_seconds=5.0,
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="llama3.1",
        system_prompt_path=root / "config" / "system_prompt.txt",
        log_level="INFO",
        speech_enabled=True,
        speech_whisper_model="base",
        speech_vad_aggressiveness=2,
        speech_tts_voice=None,
        speech_tts_rate=180,
        speech_tts_volume=1.0,
    )


class StubResponse:
    def __init__(self, status_code: int, payload: dict[str, object]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> dict[str, object]:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            request = httpx.Request("POST", "http://test")
            response = httpx.Response(self.status_code, request=request)
            raise httpx.HTTPStatusError("error", request=request, response=response)


def test_ollama_reply_chat_ok(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OllamaClient(_settings())

    def fake_post(_url: str, json: dict[str, object]) -> StubResponse:  # noqa: A002
        assert json["stream"] is False
        return StubResponse(200, {"message": {"content": "hi"}})

    monkeypatch.setattr(client._client, "post", fake_post)
    assert client.reply("hello") == "hi"


def test_ollama_reply_fallback_to_generate(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OllamaClient(_settings())
    responses = [
        StubResponse(404, {}),
        StubResponse(200, {"response": "generated"}),
    ]

    def fake_post(_url: str, json: dict[str, object]) -> StubResponse:  # noqa: A002
        return responses.pop(0)

    monkeypatch.setattr(client._client, "post", fake_post)
    monkeypatch.setattr(client, "_model_exists", lambda: True)
    assert client.reply("hello") == "generated"


def test_ollama_decide_parses_tool_call(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OllamaClient(_settings())
    payload = {"response": '{"reply": null, "tool_call": {"name": "system.time", "arguments": {}}}'}

    def fake_post(_url: str, json: dict[str, object]) -> StubResponse:  # noqa: A002
        return StubResponse(200, payload)

    monkeypatch.setattr(client._client, "post", fake_post)
    decision = client.decide("what time is it")
    assert decision["reply"] is None
    assert decision["tool_call"]["name"] == "system.time"


def test_parse_decision_invalid_json() -> None:
    decision = _parse_decision("not-json")
    assert decision["reply"] == "not-json"
    assert decision["tool_call"] is None

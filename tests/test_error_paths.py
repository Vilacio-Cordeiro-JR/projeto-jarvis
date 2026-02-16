from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import HTTPException

from app.core.settings import Settings
from app.services.agent_client import AgentClient
from app.services.llm_client import OpenAIClient


def _settings() -> Settings:
    root = Path(__file__).resolve().parents[1]
    return Settings(
        openai_api_key="test-key",
        openai_model="gpt-4.1-mini",
        openai_base_url=None,
        openai_timeout_seconds=1.0,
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


def test_llm_client_raises_http_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    client = OpenAIClient(_settings())

    class StubResponses:
        @staticmethod
        def create(*_args: object, **_kwargs: object) -> None:
            raise TimeoutError("timeout")

    class StubClient:
        responses = StubResponses()

    monkeypatch.setattr(client, "_client", StubClient())

    with pytest.raises(HTTPException) as exc:
        client.reply("hi")

    assert exc.value.status_code == 500
    assert "LLM error" in exc.value.detail


def test_agent_client_raises_http_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    client = AgentClient(_settings())

    class StubResponses:
        @staticmethod
        def create(*_args: object, **_kwargs: object) -> None:
            raise TimeoutError("timeout")

    class StubClient:
        responses = StubResponses()

    monkeypatch.setattr(client, "_client", StubClient())

    with pytest.raises(HTTPException) as exc:
        client.decide("hi")

    assert exc.value.status_code == 500
    assert "LLM error" in exc.value.detail

from __future__ import annotations

import io
import os
import tempfile
import wave
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.routes import speech as speech_route
from app.main import app
from app.services.speech import VadSegment


class StubSpeechService:
    def transcribe(self, _audio_path: Path) -> str:
        return "hello"

    def detect_voice(self, _audio_path: Path) -> list[VadSegment]:
        return [VadSegment(start_ms=0, end_ms=120)]

    def synthesize(self, _text: str) -> Path:
        handle, path = tempfile.mkstemp(suffix=".wav")
        os.close(handle)
        Path(path).write_bytes(_make_wav_bytes())
        return Path(path)

    def list_voices(self) -> list[dict[str, object]]:
        return [
            {"id": "voice-1", "name": "Portuguese Voice", "languages": ["pt-BR"], "gender": "male"}
        ]


client = TestClient(app)


def test_speech_transcribe() -> None:
    app.dependency_overrides[speech_route.get_speech_service] = lambda: StubSpeechService()
    response = client.post(
        "/speech/transcribe",
        files={"audio": ("test.wav", _make_wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 200
    assert response.json() == {"text": "hello"}
    app.dependency_overrides.clear()


def test_speech_vad() -> None:
    app.dependency_overrides[speech_route.get_speech_service] = lambda: StubSpeechService()
    response = client.post(
        "/speech/vad",
        files={"audio": ("test.wav", _make_wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 200
    assert response.json() == {"segments": [{"start_ms": 0, "end_ms": 120}]}
    app.dependency_overrides.clear()


def test_speech_speak() -> None:
    app.dependency_overrides[speech_route.get_speech_service] = lambda: StubSpeechService()
    response = client.post("/speech/speak", json={"text": "Hello"})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("audio/wav")
    assert response.content
    app.dependency_overrides.clear()


def test_speech_voices() -> None:
    app.dependency_overrides[speech_route.get_speech_service] = lambda: StubSpeechService()
    response = client.get("/speech/voices")
    assert response.status_code == 200
    payload = response.json()
    assert payload["voices"][0]["id"] == "voice-1"
    app.dependency_overrides.clear()


def test_speech_transcribe_rejects_content_type() -> None:
    response = client.post(
        "/speech/transcribe",
        files={"audio": ("test.txt", b"not-wav", "text/plain")},
    )
    assert response.status_code == 415


def test_speech_vad_rejects_empty_upload() -> None:
    response = client.post(
        "/speech/vad",
        files={"audio": ("test.wav", b"", "audio/wav")},
    )
    assert response.status_code == 400


def _make_wav_bytes(sample_rate: int = 16000, duration_ms: int = 200) -> bytes:
    buffer = io.BytesIO()
    frames = int(sample_rate * (duration_ms / 1000))
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(b"\x00\x00" * frames)
    return buffer.getvalue()

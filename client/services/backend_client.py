from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from pathlib import Path

import httpx

from client.core.settings import ClientSettings


@dataclass(frozen=True)
class DecisionResult:
    reply: str | None
    tool_call: dict[str, Any] | None


class BackendClient:
    def __init__(self, settings: ClientSettings) -> None:
        self._settings = settings
        self._client = httpx.Client(timeout=settings.request_timeout_seconds)

    def decide(self, message: str) -> DecisionResult:
        headers = self._auth_headers()
        response = self._client.post(
            f"{self._settings.backend_url}/decide",
            json={"message": message},
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()
        return DecisionResult(reply=payload.get("reply"), tool_call=payload.get("tool_call"))

    def report_execution(self, command: str, result: dict[str, Any]) -> bool:
        headers = self._auth_headers()
        response = self._client.post(
            f"{self._settings.backend_url}/execution/report",
            json={"command": command, **result},
            headers=headers,
        )
        response.raise_for_status()
        payload = response.json()
        return bool(payload.get("received"))

    def speech_transcribe(self, audio_path: Path) -> str:
        headers = self._auth_headers()
        with audio_path.open("rb") as handle:
            files = {"audio": (audio_path.name, handle, "audio/wav")}
            response = self._client.post(
                f"{self._settings.backend_url}/speech/transcribe",
                files=files,
                headers=headers,
            )
        _raise_for_status_with_detail(response)
        payload = response.json()
        return str(payload.get("text", ""))

    def speech_vad(self, audio_path: Path) -> list[dict[str, int]]:
        headers = self._auth_headers()
        with audio_path.open("rb") as handle:
            files = {"audio": (audio_path.name, handle, "audio/wav")}
            response = self._client.post(
                f"{self._settings.backend_url}/speech/vad",
                files=files,
                headers=headers,
            )
        _raise_for_status_with_detail(response)
        payload = response.json()
        segments = payload.get("segments")
        if isinstance(segments, list):
            return [segment for segment in segments if isinstance(segment, dict)]
        return []

    def speech_speak(self, text: str) -> bytes:
        headers = self._auth_headers()
        response = self._client.post(
            f"{self._settings.backend_url}/speech/speak",
            json={"text": text},
            headers=headers,
        )
        _raise_for_status_with_detail(response)
        return response.content

    def _auth_headers(self) -> dict[str, str]:
        if not self._settings.backend_token:
            return {}
        return {"Authorization": f"Bearer {self._settings.backend_token}"}


def _raise_for_status_with_detail(response: httpx.Response) -> None:
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        detail = response.text.strip()
        if detail:
            raise RuntimeError(f"Speech request failed ({response.status_code}): {detail}") from exc
        raise

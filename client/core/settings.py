from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class ClientSettings:
    backend_url: str
    backend_token: str | None
    request_timeout_seconds: float
    audio_sample_rate: int
    audio_channels: int
    audio_record_seconds: float

    @classmethod
    def from_env(cls) -> "ClientSettings":
        backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").strip()
        backend_token = os.getenv("BACKEND_TOKEN", "").strip() or None
        timeout_seconds = float(os.getenv("REQUEST_TIMEOUT_SECONDS", "20"))
        sample_rate = int(os.getenv("AUDIO_SAMPLE_RATE", "16000"))
        channels = int(os.getenv("AUDIO_CHANNELS", "1"))
        record_seconds = float(os.getenv("AUDIO_RECORD_SECONDS", "6"))
        return cls(
            backend_url=backend_url,
            backend_token=backend_token,
            request_timeout_seconds=timeout_seconds,
            audio_sample_rate=sample_rate,
            audio_channels=channels,
            audio_record_seconds=record_seconds,
        )

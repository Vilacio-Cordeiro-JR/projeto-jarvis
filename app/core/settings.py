from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str
    openai_base_url: str | None
    openai_timeout_seconds: float
    ollama_base_url: str
    ollama_model: str
    system_prompt_path: Path
    log_level: str
    speech_enabled: bool
    speech_whisper_model: str
    speech_vad_aggressiveness: int
    speech_tts_voice: str | None
    speech_tts_rate: int
    speech_tts_volume: float

    @classmethod
    def from_env(cls) -> "Settings":
        root = Path(__file__).resolve().parents[2]
        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip()
        base_url = os.getenv("OPENAI_BASE_URL", "").strip() or None
        timeout_seconds = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "20"))
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
        ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1").strip()
        prompt_path = root / "config" / "system_prompt.txt"
        log_level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
        speech_enabled = os.getenv("SPEECH_ENABLED", "true").strip().lower() == "true"
        speech_whisper_model = os.getenv("SPEECH_WHISPER_MODEL", "base").strip()
        speech_vad_aggressiveness = int(os.getenv("SPEECH_VAD_AGGRESSIVENESS", "2"))
        speech_tts_voice = os.getenv("SPEECH_TTS_VOICE", "").strip() or None
        speech_tts_rate = int(os.getenv("SPEECH_TTS_RATE", "165"))
        speech_tts_volume = float(os.getenv("SPEECH_TTS_VOLUME", "1.0"))
        return cls(
            openai_api_key=api_key,
            openai_model=model,
            openai_base_url=base_url,
            openai_timeout_seconds=timeout_seconds,
            ollama_base_url=ollama_base_url,
            ollama_model=ollama_model,
            system_prompt_path=prompt_path,
            log_level=log_level,
            speech_enabled=speech_enabled,
            speech_whisper_model=speech_whisper_model,
            speech_vad_aggressiveness=speech_vad_aggressiveness,
            speech_tts_voice=speech_tts_voice,
            speech_tts_rate=speech_tts_rate,
            speech_tts_volume=speech_tts_volume,
        )

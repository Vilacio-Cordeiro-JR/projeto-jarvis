from __future__ import annotations

from pydantic import BaseModel


class SpeechTranscribeResponse(BaseModel):
    text: str


class SpeechVadSegment(BaseModel):
    start_ms: int
    end_ms: int


class SpeechVadResponse(BaseModel):
    segments: list[SpeechVadSegment]


class SpeechSpeakRequest(BaseModel):
    text: str


class SpeechVoice(BaseModel):
    id: str
    name: str | None = None
    languages: list[str] | None = None
    gender: str | None = None


class SpeechVoicesResponse(BaseModel):
    voices: list[SpeechVoice]

from __future__ import annotations

import contextlib
import os
import tempfile
import wave
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from fastapi import HTTPException

from app.core.settings import Settings


@dataclass(frozen=True)
class VadSegment:
    start_ms: int
    end_ms: int


@dataclass(frozen=True)
class VoiceInfo:
    id: str
    name: str | None
    languages: list[str] | None
    gender: str | None


class SpeechService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._whisper_model = None

    def transcribe(self, audio_path: Path) -> str:
        self._ensure_enabled()
        _ensure_wav_compat(audio_path)
        model = self._load_whisper_model()
        segments, _info = model.transcribe(str(audio_path))
        return " ".join(segment.text.strip() for segment in segments if segment.text)

    def detect_voice(self, audio_path: Path) -> list[VadSegment]:
        self._ensure_enabled()
        sample_rate = _ensure_wav_compat(audio_path)
        return _vad_segments(audio_path, sample_rate, self._settings.speech_vad_aggressiveness)

    def synthesize(self, text: str) -> Path:
        self._ensure_enabled()
        if not text.strip():
            raise HTTPException(status_code=400, detail="Missing text to synthesize.")
        try:
            import pyttsx3
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"TTS dependency error: {exc}") from exc

        engine = pyttsx3.init()
        self._apply_voice_preference(engine)
        engine.setProperty("rate", self._settings.speech_tts_rate)
        engine.setProperty("volume", self._settings.speech_tts_volume)

        handle, path = tempfile.mkstemp(suffix=".wav")
        os.close(handle)
        output = Path(path)
        engine.save_to_file(text, str(output))
        engine.runAndWait()
        return output

    def list_voices(self) -> list[VoiceInfo]:
        self._ensure_enabled()
        try:
            import pyttsx3
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"TTS dependency error: {exc}") from exc

        engine = pyttsx3.init()
        voices = []
        for voice in engine.getProperty("voices") or []:
            voices.append(
                VoiceInfo(
                    id=str(getattr(voice, "id", "")),
                    name=str(getattr(voice, "name", "")) or None,
                    languages=_coerce_languages(getattr(voice, "languages", None)),
                    gender=str(getattr(voice, "gender", "")) or None,
                )
            )
        return voices

    def _load_whisper_model(self):
        if self._whisper_model is not None:
            return self._whisper_model
        try:
            from faster_whisper import WhisperModel
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=500, detail=f"ASR dependency error: {exc}") from exc
        self._whisper_model = WhisperModel(self._settings.speech_whisper_model, device="cpu")
        return self._whisper_model

    def _ensure_enabled(self) -> None:
        if not self._settings.speech_enabled:
            raise HTTPException(status_code=503, detail="Speech features are disabled.")

    def _apply_voice_preference(self, engine) -> None:
        if self._settings.speech_tts_voice:
            engine.setProperty("voice", self._settings.speech_tts_voice)
            return

        voices = engine.getProperty("voices") or []
        preferred = _pick_preferred_voice(voices)
        if preferred:
            engine.setProperty("voice", preferred)


def _ensure_wav_compat(path: Path) -> int:
    try:
        with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()
            sample_rate = wav_file.getframerate()
    except wave.Error as exc:
        raise HTTPException(status_code=400, detail=f"Invalid WAV file: {exc}") from exc

    if channels != 1:
        raise HTTPException(status_code=400, detail="Audio must be mono WAV.")
    if sample_width != 2:
        raise HTTPException(status_code=400, detail="Audio must be 16-bit PCM WAV.")
    if sample_rate not in {8000, 16000, 32000, 48000}:
        raise HTTPException(status_code=400, detail="Unsupported sample rate for WAV.")
    return sample_rate


def _read_pcm_frames(path: Path) -> bytes:
    with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
        return wav_file.readframes(wav_file.getnframes())


def _vad_segments(path: Path, sample_rate: int, aggressiveness: int) -> list[VadSegment]:
    if aggressiveness < 0 or aggressiveness > 3:
        raise HTTPException(status_code=400, detail="VAD aggressiveness must be between 0 and 3.")

    try:
        import webrtcvad
    except Exception:
        return _energy_vad_segments(path, sample_rate, aggressiveness)

    vad = webrtcvad.Vad(aggressiveness)
    pcm_data = _read_pcm_frames(path)
    frame_duration_ms = 30
    frame_size = int(sample_rate * frame_duration_ms / 1000) * 2
    segments: list[VadSegment] = []
    in_speech = False
    start_ms = 0

    for index, frame in enumerate(_chunk_frames(pcm_data, frame_size)):
        if len(frame) < frame_size:
            break
        is_speech = vad.is_speech(frame, sample_rate)
        frame_start_ms = index * frame_duration_ms
        if is_speech and not in_speech:
            in_speech = True
            start_ms = frame_start_ms
        elif not is_speech and in_speech:
            in_speech = False
            segments.append(VadSegment(start_ms=start_ms, end_ms=frame_start_ms))

    if in_speech:
        end_ms = int(len(pcm_data) / 2 / sample_rate * 1000)
        segments.append(VadSegment(start_ms=start_ms, end_ms=end_ms))

    return segments


def _energy_vad_segments(path: Path, sample_rate: int, aggressiveness: int) -> list[VadSegment]:
    import numpy as np

    pcm_data = _read_pcm_frames(path)
    audio = np.frombuffer(pcm_data, dtype=np.int16)
    frame_duration_ms = 30
    samples_per_frame = int(sample_rate * frame_duration_ms / 1000)

    thresholds = [150.0, 250.0, 400.0, 600.0]
    threshold = thresholds[aggressiveness]

    segments: list[VadSegment] = []
    in_speech = False
    start_ms = 0

    for index in range(0, len(audio), samples_per_frame):
        frame = audio[index : index + samples_per_frame]
        if frame.size < samples_per_frame:
            break
        rms = float(np.sqrt(np.mean(frame.astype(np.float32) ** 2)))
        is_speech = rms >= threshold
        frame_start_ms = int(index / sample_rate * 1000)
        if is_speech and not in_speech:
            in_speech = True
            start_ms = frame_start_ms
        elif not is_speech and in_speech:
            in_speech = False
            segments.append(VadSegment(start_ms=start_ms, end_ms=frame_start_ms))

    if in_speech:
        end_ms = int(len(audio) / sample_rate * 1000)
        segments.append(VadSegment(start_ms=start_ms, end_ms=end_ms))

    return segments


def _chunk_frames(data: bytes, frame_size: int) -> Iterable[bytes]:
    for offset in range(0, len(data), frame_size):
        yield data[offset : offset + frame_size]


def _coerce_languages(value: object) -> list[str] | None:
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]
    return [str(value)]


def _pick_preferred_voice(voices: list[object]) -> str | None:
    scored = []
    for voice in voices:
        vid = str(getattr(voice, "id", ""))
        name = str(getattr(voice, "name", ""))
        text = f"{vid} {name}".lower()
        score = 0
        if "portuguese" in text or "brazil" in text or "pt-br" in text:
            score += 5
        if "male" in text or "masc" in text:
            score += 1
        if score > 0:
            scored.append((score, vid))
    if not scored:
        return None
    scored.sort(reverse=True)
    return scored[0][1]

from __future__ import annotations

import contextlib
import os
import tempfile
import wave
from pathlib import Path
from typing import Tuple

import numpy as np
import sounddevice as sd


class AudioService:
    def __init__(self, sample_rate: int, channels: int) -> None:
        self._sample_rate = sample_rate
        self._channels = channels

    def record_wav(self, seconds: float) -> Path:
        if seconds <= 0:
            raise ValueError("seconds must be positive")
        frames = int(self._sample_rate * seconds)
        audio = sd.rec(frames, samplerate=self._sample_rate, channels=self._channels, dtype="int16")
        sd.wait()
        return _write_wav(audio, self._sample_rate, self._channels)

    def play_wav_bytes(self, data: bytes) -> None:
        audio, sample_rate, channels = _read_wav_bytes(data)
        _ = channels
        sd.play(audio, samplerate=sample_rate)
        sd.wait()

    def trim_wav(self, path: Path, start_ms: int, end_ms: int) -> Path:
        audio, sample_rate, channels = _read_wav_path(path)
        start_index = int(sample_rate * start_ms / 1000)
        end_index = int(sample_rate * end_ms / 1000)
        end_index = max(start_index + 1, min(end_index, audio.shape[0]))
        trimmed = audio[start_index:end_index]
        return _write_wav(trimmed, sample_rate, channels)


def _write_wav(audio: np.ndarray, sample_rate: int, channels: int) -> Path:
    if channels == 1:
        audio_data = audio.reshape(-1)
    else:
        audio_data = audio.reshape(-1, channels)
    handle, temp_path = tempfile.mkstemp(suffix=".wav")
    os.close(handle)
    path = Path(temp_path)
    with contextlib.closing(wave.open(str(path), "wb")) as wav_file:
        wav_file.setnchannels(channels)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(audio_data.tobytes())
    return path


def _read_wav_bytes(data: bytes) -> Tuple[np.ndarray, int, int]:
    with contextlib.closing(wave.open(_bytes_to_buffer(data), "rb")) as wav_file:
        sample_rate = wav_file.getframerate()
        channels = wav_file.getnchannels()
        frames = wav_file.readframes(wav_file.getnframes())
    audio = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        audio = audio.reshape(-1, channels)
    return audio, sample_rate, channels


def _read_wav_path(path: Path) -> Tuple[np.ndarray, int, int]:
    with contextlib.closing(wave.open(str(path), "rb")) as wav_file:
        sample_rate = wav_file.getframerate()
        channels = wav_file.getnchannels()
        frames = wav_file.readframes(wav_file.getnframes())
    audio = np.frombuffer(frames, dtype=np.int16)
    if channels > 1:
        audio = audio.reshape(-1, channels)
    return audio, sample_rate, channels


def _bytes_to_buffer(data: bytes):
    import io

    return io.BytesIO(data)

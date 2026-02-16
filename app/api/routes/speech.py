from __future__ import annotations

import logging
import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.core.settings import Settings
from app.schemas.speech import (
    SpeechSpeakRequest,
    SpeechTranscribeResponse,
    SpeechVadResponse,
    SpeechVadSegment,
    SpeechVoicesResponse,
)
from app.services.speech import SpeechService

router = APIRouter(prefix="/speech", tags=["speech"])
logger = logging.getLogger("jarvis.speech")
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
ALLOWED_AUDIO_TYPES = {"audio/wav", "audio/x-wav", "audio/wave"}


def get_speech_service() -> SpeechService:
    settings = Settings.from_env()
    return SpeechService(settings=settings)


@router.post("/transcribe", response_model=SpeechTranscribeResponse)
def transcribe_audio(
    audio: UploadFile = File(...),
    service: SpeechService = Depends(get_speech_service),
) -> SpeechTranscribeResponse:
    temp_path = _store_upload(audio)
    try:
        text = service.transcribe(temp_path)
        return SpeechTranscribeResponse(text=text)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("speech.transcribe failed")
        raise HTTPException(status_code=500, detail=f"Speech transcribe error: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)


@router.post("/vad", response_model=SpeechVadResponse)
def detect_voice_activity(
    audio: UploadFile = File(...),
    service: SpeechService = Depends(get_speech_service),
) -> SpeechVadResponse:
    temp_path = _store_upload(audio)
    try:
        segments = service.detect_voice(temp_path)
        payload = [SpeechVadSegment(start_ms=segment.start_ms, end_ms=segment.end_ms) for segment in segments]
        return SpeechVadResponse(segments=payload)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("speech.vad failed")
        raise HTTPException(status_code=500, detail=f"Speech VAD error: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)


@router.post("/speak")
def synthesize_speech(
    payload: SpeechSpeakRequest,
    background_tasks: BackgroundTasks,
    service: SpeechService = Depends(get_speech_service),
) -> FileResponse:
    try:
        output_path = service.synthesize(payload.text)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        logger.exception("speech.speak failed")
        raise HTTPException(status_code=500, detail=f"Speech synth error: {exc}") from exc
    background_tasks.add_task(_cleanup_file, output_path)
    return FileResponse(path=str(output_path), media_type="audio/wav", filename="speech.wav")


@router.get("/voices", response_model=SpeechVoicesResponse)
def list_tts_voices(service: SpeechService = Depends(get_speech_service)) -> SpeechVoicesResponse:
    voices = service.list_voices()
    return SpeechVoicesResponse(voices=voices)


def _store_upload(upload: UploadFile) -> Path:
    if upload.content_type not in ALLOWED_AUDIO_TYPES:
        raise HTTPException(status_code=415, detail="Unsupported audio content type.")
    suffix = ".wav"
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    with temp_file as handle:
        shutil.copyfileobj(upload.file, handle)
    path = Path(temp_file.name)
    size = path.stat().st_size
    if size == 0:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Empty audio upload.")
    if size > MAX_UPLOAD_BYTES:
        path.unlink(missing_ok=True)
        raise HTTPException(status_code=413, detail="Audio upload too large.")
    return path


def _cleanup_file(path: Path) -> None:
    path.unlink(missing_ok=True)

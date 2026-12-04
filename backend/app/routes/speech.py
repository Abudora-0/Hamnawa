from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel

from ..config import Settings
from ..speech import SpeechUnavailable, is_valid_voice, synthesize
from .documents import get_settings

router = APIRouter()

MAX_TEXT_LENGTH = 1000


class SpeechRequest(BaseModel):
    text: str
    lang: Literal["en-US", "ur-PK"]
    voice: str | None = None


@router.post("/speech/synthesize")
def synthesize_speech(body: SpeechRequest, settings: Settings = Depends(get_settings)):
    text = body.text.strip()
    if not text:
        raise HTTPException(400, "There is no text to read.")
    if len(text) > MAX_TEXT_LENGTH:
        raise HTTPException(400, f"The text must be {MAX_TEXT_LENGTH} characters or fewer.")
    if body.voice and not is_valid_voice(body.voice):
        raise HTTPException(400, "This voice is not available.")

    try:
        audio = synthesize(
            text,
            body.lang,
            body.voice,
            key=settings.azure_speech_key,
            region=settings.azure_speech_region,
            cache_dir=settings.speech_cache_dir,
        )
    except SpeechUnavailable as error:
        raise HTTPException(503, "Cloud voice is not available.") from error

    return Response(content=audio, media_type="audio/mpeg")

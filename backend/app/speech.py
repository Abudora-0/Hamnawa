import hashlib
import logging
import re
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import httpx

logger = logging.getLogger(__name__)

DEFAULT_VOICES = {"en-US": "en-US-JennyNeural", "ur-PK": "ur-PK-UzmaNeural"}
VOICE_PATTERN = re.compile(r"^[a-z]{2,3}-[A-Z]{2}-[A-Za-z0-9]+Neural$")
OUTPUT_FORMAT = "audio-24khz-48kbitrate-mono-mp3"


class SpeechUnavailable(Exception):
    pass


def is_valid_voice(voice: str) -> bool:
    return bool(VOICE_PATTERN.match(voice))


def synthesize(text: str, lang: str, voice: str | None, *, key: str, region: str, cache_dir: Path) -> bytes:
    if not key or not region:
        raise SpeechUnavailable()

    voice = voice or DEFAULT_VOICES[lang]
    cache_key = hashlib.sha256(f"{lang}\n{voice}\n{text}".encode()).hexdigest()
    cache_path = cache_dir / f"{cache_key}.mp3"
    if cache_path.exists():
        return cache_path.read_bytes()

    ssml = (
        f"<speak version='1.0' xml:lang={quoteattr(lang)}>"
        f"<voice name={quoteattr(voice)}>{escape(text)}</voice></speak>"
    )
    try:
        response = httpx.post(
            f"https://{region}.tts.speech.microsoft.com/cognitiveservices/v1",
            headers={
                "Ocp-Apim-Subscription-Key": key,
                "Content-Type": "application/ssml+xml",
                "X-Microsoft-OutputFormat": OUTPUT_FORMAT,
                "User-Agent": "hamnawa",
            },
            content=ssml.encode("utf-8"),
            timeout=15,
        )
    except httpx.HTTPError as error:
        logger.warning("Azure speech request failed: %s", type(error).__name__)
        raise SpeechUnavailable() from error

    if response.status_code != 200 or not response.content:
        logger.warning("Azure speech returned status %s", response.status_code)
        raise SpeechUnavailable()

    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_path.write_bytes(response.content)
    return response.content

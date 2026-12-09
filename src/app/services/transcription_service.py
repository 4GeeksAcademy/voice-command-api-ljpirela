from fastapi import HTTPException, status
from groq import Groq

from src.app.core.config import get_settings


def transcribe_audio(filename: str, audio_bytes: bytes, language: str | None) -> str:
    settings = get_settings()
    client = Groq(api_key=settings.groq_api_key, timeout=settings.request_timeout_seconds)

    # Armamos los argumentos para Whisper
    options = {
        "file": (filename, audio_bytes),  # (nombre del archivo, contenido)
        "model": settings.groq_transcription_model,
        "temperature": 0,
    }
    if language:  # solo si el usuario eligió idioma; si no, Whisper lo detecta solo
        options["language"] = language

    try:
        result = client.audio.transcriptions.create(**options)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Error al transcribir con Groq: {exc}",
        ) from exc

    text = result.text.strip()
    if not text:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No se entendió nada en el audio. Intenta hablar más claro o más tiempo.",
        )
    return text
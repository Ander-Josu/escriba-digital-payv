"""OpenAI audio transcription helpers."""

from pathlib import Path

from openai import OpenAI


def transcribir_audio_con_openai(ruta_audio: Path, modelo: str = "whisper-1") -> str:
    """Transcribe an audio file with OpenAI and return plain Spanish text."""
    cliente = OpenAI()

    with open(ruta_audio, "rb") as audio:
        transcripcion = cliente.audio.transcriptions.create(
            model=modelo,
            file=audio,
            language="es",
            response_format="text",
        )

    return str(transcripcion).strip()

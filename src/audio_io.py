"""Audio and transcription file persistence."""

from datetime import datetime
from pathlib import Path


EXTENSIONES_AUDIO_PERMITIDAS = {".wav", ".mp3", ".m4a", ".webm", ".mp4", ".mpeg", ".mpga"}


def guardar_audio_grabado(audio_grabado, carpeta_audios: Path) -> Path:
    """Save a Streamlit uploaded/recorded audio object."""
    carpeta_audios.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_audio = carpeta_audios / f"audio_streamlit_{timestamp}.wav"

    with open(ruta_audio, "wb") as f:
        f.write(audio_grabado.getbuffer())

    return ruta_audio


def guardar_audio_entrada(audio_entrada, carpeta_audios: Path) -> Path:
    """Save uploaded or recorded audio, preserving a useful extension when possible."""
    carpeta_audios.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    nombre_original = getattr(audio_entrada, "name", "") or ""
    extension = Path(nombre_original).suffix.lower()
    if extension not in EXTENSIONES_AUDIO_PERMITIDAS:
        extension = ".wav"

    ruta_audio = carpeta_audios / f"audio_openai_{timestamp}{extension}"
    with open(ruta_audio, "wb") as f:
        f.write(audio_entrada.getbuffer())

    return ruta_audio


def guardar_transcripcion(
    resultado: dict,
    ruta_audio: Path,
    carpeta_transcripciones: Path,
) -> Path:
    """Save a Whisper transcription result as a text file."""
    carpeta_transcripciones.mkdir(parents=True, exist_ok=True)
    texto = resultado["text"].strip()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_txt = carpeta_transcripciones / f"transcripcion_streamlit_{timestamp}.txt"

    with open(ruta_txt, "w", encoding="utf-8") as f:
        f.write("TRANSCRIPCIÓN DE AUDIO\n")
        f.write("=" * 60 + "\n")
        f.write(f"Archivo original: {ruta_audio.name}\n")
        f.write(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        f.write(texto)

    return ruta_txt




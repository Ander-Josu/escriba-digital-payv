"""Speech-to-text helpers."""

from pathlib import Path



def cargar_modelo_whisper(nombre_modelo: str = "base"):
    """Load a Whisper model."""
    try:
        import whisper
        from src.config import CARPETA_GENERATED
        return whisper.load_model(nombre_modelo, device="cpu", download_root=str(CARPETA_GENERATED / "whisper"))
    except Exception as exc:
        raise RuntimeError("No se pudo cargar Whisper. Comprueba las dependencias, el espacio libre y la conexión para descargar el modelo la primera vez.") from exc


def transcribir_audio_con_whisper(ruta_audio: Path, modelo) -> dict:
    """Transcribe an audio file with Whisper."""
    from src.config import configurar_ffmpeg_local, verificar_ffmpeg
    configurar_ffmpeg_local()
    if not verificar_ffmpeg():
        raise RuntimeError("ffmpeg no está disponible. Instala ffmpeg o reinstala imageio-ffmpeg y vuelve a abrir la aplicación.")
    return modelo.transcribe(
        str(ruta_audio),
        language="es",
        task="transcribe",
        fp16=False,
        verbose=False,
    )

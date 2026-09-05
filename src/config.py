"""Project configuration and runtime paths."""

import os
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg
import requests
from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BASE_DIR / ".env", override=False)
MODELO_WHISPER = os.getenv("WHISPER_MODEL", "base")

PLANTILLA_PDF = BASE_DIR / "templates" / "Proyecto_PAyV.pdf"
CARPETA_AUDIOS = BASE_DIR / "data" / "raw" / "audio"
CARPETA_TRANSCRIPCIONES = BASE_DIR / "data" / "interim" / "transcriptions"
CARPETA_GENERATED = BASE_DIR / "data" / "generated"
CARPETA_PAYV_JSON = BASE_DIR / "data" / "processed" / "payv_json"
CARPETA_INFORMES_PDF = BASE_DIR / "data" / "outputs" / "pdf"
CARPETA_INFORMES_DOCX = BASE_DIR / "data" / "outputs" / "docx"
CARPETA_EVALUATION = BASE_DIR / "data" / "evaluation"
CARPETA_DEMO_JSON = CARPETA_EVALUATION / "generated_examples"
RUTA_CASOS_DEMO = CARPETA_EVALUATION / "casos_payv.csv"
CARPETA_FFMPEG_LOCAL = BASE_DIR / "bin" / "ffmpeg"

URL_OLLAMA = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
URL_OLLAMA_TAGS = os.getenv("OLLAMA_TAGS_URL", URL_OLLAMA.rsplit("/", 1)[0] + "/tags")
MODELO_OLLAMA = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")


def asegurar_directorios() -> None:
    """Create the folders used by the app if they do not exist."""
    for ruta in [
        BASE_DIR,
        CARPETA_AUDIOS,
        CARPETA_TRANSCRIPCIONES,
        CARPETA_GENERATED,
        CARPETA_PAYV_JSON,
        CARPETA_INFORMES_PDF,
        CARPETA_INFORMES_DOCX,
        CARPETA_EVALUATION,
        CARPETA_DEMO_JSON,
        CARPETA_FFMPEG_LOCAL,
    ]:
        ruta.mkdir(parents=True, exist_ok=True)


def configurar_ffmpeg_local() -> Path:
    """Ensure a local ffmpeg binary exists and add it to PATH."""
    asegurar_directorios()
    disponible = shutil.which("ffmpeg")
    if disponible:
        return Path(disponible)

    ffmpeg_exe = CARPETA_FFMPEG_LOCAL / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not ffmpeg_exe.exists():
        ffmpeg_original = Path(imageio_ffmpeg.get_ffmpeg_exe())
        shutil.copy2(ffmpeg_original, ffmpeg_exe)

    os.environ["PATH"] = (
        str(CARPETA_FFMPEG_LOCAL)
        + os.pathsep
        + os.environ.get("PATH", "")
    )
    return ffmpeg_exe


def verificar_ffmpeg() -> bool:
    """Return True when ffmpeg is available for Whisper."""
    try:
        subprocess.run(
            ["ffmpeg", "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=True,
        )
        return True
    except Exception:
        return False


def verificar_ollama() -> bool:
    """Return True when the local Ollama API responds."""
    try:
        respuesta = requests.get(URL_OLLAMA_TAGS, timeout=3)
        return respuesta.status_code == 200
    except Exception:
        return False

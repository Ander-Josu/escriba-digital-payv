"""Diagnóstico local sin imprimir credenciales ni enviar entrevistas."""
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.config import (asegurar_directorios, configurar_ffmpeg_local, verificar_ffmpeg,
                        verificar_ollama, PLANTILLA_PDF, RUTA_CASOS_DEMO, MODELO_WHISPER)

if __name__ == "__main__":
    asegurar_directorios()
    print("Python:", sys.version.split()[0])
    print("Raíz:", ROOT)
    print("Plantilla PDF:", PLANTILLA_PDF.is_file())
    print("Casos demo:", RUTA_CASOS_DEMO.is_file())
    try:
        configurar_ffmpeg_local()
        print("ffmpeg:", verificar_ffmpeg())
    except Exception:
        print("ffmpeg: no disponible; reinstalar imageio-ffmpeg o instalar ffmpeg")
    print("Whisper configurado:", MODELO_WHISPER)
    print("Clave OpenAI configurada:", bool(os.getenv("OPENAI_API_KEY")))
    print("Ollama responde:", verificar_ollama())

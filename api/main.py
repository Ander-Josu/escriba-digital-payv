"""Punto de entrada del backend del demostrador móvil.

Expone la API bajo /api y sirve la interfaz móvil (carpeta web/) en la raíz.
Las funcionalidades se irán añadiendo por fases.
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, UploadFile
from fastapi.staticfiles import StaticFiles

VERSION_DEMO = "0.1.0"
TAMANO_MAXIMO_AUDIO = 25 * 1024 * 1024  # 25 MB, límite habitual de las API de transcripción
CARPETA_WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(
    title="Escriba digital PAyV — Mobile Demo",
    version=VERSION_DEMO,
    description="Demostrador con casos ficticios. No apto para datos reales.",
)


@app.middleware("http")
async def sin_cache_en_desarrollo(request: Request, call_next):
    """Evita que el navegador del móvil use versiones antiguas de la interfaz."""
    respuesta = await call_next(request)
    respuesta.headers["Cache-Control"] = "no-store"
    return respuesta


@app.get("/api/salud")
def salud() -> dict:
    """Indica si el backend está en marcha."""
    return {"estado": "ok", "version": VERSION_DEMO, "modo": "demo"}


@app.post("/api/audio/prueba")
async def recibir_audio_prueba(audio: UploadFile) -> dict:
    """Recibe un audio de prueba y devuelve su formato y tamaño.

    No guarda el archivo: solo comprueba que llega correctamente desde el móvil.
    """
    contenido = await audio.read()
    if not contenido:
        raise HTTPException(status_code=400, detail="El audio está vacío.")
    if len(contenido) > TAMANO_MAXIMO_AUDIO:
        raise HTTPException(status_code=413, detail="El audio supera el tamaño máximo (25 MB).")
    return {
        "recibido": True,
        "nombre": audio.filename,
        "tipo": audio.content_type,
        "bytes": len(contenido),
        "guardado": False,
    }


# La interfaz se monta al final para que no tape las rutas /api.
app.mount("/", StaticFiles(directory=CARPETA_WEB, html=True), name="web")
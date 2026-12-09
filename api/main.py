"""Punto de entrada del backend del demostrador móvil.

Expone la API bajo /api y sirve la interfaz móvil (carpeta web/) en la raíz.
Las funcionalidades se irán añadiendo por fases.
"""

import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response, UploadFile
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]
load_dotenv(RAIZ_PROYECTO / ".env")  # antes de importar módulos que leen variables

from api.documentos import generar_pdf_payv, nombre_archivo_pdf  # noqa: E402
from api import registros  # noqa: E402
from api.generacion import ErrorGeneracion, Generador, generar_borrador, obtener_generador  # noqa: E402
from api.transcripcion import ErrorTranscripcion, Transcriptor, obtener_transcriptor  # noqa: E402

VERSION_DEMO = "0.1.0"
TAMANO_MAXIMO_AUDIO = 25 * 1024 * 1024  # 25 MB, límite habitual de las API de transcripción
CARPETA_WEB = RAIZ_PROYECTO / "web"
# Copia de cada PDF generado en el portátil (excluida de Git). GUARDAR_PDF=0 lo desactiva.
CARPETA_DOCUMENTOS = RAIZ_PROYECTO / "documentos_generados"
GUARDAR_PDF = os.getenv("GUARDAR_PDF", "1") != "0"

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


def transcriptor_configurado() -> Transcriptor:
    """Dependencia de FastAPI: proveedor de transcripción (sustituible en los tests)."""
    try:
        return obtener_transcriptor()
    except ErrorTranscripcion as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/transcribir")
async def transcribir_audio(
    audio: UploadFile,
    transcriptor: Transcriptor = Depends(transcriptor_configurado),
) -> dict:
    """Transcribe un audio. No se guarda en disco: se procesa en memoria y se descarta."""
    contenido = await audio.read()
    if not contenido:
        raise HTTPException(status_code=400, detail="El audio está vacío.")
    if len(contenido) > TAMANO_MAXIMO_AUDIO:
        raise HTTPException(status_code=413, detail="El audio supera el tamaño máximo (25 MB).")

    try:
        resultado = transcriptor.transcribir(
            contenido,
            audio.filename or "grabacion.webm",
            audio.content_type or "audio/webm",
        )
    except ErrorTranscripcion as error:
        raise HTTPException(status_code=502, detail=str(error)) from error

    if not resultado.texto:
        raise HTTPException(status_code=422, detail="No se ha reconocido voz en el audio.")
    datos = asdict(resultado)
    datos["registro"] = registros.guardar_registro("transcripcion", datos)
    return datos


class PeticionGeneracion(BaseModel):
    transcripcion: str = Field(min_length=20, max_length=60_000)


def generador_configurado() -> Generador:
    """Dependencia de FastAPI: proveedor del modelo de lenguaje (sustituible en los tests)."""
    try:
        return obtener_generador()
    except ErrorGeneracion as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/api/generar-payv")
def generar_payv(
    peticion: PeticionGeneracion,
    generador: Generador = Depends(generador_configurado),
) -> dict:
    """Propone un borrador del PAyV a partir de la transcripción revisada. Nunca lo valida."""
    transcripcion = peticion.transcripcion.strip()
    try:
        borrador = generar_borrador(transcripcion, generador)
    except ErrorGeneracion as error:
        registros.guardar_registro("borrador_error", {"transcripcionRevisada": transcripcion, "error": str(error)})
        raise HTTPException(status_code=502, detail=str(error)) from error
    # Se guarda la transcripción tal como la dejó el profesional (ya corregida) y el borrador.
    borrador["registro"] = registros.guardar_registro(
        "borrador", {"transcripcionRevisada": transcripcion, "borrador": borrador}
    )
    return borrador


class PeticionPDF(BaseModel):
    payv: dict[str, str]
    revisadoPorProfesional: bool = False


@app.post("/api/pdf")
def descargar_pdf(peticion: PeticionPDF) -> Response:
    """Genera el PDF solo si un profesional ha confirmado la revisión del borrador."""
    if not peticion.revisadoPorProfesional:
        raise HTTPException(
            status_code=400,
            detail="El PDF solo se genera después de que un profesional confirme la revisión.",
        )
    try:
        contenido = generar_pdf_payv(peticion.payv)
    except FileNotFoundError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error

    nombre = nombre_archivo_pdf(peticion.payv, datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    cabeceras = {"Content-Disposition": f'attachment; filename="{nombre}"'}
    if GUARDAR_PDF:
        try:
            CARPETA_DOCUMENTOS.mkdir(exist_ok=True)
            (CARPETA_DOCUMENTOS / nombre).write_bytes(contenido)
            cabeceras["X-Guardado-En"] = f"{CARPETA_DOCUMENTOS.name}/{nombre}"
        except OSError:
            cabeceras["X-Guardado-En"] = "error"
    return Response(content=contenido, media_type="application/pdf", headers=cabeceras)


# La interfaz se monta al final para que no tape las rutas /api.
app.mount("/", StaticFiles(directory=CARPETA_WEB, html=True), name="web")

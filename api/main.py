"""Punto de entrada del backend del demostrador móvil.

Expone la API bajo /api y sirve la interfaz móvil (carpeta web/) en la raíz.
Las funcionalidades se irán añadiendo por fases.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

VERSION_DEMO = "0.1.0"
CARPETA_WEB = Path(__file__).resolve().parents[1] / "web"

app = FastAPI(
    title="Escriba digital PAyV — Mobile Demo",
    version=VERSION_DEMO,
    description="Demostrador con casos ficticios. No apto para datos reales.",
)


@app.get("/api/salud")
def salud() -> dict:
    """Indica si el backend está en marcha."""
    return {"estado": "ok", "version": VERSION_DEMO, "modo": "demo"}


# La interfaz se monta al final para que no tape las rutas /api.
app.mount("/", StaticFiles(directory=CARPETA_WEB, html=True), name="web")
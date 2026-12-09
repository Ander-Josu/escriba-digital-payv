"""Registro local de transcripciones y borradores para analizar la calidad de la demo.

Se guardan en la carpeta `registros_demo/` del proyecto (excluida de Git), en JSON.
El audio NO se guarda. GUARDAR_REGISTROS=0 en .env lo desactiva.

Uso previsto: SOLO con casos ficticios. Con datos reales habría que revisar
dónde se guardan, quién accede y cuánto tiempo se conservan.
"""

import json
import os
from datetime import datetime
from pathlib import Path

CARPETA_REGISTROS = Path(__file__).resolve().parents[1] / "registros_demo"


def registros_activados() -> bool:
    return os.getenv("GUARDAR_REGISTROS", "1") != "0"


def guardar_registro(tipo: str, datos: dict, carpeta: Path | None = None) -> str | None:
    """Guarda un registro JSON y devuelve su ruta relativa, o None si no se guarda."""
    if not registros_activados():
        return None
    carpeta = carpeta or CARPETA_REGISTROS
    marca = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    nombre = f"{marca}_{tipo}.json"
    contenido = {"tipo": tipo, "fechaHora": datetime.now().isoformat(timespec="seconds"), **datos}
    try:
        carpeta.mkdir(exist_ok=True)
        (carpeta / nombre).write_text(json.dumps(contenido, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        return None
    return f"{carpeta.name}/{nombre}"

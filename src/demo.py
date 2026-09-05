"""Demo case helpers for presentation mode."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class DemoCase:
    case_id: str
    titulo: str
    descripcion: str
    transcripcion_referencia: str
    json_demo_path: Path | None = None


def cargar_casos_demo(ruta_casos: Path, carpeta_json_demo: Path) -> list[DemoCase]:
    """Load synthetic demo cases from CSV."""
    casos = []

    with open(ruta_casos, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for fila in reader:
            ruta_json = carpeta_json_demo / f"{fila['case_id']}_mock.json"
            casos.append(
                DemoCase(
                    case_id=fila["case_id"],
                    titulo=fila["titulo"],
                    descripcion=fila["descripcion"],
                    transcripcion_referencia=fila["transcripcion_referencia"],
                    json_demo_path=ruta_json if ruta_json.exists() else None,
                )
            )

    return casos


def cargar_json_demo(ruta_json: Path) -> dict:
    """Load a demo generated JSON file."""
    with open(ruta_json, encoding="utf-8") as f:
        return json.load(f)

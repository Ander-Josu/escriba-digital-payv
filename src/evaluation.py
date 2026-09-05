"""Evaluation utilities for PAyV generated JSON files."""

import csv
import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from src.payv_schema import normalizar_informe_payv


@dataclass
class FieldExpectation:
    case_id: str
    campo: str
    valor_esperado: str
    terminos_requeridos: list[str]
    obligatorio: bool
    observaciones: str


def normalizar_texto(texto: str) -> str:
    """Normalize text for robust, accent-insensitive comparisons."""
    texto = str(texto or "").lower().strip()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(char for char in texto if unicodedata.category(char) != "Mn")
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def cargar_expectativas(ruta_csv: Path, case_id: str) -> list[FieldExpectation]:
    """Load field-level expectations for a specific evaluation case."""
    expectativas = []

    with open(ruta_csv, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for fila in reader:
            if fila["case_id"] != case_id:
                continue

            terminos = [
                termino.strip()
                for termino in fila["terminos_requeridos"].split("|")
                if termino.strip()
            ]
            expectativas.append(
                FieldExpectation(
                    case_id=fila["case_id"],
                    campo=fila["campo"],
                    valor_esperado=fila["valor_esperado"],
                    terminos_requeridos=terminos,
                    obligatorio=fila["obligatorio"].lower() == "true",
                    observaciones=fila["observaciones"],
                )
            )

    return expectativas


def cargar_json_generado(ruta_json: Path) -> dict:
    """Load and validate a generated PAyV JSON file."""
    with open(ruta_json, encoding="utf-8") as f:
        datos = json.load(f)

    return normalizar_informe_payv(datos)


def evaluar_campo(valor_generado: str, expectativa: FieldExpectation) -> dict:
    """Evaluate one generated PAyV field against its expectation."""
    generado_norm = normalizar_texto(valor_generado)
    esperado_norm = normalizar_texto(expectativa.valor_esperado)

    terminos_encontrados = []
    terminos_faltantes = []

    for termino in expectativa.terminos_requeridos:
        if normalizar_texto(termino) in generado_norm:
            terminos_encontrados.append(termino)
        else:
            terminos_faltantes.append(termino)

    exact_match = generado_norm == esperado_norm
    contiene_terminos = not terminos_faltantes
    campo_vacio_esperado = not esperado_norm and not generado_norm

    score = 1.0 if exact_match or contiene_terminos or campo_vacio_esperado else 0.0

    return {
        "case_id": expectativa.case_id,
        "campo": expectativa.campo,
        "obligatorio": expectativa.obligatorio,
        "valor_esperado": expectativa.valor_esperado,
        "valor_generado": valor_generado,
        "exact_match": exact_match,
        "contiene_terminos_requeridos": contiene_terminos,
        "terminos_encontrados": "|".join(terminos_encontrados),
        "terminos_faltantes": "|".join(terminos_faltantes),
        "score": score,
        "observaciones": expectativa.observaciones,
    }


def evaluar_informe(datos_generados: dict, expectativas: list[FieldExpectation]) -> list[dict]:
    """Evaluate all expected fields for one case."""
    resultados = []

    for expectativa in expectativas:
        valor_generado = datos_generados.get(expectativa.campo, "")
        resultados.append(evaluar_campo(valor_generado, expectativa))

    return resultados


def resumir_resultados(resultados: list[dict]) -> dict:
    """Build aggregate metrics from field-level results."""
    if not resultados:
        return {
            "num_campos": 0,
            "score_medio": 0.0,
            "exactitud_literal": 0.0,
            "cobertura_terminos": 0.0,
            "campos_con_faltantes": 0,
        }

    num_campos = len(resultados)
    return {
        "num_campos": num_campos,
        "score_medio": round(sum(r["score"] for r in resultados) / num_campos, 4),
        "exactitud_literal": round(sum(r["exact_match"] for r in resultados) / num_campos, 4),
        "cobertura_terminos": round(
            sum(r["contiene_terminos_requeridos"] for r in resultados) / num_campos,
            4,
        ),
        "campos_con_faltantes": sum(bool(r["terminos_faltantes"]) for r in resultados),
    }


def guardar_resultados_csv(resultados: list[dict], ruta_salida: Path) -> None:
    """Persist field-level evaluation results as CSV."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    if not resultados:
        return

    with open(ruta_salida, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(resultados[0].keys()))
        writer.writeheader()
        writer.writerows(resultados)

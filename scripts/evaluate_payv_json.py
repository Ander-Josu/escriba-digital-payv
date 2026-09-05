"""Evaluate a generated PAyV JSON file against a synthetic reference case."""

import argparse
import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))

from src.evaluation import (
    cargar_expectativas,
    cargar_json_generado,
    evaluar_informe,
    guardar_resultados_csv,
    resumir_resultados,
)


DEFAULT_EXPECTATIONS = BASE_DIR / "data" / "evaluation" / "campos_esperados_payv.csv"
DEFAULT_REPORTS_DIR = BASE_DIR / "data" / "evaluation" / "reports"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evalua un JSON PAyV generado contra un caso de referencia."
    )
    parser.add_argument("--case-id", required=True, help="Identificador del caso, por ejemplo case_003.")
    parser.add_argument("--generated-json", required=True, type=Path, help="Ruta al JSON generado.")
    parser.add_argument(
        "--expectations",
        type=Path,
        default=DEFAULT_EXPECTATIONS,
        help="CSV con expectativas campo a campo.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Ruta opcional del CSV de resultados.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    expectativas = cargar_expectativas(args.expectations, args.case_id)
    if not expectativas:
        raise ValueError(f"No hay expectativas para el caso: {args.case_id}")

    datos_generados = cargar_json_generado(args.generated_json)
    resultados = evaluar_informe(datos_generados, expectativas)
    resumen = resumir_resultados(resultados)

    ruta_salida = args.output or DEFAULT_REPORTS_DIR / f"{args.case_id}_evaluacion.csv"
    guardar_resultados_csv(resultados, ruta_salida)

    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    print(f"Resultados campo a campo guardados en: {ruta_salida}")


if __name__ == "__main__":
    main()

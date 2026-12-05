"""Prueba real de generación del borrador PAyV con Groq (usa la clave de .env).

Uso (desde la raíz del proyecto):
    .\\.venv\\Scripts\\python.exe scripts\\probar_generacion.py            (caso Arantza)
    .\\.venv\\Scripts\\python.exe scripts\\probar_generacion.py texto.txt  (otra transcripción)
"""

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(RAIZ / ".env")

from api.generacion import ErrorGeneracion, generar_borrador, obtener_generador  # noqa: E402

CASO_ARANTZA = (
    "Arantza tiene 82 años, es natural de Zeanuri y trabajó durante 30 años en una panadería. "
    "Le gusta levantarse a las 9 de la mañana y escuchar la radio mientras desayuna. "
    "No le gusta que la traten como una niña. Su sobrina Nerea suele visitarla los jueves. "
    "Le gustaría seguir manteniendo el contacto con sus antiguas vecinas."
)


def main() -> int:
    texto = Path(sys.argv[1]).read_text(encoding="utf-8") if len(sys.argv) > 1 else CASO_ARANTZA
    try:
        borrador = generar_borrador(texto, obtener_generador())
    except ErrorGeneracion as error:
        print(f"Error: {error}")
        return 1
    print(json.dumps(borrador, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

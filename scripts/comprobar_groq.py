"""Comprueba que la clave de Groq del archivo .env funciona.

No muestra la clave. Solo indica si Groq la acepta y si los modelos
que necesitamos están disponibles.

Uso (desde la raíz del proyecto):
    .\\.venv\\Scripts\\python.exe scripts\\comprobar_groq.py
"""

import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[1]
MODELOS_NECESARIOS = ["whisper-large-v3"]


def main() -> int:
    if not (RAIZ / ".env").exists():
        print("No existe el archivo .env en la raíz del proyecto.")
        return 1

    load_dotenv(RAIZ / ".env")
    clave = os.getenv("GROQ_API_KEY", "").strip()
    if not clave:
        print("El archivo .env no tiene GROQ_API_KEY o está vacía.")
        return 1

    print(f"Clave encontrada ({len(clave)} caracteres, empieza por '{clave[:4]}').")

    try:
        respuesta = httpx.get(
            "https://api.groq.com/openai/v1/models",
            headers={"Authorization": f"Bearer {clave}"},
            timeout=15,
        )
    except httpx.HTTPError as error:
        print(f"No se pudo conectar con Groq: {type(error).__name__}")
        return 1

    if respuesta.status_code == 401:
        print("Groq rechaza la clave (401). Revisa que esté copiada completa.")
        return 1
    if respuesta.status_code != 200:
        print(f"Respuesta inesperada de Groq: HTTP {respuesta.status_code}")
        return 1

    disponibles = {modelo["id"] for modelo in respuesta.json().get("data", [])}
    print(f"Groq acepta la clave. Modelos disponibles: {len(disponibles)}")
    for modelo in MODELOS_NECESARIOS:
        estado = "sí" if modelo in disponibles else "NO"
        print(f"  - {modelo}: {estado}")

    modelos_texto = sorted(m for m in disponibles if "whisper" not in m and "guard" not in m)
    print("Modelos de texto disponibles:")
    for modelo in modelos_texto:
        print(f"  - {modelo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
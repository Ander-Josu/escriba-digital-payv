"""Automatic transcript cleanup helpers."""

from datetime import datetime
from pathlib import Path


def corregir_transcripcion_openai(texto: str) -> str:
    """
    Correct spelling, accents and punctuation without adding information.
    """
    from openai import OpenAI

    cliente = OpenAI()

    prompt_sistema = """
Eres un corrector profesional de transcripciones sociosanitarias en español.

Tu tarea es mejorar la legibilidad de una transcripción automática:
- corrige acentos, puntuación, mayúsculas y errores ortográficos evidentes;
- conserva el contenido original;
- no añadas datos nuevos;
- no resumas;
- no cambies nombres propios si no estas seguro;
- si hay una palabra dudosa, mantenla lo más parecida posible.

Devuelve solo la transcripción corregida, sin explicaciones.
"""

    respuesta = cliente.responses.create(
        model="gpt-4.1-mini",
        input=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": texto},
        ],
    )

    return respuesta.output_text.strip()


def construir_prompt_correccion_ollama(texto: str) -> str:
    """Build a compact correction prompt for local models."""
    return f"""
Corrige esta transcripción en español.

Reglas:
- Corrige acentos, puntuación, mayúsculas y ortografía.
- No resumas.
- No añadas información.
- No inventes datos personales, lugares ni fechas.
- No cambies nombres propios si no estas seguro.
- Devuelve solo el texto corregido.

Transcripción:
{texto}
"""


def corregir_transcripcion_ollama(
    texto: str,
    url_ollama: str,
    modelo_ollama: str,
) -> str:
    """Correct transcript text with a local Ollama model."""
    import requests

    payload = {
        "model": modelo_ollama,
        "prompt": construir_prompt_correccion_ollama(texto),
        "stream": False,
        "options": {
            "temperature": 0,
            "num_predict": 2400,
        },
    }

    respuesta = requests.post(url_ollama, json=payload, timeout=600)
    respuesta.raise_for_status()

    return respuesta.json().get("response", "").strip()


def guardar_transcripcion_corregida(
    texto_corregido: str,
    carpeta_transcripciones: Path,
) -> Path:
    """Save a corrected transcript as a text artifact."""
    carpeta_transcripciones.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_txt = carpeta_transcripciones / f"transcripcion_corregida_{timestamp}.txt"

    with open(ruta_txt, "w", encoding="utf-8") as f:
        f.write("TRANSCRIPCIÓN CORREGIDA\n")
        f.write("=" * 60 + "\n")
        f.write(f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write("=" * 60 + "\n\n")
        f.write(texto_corregido)

    return ruta_txt




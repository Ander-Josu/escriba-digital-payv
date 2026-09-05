"""AI generation helpers for PAyV structured JSON."""

import json
from datetime import datetime
from pathlib import Path

import requests
from openai import OpenAI


def estructurar_con_openai(texto_transcrito: str) -> dict:
    """
    Send the reviewed transcription to OpenAI and return a flat PAyV JSON.
    """
    cliente = OpenAI()

    prompt_sistema = """
Eres un asistente experto en gerontología, Atención Centrada en la Persona y Planes de Atención y Vida.

Recibirás una transcripción automática de una entrevista, conversación o reunión sobre una persona mayor que vive en una residencia.

La transcripción puede contener errores de reconocimiento de voz.

Tu tarea es:
1. Corregir errores evidentes de transcripción cuando el contexto sea claro.
2. Extraer información relevante para construir un Plan de Atención y Vida.
3. Redactar la información desde un enfoque de Atención Centrada en la Persona.
4. Priorizar la voz, preferencias, historia, valores, deseos y necesidades de apoyo de la persona.
5. No inventar información que no aparezca en la transcripción.
6. Si hay información dudosa, indícalo en el campo "dudasTranscripcion".
7. Si un campo no aparece en la transcripción, déjalo como cadena vacía "".
8. Devuelve únicamente un JSON válido, sin texto adicional.

Reglas de estilo:
- Cuando sea apropiado, redacta en primera persona, como si hablara la propia persona.
- Usa un tono respetuoso, cálido y profesional.
- No uses lenguaje clínico frío si puede expresarse de forma más personal.
- No conviertas deseos o preferencias en órdenes rígidas.
- No añadas diagnósticos, valoraciones clínicas ni interpretaciones no mencionadas.
- El documento generado debe entenderse como un borrador que deberá ser revisado y consensuado.
"""

    prompt_usuario = f"""
TRANSCRIPCIÓN AUTOMÁTICA:

{texto_transcrito}

Devuelve únicamente un JSON válido con esta estructura exacta.
Usa siempre valores de tipo string en los campos PAyV principales.
El campo "evidencias" debe ser un objeto cuyas claves sean campos PAyV y cuyos
valores sean listas de fragmentos literales o casi literales de la transcripción.

{{
  "nombreCompleto": "",
  "comoQuiereQueLeLlamen": "",
  "fechaNacimiento": "",
  "edad": "",
  "idiomaPreferente": "",
  "unidadConvivencia": "",
  "profesionalReferencia": "",
  "fechaElaboracion": "",
  "resumenHistoriaVida": "",
  "lugarNacimientoYOtrosLugaresImportantes": "",
  "familiaYPersonasImportantes": "",
  "trabajoYRolesSignificativos": "",
  "aficionesGustosIntereses": "",
  "fortalezasYCapacidades": "",
  "valoresEIdentidad": "",
  "textoOriginal": "",
  "textoCorregido": "",
  "dudasTranscripcion": "",
  "informacionNoMencionada": "",
  "evidencias": {{
    "nombreCompleto": [],
    "comoQuiereQueLeLlamen": [],
    "fechaNacimiento": [],
    "edad": [],
    "idiomaPreferente": [],
    "unidadConvivencia": [],
    "profesionalReferencia": [],
    "fechaElaboracion": [],
    "resumenHistoriaVida": [],
    "lugarNacimientoYOtrosLugaresImportantes": [],
    "familiaYPersonasImportantes": [],
    "trabajoYRolesSignificativos": [],
    "aficionesGustosIntereses": [],
    "fortalezasYCapacidades": [],
    "valoresEIdentidad": []
  }}
}}

Instrucciones importantes:
- En "textoOriginal" copia la transcripción automática original.
- En "textoCorregido" escribe una versión corregida y legible de la transcripción.
- En "fechaElaboracion" pon la fecha de hoy si no se menciona otra fecha.
- En "informacionNoMencionada" resume brevemente qué apartados importantes del PAyV no han aparecido.
- No inventes datos personales, familiares, diagnósticos, apoyos, riesgos ni preferencias.
- Si una información aparece como opinión de un familiar o profesional, indícalo claramente.
- Siempre que sea adecuado, redacta desde la voz de la persona, en primera persona.
- En "evidencias", incluye solo fragmentos que aparezcan en la transcripción.
- Si un campo está vacío, su lista de evidencias debe estar vacía.
"""

    respuesta = cliente.responses.create(
        model="gpt-4.1-mini",
        input=[
            {"role": "system", "content": prompt_sistema},
            {"role": "user", "content": prompt_usuario},
        ],
    )

    return extraer_json_desde_texto(respuesta.output_text)


def construir_prompt_ollama_payv(texto_transcrito: str) -> str:
    """Build a compact prompt for small local models."""
    return f"""
Eres un asistente especializado en gerontología y Atención Centrada en la Persona.

Convierte el texto en un JSON para un Plan de Atención y Vida.

Reglas estrictas:
- Devuelve solo JSON válido.
- No añadas explicaciones.
- Todos los valores de los campos PAyV principales deben ser strings.
- Solo puedes usar listas dentro del objeto "evidencias".
- No inventes información.
- Si un dato no aparece, usa "".
- Corrige solo errores evidentes de transcripción si el contexto es claro.
- Prioriza identidad, historia de vida, preferencias, vinculos, rutinas, valores y forma de trato.
- No conviertas el documento en un informe clínico ni en un PAI centrado en déficits.
- La salud o apoyos solo deben aparecer si ayudan a comprender como quiere vivir la persona.

Campos exactos del JSON:
{{
  "nombreCompleto": "",
  "comoQuiereQueLeLlamen": "",
  "fechaNacimiento": "",
  "edad": "",
  "idiomaPreferente": "",
  "unidadConvivencia": "",
  "profesionalReferencia": "",
  "fechaElaboracion": "",
  "resumenHistoriaVida": "",
  "lugarNacimientoYOtrosLugaresImportantes": "",
  "familiaYPersonasImportantes": "",
  "trabajoYRolesSignificativos": "",
  "aficionesGustosIntereses": "",
  "fortalezasYCapacidades": "",
  "valoresEIdentidad": "",
  "textoOriginal": "",
  "textoCorregido": "",
  "dudasTranscripcion": "",
  "informacionNoMencionada": "",
  "evidencias": {{
    "nombreCompleto": [],
    "comoQuiereQueLeLlamen": [],
    "fechaNacimiento": [],
    "edad": [],
    "idiomaPreferente": [],
    "unidadConvivencia": [],
    "profesionalReferencia": [],
    "fechaElaboracion": [],
    "resumenHistoriaVida": [],
    "lugarNacimientoYOtrosLugaresImportantes": [],
    "familiaYPersonasImportantes": [],
    "trabajoYRolesSignificativos": [],
    "aficionesGustosIntereses": [],
    "fortalezasYCapacidades": [],
    "valoresEIdentidad": []
  }}
}}

En evidencias, copia fragmentos breves del texto recibido que justifiquen cada campo.

Texto:
{texto_transcrito}
"""


def extraer_json_desde_texto(texto_respuesta: str) -> dict:
    """Parse JSON, extracting the first JSON object if the model adds text."""
    texto_limpio = texto_respuesta.strip()

    try:
        return json.loads(texto_limpio)
    except json.JSONDecodeError:
        inicio = texto_limpio.find("{")
        fin = texto_limpio.rfind("}")

        if inicio != -1 and fin != -1 and fin > inicio:
            return json.loads(texto_limpio[inicio:fin + 1])

        raise


def estructurar_con_ollama(
    texto_transcrito: str,
    url_ollama: str,
    modelo_ollama: str,
) -> dict:
    """Send the reviewed transcription to Ollama and return PAyV JSON."""
    payload = {
        "model": modelo_ollama,
        "prompt": construir_prompt_ollama_payv(texto_transcrito),
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_predict": 1600,
        },
    }

    respuesta = requests.post(url_ollama, json=payload, timeout=600)
    respuesta.raise_for_status()

    texto_respuesta = respuesta.json().get("response", "").strip()
    return extraer_json_desde_texto(texto_respuesta)


def guardar_informe_json(
    informe: dict,
    carpeta_payv_json: Path,
    prefijo: str = "payv_streamlit",
) -> Path:
    """Save generated or reviewed PAyV JSON."""
    carpeta_payv_json.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_json = carpeta_payv_json / f"{prefijo}_{timestamp}.json"

    with open(ruta_json, "w", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=4)

    return ruta_json






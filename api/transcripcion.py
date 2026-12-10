"""Transcripción de audio con proveedores intercambiables.

Cada proveedor implementa `transcribir(contenido, nombre, tipo)` y devuelve
un `ResultadoTranscripcion`. Así podemos cambiar Groq por otro servicio
(o por Whisper local) sin tocar el resto de la aplicación.
"""

import os
import time
from dataclasses import dataclass, field
from typing import Protocol

import httpx

URL_GROQ_TRANSCRIPCION = "https://api.groq.com/openai/v1/audio/transcriptions"
MODELO_GROQ_TRANSCRIPCION = os.getenv("GROQ_MODELO_TRANSCRIPCION", "whisper-large-v3")
# Pista de contexto para el reconocimiento de voz (no es una instrucción al modelo).
PISTA_CONTEXTO = (
    "Conversación en castellano sobre una persona mayor que vive en una residencia: "
    "historia de vida, preferencias, rutinas y familia."
)


class ErrorTranscripcion(Exception):
    """Error controlado que se puede mostrar al usuario."""


@dataclass
class Segmento:
    inicio: float
    fin: float
    texto: str


@dataclass
class ResultadoTranscripcion:
    texto: str
    idioma: str
    duracion_segundos: float
    segundos_proceso: float
    proveedor: str
    modelo: str
    segmentos: list[Segmento] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


class Transcriptor(Protocol):
    def transcribir(self, contenido: bytes, nombre: str, tipo: str) -> ResultadoTranscripcion: ...


class TranscriptorGroq:
    """Whisper Large v3 a través de la API de Groq (plan gratuito)."""

    def __init__(self, clave: str, modelo: str = MODELO_GROQ_TRANSCRIPCION, timeout: float = 120):
        self.clave = clave
        self.modelo = modelo
        self.timeout = timeout

    def transcribir(self, contenido: bytes, nombre: str, tipo: str) -> ResultadoTranscripcion:
        inicio = time.perf_counter()
        try:
            respuesta = httpx.post(
                URL_GROQ_TRANSCRIPCION,
                headers={"Authorization": f"Bearer {self.clave}"},
                files={"file": (nombre, contenido, tipo)},
                data={
                    "model": self.modelo,
                    "language": "es",
                    "response_format": "verbose_json",
                    "temperature": "0",
                    "prompt": PISTA_CONTEXTO,
                },
                timeout=self.timeout,
            )
        except httpx.TimeoutException as error:
            raise ErrorTranscripcion("El servicio de transcripción ha tardado demasiado en responder.") from error
        except httpx.HTTPError as error:
            raise ErrorTranscripcion("No se pudo conectar con el servicio de transcripción.") from error

        if respuesta.status_code == 401:
            raise ErrorTranscripcion("La clave del servicio de transcripción no es válida.")
        if respuesta.status_code == 413:
            raise ErrorTranscripcion("El audio es demasiado grande para el servicio de transcripción.")
        if respuesta.status_code == 429:
            raise ErrorTranscripcion("Se ha alcanzado el límite gratuito de transcripción. Espera unos minutos.")
        if respuesta.status_code != 200:
            raise ErrorTranscripcion(f"El servicio de transcripción respondió con un error (HTTP {respuesta.status_code}).")

        datos = respuesta.json()
        segmentos = [
            Segmento(inicio=float(s.get("start", 0)), fin=float(s.get("end", 0)), texto=str(s.get("text", "")).strip())
            for s in datos.get("segments", []) or []
        ]
        return ResultadoTranscripcion(
            texto=str(datos.get("text", "")).strip(),
            idioma=str(datos.get("language", "es")),
            duracion_segundos=float(datos.get("duration", 0) or 0),
            segundos_proceso=round(time.perf_counter() - inicio, 1),
            proveedor="groq",
            modelo=self.modelo,
            segmentos=segmentos,
            avisos=detectar_cortes(segmentos),
        )


def detectar_cortes(segmentos: list[Segmento]) -> list[str]:
    """Avisa de posibles fragmentos perdidos por Whisper.

    Whisper a veces se salta una parte del audio entre dos segmentos. Se nota porque un
    segmento termina sin puntuación final (por ejemplo, "...hace") y el siguiente empieza
    una frase nueva en mayúscula. Se indica el minuto para que el profesional lo escuche.
    """
    avisos = []
    for actual, siguiente in zip(segmentos, segmentos[1:]):
        final = actual.texto.rstrip()
        inicio = siguiente.texto.lstrip()
        if final and inicio and final[-1] not in ".?!…:;»\")" and inicio[0].isupper():
            minutos, segundos = divmod(int(actual.fin), 60)
            ultimas = " ".join(final.split()[-4:])
            avisos.append(
                f"Posible fragmento perdido hacia el minuto {minutos}:{segundos:02d} "
                f"(la frase se corta en «…{ultimas}»). Escucha el audio en ese punto."
            )
    return avisos


def obtener_transcriptor() -> Transcriptor:
    """Devuelve el proveedor configurado. Falla con un mensaje claro si falta la clave."""
    clave = os.getenv("GROQ_API_KEY", "").strip()
    if not clave:
        raise ErrorTranscripcion("Falta GROQ_API_KEY en el archivo .env del servidor.")
    return TranscriptorGroq(clave=clave)

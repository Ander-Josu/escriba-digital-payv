"""Generación del borrador del PAyV a partir de una transcripción revisada.

La IA solo propone: el resultado es siempre un borrador que el profesional
revisa. Además del texto de cada campo, el modelo devuelve las frases de la
transcripción que lo respaldan (evidencias) y lo que queda pendiente de
confirmar. Después, el código comprueba que esas evidencias existen de verdad
en la transcripción y avisa de lo que no encaja.
"""

import json
import logging
import os
import re
import time
import unicodedata
from datetime import datetime
from typing import Protocol

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from src.payv_schema import CAMPOS_PAYV, ETIQUETAS_CAMPOS

registro = logging.getLogger("uvicorn.error")

URL_GROQ_CHAT = "https://api.groq.com/openai/v1/chat/completions"
MODELO_GROQ_TEXTO = os.getenv("GROQ_MODELO_TEXTO", "openai/gpt-oss-120b")

# Campos que no debe rellenar la IA: los pone el sistema o el profesional.
CAMPOS_DEL_SISTEMA = {"fechaElaboracion"}
CAMPOS_IA = [c for c in CAMPOS_PAYV if c not in CAMPOS_DEL_SISTEMA]
CAMPOS_DATOS_BASICOS = {
    "nombreCompleto", "comoQuiereQueLeLlamen", "fechaNacimiento", "edad",
    "idiomaPreferente", "unidadConvivencia", "profesionalReferencia",
}


class ErrorGeneracion(Exception):
    """Error controlado que se puede mostrar al usuario."""


# --- Esquema de la respuesta del modelo -------------------------------------

class CamposPAYV(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombreCompleto: str
    comoQuiereQueLeLlamen: str
    fechaNacimiento: str
    edad: str
    idiomaPreferente: str
    unidadConvivencia: str
    profesionalReferencia: str
    resumenHistoriaVida: str
    lugarNacimientoYOtrosLugaresImportantes: str
    familiaYPersonasImportantes: str
    trabajoYRolesSignificativos: str
    aficionesGustosIntereses: str
    fortalezasYCapacidades: str
    valoresEIdentidad: str


class EvidenciasPAYV(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombreCompleto: list[str]
    comoQuiereQueLeLlamen: list[str]
    fechaNacimiento: list[str]
    edad: list[str]
    idiomaPreferente: list[str]
    unidadConvivencia: list[str]
    profesionalReferencia: list[str]
    resumenHistoriaVida: list[str]
    lugarNacimientoYOtrosLugaresImportantes: list[str]
    familiaYPersonasImportantes: list[str]
    trabajoYRolesSignificativos: list[str]
    aficionesGustosIntereses: list[str]
    fortalezasYCapacidades: list[str]
    valoresEIdentidad: list[str]


class RespuestaModelo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    campos: CamposPAYV
    evidencias: EvidenciasPAYV
    pendientesDeConfirmar: list[str] = Field(
        description="Información aportada por otras personas o dudosa, que hay que confirmar con la persona."
    )
    noMencionado: list[str] = Field(description="Apartados del PAyV sobre los que no hay información.")
    propuestasDelEquipo: list[str] = Field(
        description="Propuestas, planes o acuerdos del profesional o del equipo (no son palabras de la persona)."
    )


def _esquema_estricto(modelo: type[BaseModel]) -> dict:
    """JSON Schema con todos los campos obligatorios, sin campos extra y sin referencias ($ref)."""
    esquema = modelo.model_json_schema()
    definiciones = esquema.pop("$defs", {})

    def resolver(nodo):
        if isinstance(nodo, dict):
            if "$ref" in nodo:
                return resolver(dict(definiciones[nodo["$ref"].split("/")[-1]]))
            return {clave: resolver(valor) for clave, valor in nodo.items()}
        if isinstance(nodo, list):
            return [resolver(valor) for valor in nodo]
        return nodo

    esquema = resolver(esquema)

    def ajustar(nodo):
        if isinstance(nodo, dict):
            nodo.pop("title", None)
            if nodo.get("type") == "object" and "properties" in nodo:
                nodo["required"] = list(nodo["properties"].keys())
                nodo["additionalProperties"] = False
            for valor in nodo.values():
                ajustar(valor)
        elif isinstance(nodo, list):
            for valor in nodo:
                ajustar(valor)

    ajustar(esquema)
    return esquema


# --- Instrucciones para el modelo -------------------------------------------

def _descripcion_campos() -> str:
    return "\n".join(f"- {campo}: {ETIQUETAS_CAMPOS[campo]}" for campo in CAMPOS_IA)


INSTRUCCIONES = f"""Eres un asistente documental para residencias de personas mayores que trabajan con
el modelo de Atención Centrada en la Persona. Recibirás la transcripción revisada de una
conversación o de un dictado profesional sobre una persona usuaria. Tu tarea es proponer un
BORRADOR del Plan de Atención y Vida (PAyV), que después revisará un profesional.

REGLAS DE FIDELIDAD (las más importantes):
1. Usa solo información que aparezca en la transcripción. No inventes ni completes nada:
   ni preferencias, ni diagnósticos, ni capacidades, ni relaciones, ni fechas, ni datos personales.
   Tampoco deduzcas hechos que no se dicen (por ejemplo, de "soy viuda" no escribas "me casé").
2. Si un apartado no tiene información, déjalo como cadena vacía "" y añádelo a "noMencionado".
3. No conviertas observaciones en diagnósticos ni emitas juicios clínicos o de valor.
4. No transformes preferencias en órdenes ni añadas recomendaciones de cuidado.

VOZ Y FUENTES:
5. Redacta cada apartado con frases completas en primera persona, como si hablara la propia
   persona usuaria (por ejemplo: "Nací en Zeanuri.", "Me gusta levantarme a las nueve.").
   Un dictado profesional en tercera persona ("le gusta...", "su sobrina la visita...") se
   redacta igualmente en primera persona y SIN atribuirlo a nadie
   (por ejemplo: "Mi sobrina Nerea suele visitarme los jueves.").
6. Solo cuando la transcripción diga EXPRESAMENTE que una información la aporta otra persona
   (por ejemplo: "su sobrina nos ha dicho que...", "según su hijo..."), mantén la primera persona
   pero indica quién lo cuenta ("Mi sobrina Nerea cuenta que antes disfrutaba de la música de los
   años sesenta.") y añade ese dato a "pendientesDeConfirmar". Nunca atribuyas una información a
   alguien que en la transcripción no la ha dicho.
7. Si se dice expresamente que algo está pendiente de preguntar o confirmar, añádelo a
   "pendientesDeConfirmar" y no lo presentes como seguro.
7b. Si la persona y su familia expresan deseos distintos (por ejemplo, la hija quiere que participe
   en más actividades y ella prefiere grupos pequeños), recoge en el apartado lo que dice la
   persona y añade la discrepancia a "pendientesDeConfirmar". Nunca presentes el deseo de la
   familia como si fuera el de la persona.
7c. Las propuestas, planes o acuerdos del profesional o del equipo ("me gustaría hablar con
   fisioterapia", "lo comentaremos en la reunión de equipo") NO son palabras de la persona: no los
   pongas en ningún apartado; recógelos en "propuestasDelEquipo", en tercera persona y fieles al texto.
8. En una conversación con varias voces sin identificar, deduce por el contexto quién habla.
   Si no está claro quién dijo algo, o una respuesta es ambigua (por ejemplo, "bueno" ante una
   pregunta que sugiere la respuesta), añádelo a "pendientesDeConfirmar".

COMPLETITUD Y UBICACIÓN:
9. No omitas ninguna información de la transcripción que hable de la persona: cada dato debe
   quedar recogido en el apartado más adecuado. Los deseos y lo que quiere mantener en su vida
   (personas, lugares, actividades) son especialmente importantes.
9b. Coloca cada dato en UN solo apartado, siguiendo esta guía:
   - resumenHistoriaVida: su trayectoria vital (origen, etapas, hechos importantes del pasado).
     No pongas aquí preferencias ni rutinas actuales.
   - lugarNacimientoYOtrosLugaresImportantes: frases completas ("Nací en Zeanuri."), incluidos
     los lugares que quiere volver a visitar o que tienen un significado especial para ella, y lo
     que siente por ellos ("Echo de menos mi casa.").
   - familiaYPersonasImportantes: personas, vínculos y relaciones que quiere mantener o recuperar,
     y los sentimientos que expresa hacia ellas (por ejemplo, la tristeza al recordar a alguien).
   - trabajoYRolesSignificativos: trabajos, oficios y roles.
   - aficionesGustosIntereses: aficiones, gustos y también las preferencias y rutinas del día a
     día (horarios, comidas, aseo, descanso, dónde y con quién le gusta estar), y las ilusiones o
     cosas que le gustaría aprender o hacer.
   - fortalezasYCapacidades: lo que puede hacer o decidir, y también las dificultades, los apoyos
     que utiliza y los miedos relacionados ("Me cuesta caminar por el dolor de rodillas y tengo
     miedo a caerme."). Recoge todo lo que se diga, sin resumirlo de más.
   - valoresEIdentidad: SOLO valores, creencias y prácticas religiosas, y cómo quiere ser tratada,
     incluidas sus preferencias sobre intimidad y dignidad en los cuidados (por ejemplo, quién
     prefiere que le atienda en el aseo). Estas preferencias nunca deben omitirse. No repitas aquí
     rutinas, horarios ni el idioma, que ya tienen su apartado.
   Un gusto o afición que cuenta otra persona va igualmente en aficionesGustosIntereses
   (con la indicación de quién lo cuenta), no en la historia de vida ni en familia.
   Solo "resumenHistoriaVida" puede resumir hechos que aparezcan también en otros apartados.

EVIDENCIAS:
10. Para cada apartado con contenido, copia en "evidencias" uno o varios fragmentos LITERALES
   de la transcripción que lo respalden, sin cambiar ninguna palabra.
11. Si un apartado está vacío, su lista de evidencias debe estar vacía.

DATOS BÁSICOS:
12. "nombreCompleto": el nombre de la persona tal como aparece, aunque sea solo el nombre de pila
    y aunque parezca mal transcrito (el profesional lo corregirá). Nunca lo dejes vacío si se nombra. "comoQuiereQueLeLlamen": solo si se dice
    expresamente cómo quiere que la llamen; si no, "".
13. "edad": solo el número, si se menciona. "fechaNacimiento" y "profesionalReferencia": solo si
    se mencionan expresamente.

Apartados:
{_descripcion_campos()}
"""


# --- Comprobaciones posteriores (no dependen del modelo) --------------------

def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9ñ ]+", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def _frases(texto: str) -> list[str]:
    return [f.strip() for f in re.split(r"(?<=[.!?;])\s+|\n+", texto) if f.strip()]


PALABRAS_VACIAS = {
    "bueno", "estado", "hablando", "comenta", "comentado", "dicho", "dice", "tambien", "nosotros",
    "nuestro", "nuestra", "aunque", "porque", "pero", "para", "sobre", "esta", "este", "esto",
    "como", "cuando", "donde", "muy", "mas", "hoy", "ella", "ellos", "unas", "unos", "algo",
}


def _palabras(texto: str) -> set[str]:
    """Raíces de las palabras significativas (5 primeras letras), para tolerar cambios de persona verbal."""
    return {p[:5] for p in _normalizar(texto).split() if len(p) > 3 and p not in PALABRAS_VACIAS}


def comprobar_omisiones(
    transcripcion: str, evidencias: dict, umbral: float = 0.5, otros_textos: list[str] | None = None
) -> list[str]:
    """Avisa de frases de la transcripción que no respalda ninguna evidencia ni otra lista.

    Una frase se considera recogida si al menos la mitad de sus palabras significativas
    aparecen en alguna evidencia (o en pendientes y propuestas del equipo).
    Las frases muy cortas no se comprueban.
    """
    palabras_evidencias = set()
    for fragmentos in evidencias.values():
        for fragmento in fragmentos:
            palabras_evidencias |= _palabras(fragmento)
    for texto in otros_textos or []:
        palabras_evidencias |= _palabras(texto)
    avisos = []
    for frase in _frases(transcripcion):
        palabras = _palabras(frase)
        if len(palabras) < 3:
            continue
        cubiertas = len(palabras & palabras_evidencias) / len(palabras)
        if cubiertas < umbral:
            avisos.append(f"Posible omisión: «{frase}» no parece recogida en ningún apartado.")
    return avisos


def comprobar_contenido_reflejado(campos: dict, evidencias: dict, umbral: float = 0.5) -> list[str]:
    """Avisa si una frase citada como respaldo no se refleja en el texto del apartado.

    Detecta el caso en que la IA cita una frase completa pero solo recoge parte de ella
    (por ejemplo, cita "le cuesta caminar por el dolor de rodillas y tiene miedo a caerse.
    Utiliza andador" y en el texto solo pone "Utilizo andador").
    """
    avisos = []
    for campo in CAMPOS_IA:
        if campo in CAMPOS_DATOS_BASICOS:  # campos de una o dos palabras
            continue
        texto = _palabras(campos.get(campo) or "")
        if not texto:
            continue
        for fragmento in evidencias.get(campo, []):
            palabras = _palabras(fragmento)
            if len(palabras) < 3:
                continue
            if len(palabras & texto) / len(palabras) < umbral:
                avisos.append(
                    f"«{ETIQUETAS_CAMPOS[campo]}»: parte de «{fragmento.strip()}» no aparece en el texto del apartado."
                )
    return avisos


def comprobar_duplicados(campos: dict) -> list[str]:
    """Avisa si el mismo texto aparece en dos apartados (salvo el resumen de historia de vida)."""
    avisos = []
    vistos: dict[str, str] = {}
    for campo in CAMPOS_IA:
        if campo == "resumenHistoriaVida":
            continue
        for frase in _frases(campos.get(campo) or ""):
            clave = _normalizar(frase)
            if len(clave.split()) < 4:
                continue
            if clave in vistos and vistos[clave] != campo:
                avisos.append(
                    f"Dato repetido en «{ETIQUETAS_CAMPOS[vistos[clave]]}» y «{ETIQUETAS_CAMPOS[campo]}»: «{frase}»."
                )
            vistos.setdefault(clave, campo)
    return avisos


def comprobar_evidencias(transcripcion: str, campos: dict, evidencias: dict) -> list[str]:
    """Devuelve avisos para el profesional sobre campos y evidencias sospechosos."""
    avisos = []
    base = _normalizar(transcripcion)
    for campo in CAMPOS_IA:
        etiqueta = ETIQUETAS_CAMPOS[campo]
        contenido = (campos.get(campo) or "").strip()
        fragmentos = [f for f in evidencias.get(campo, []) if f.strip()]
        if contenido and not fragmentos:
            avisos.append(f"«{etiqueta}» tiene contenido pero ninguna frase de la transcripción que lo respalde.")
        for fragmento in fragmentos:
            if _normalizar(fragmento) not in base:
                avisos.append(f"«{etiqueta}»: la evidencia «{fragmento}» no aparece literalmente en la transcripción.")
    return avisos


# --- Proveedores ------------------------------------------------------------

class Generador(Protocol):
    def generar(self, transcripcion: str) -> RespuestaModelo: ...


class GeneradorGroq:
    """Modelo de lenguaje en Groq con salida JSON validada por esquema."""

    def __init__(self, clave: str, modelo: str = MODELO_GROQ_TEXTO, timeout: float = 120):
        self.clave = clave
        self.modelo = modelo
        self.timeout = timeout

    # Modos de salida, de más a menos estricto. Si Groq rechaza uno (p. ej. 400
    # json_validate_failed), se prueba el siguiente. Pydantic valida siempre el resultado.
    MODOS = ("estricto", "flexible", "json_simple")

    def _peticion(self, transcripcion: str, modo: str) -> dict:
        esquema = _esquema_estricto(RespuestaModelo)
        instrucciones = INSTRUCCIONES
        if modo == "json_simple":
            formato = {"type": "json_object"}
            instrucciones += (
                "\n\nResponde SOLO con un objeto JSON que siga exactamente este esquema:\n"
                + json.dumps(esquema, ensure_ascii=False)
            )
        else:
            formato = {
                "type": "json_schema",
                "json_schema": {"name": "borrador_payv", "strict": modo == "estricto", "schema": esquema},
            }
        cuerpo = {
            "model": self.modelo,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": instrucciones},
                {"role": "user", "content": f"TRANSCRIPCIÓN:\n\n{transcripcion}"},
            ],
            "response_format": formato,
        }
        # Plan gratuito de Groq: 8.000 tokens por minuto. Se limita el razonamiento interno
        # y la longitud de la respuesta para que cada borrador quepa holgadamente.
        cuerpo["max_completion_tokens"] = 3500
        if self.modelo.startswith("openai/gpt-oss"):
            cuerpo["reasoning_effort"] = "low"
        return cuerpo

    @staticmethod
    def _motivo_error(respuesta: httpx.Response) -> str:
        """Extrae el motivo del error de Groq sin incluir contenido de la transcripción."""
        try:
            error = respuesta.json().get("error", {})
            return f"{error.get('code') or error.get('type') or 'error'}: {str(error.get('message', ''))[:200]}"
        except (ValueError, AttributeError):
            return "respuesta sin detalle"

    def generar(self, transcripcion: str) -> RespuestaModelo:
        ultimo_error = "respuesta no válida"
        for modo in self.MODOS:
            try:
                respuesta = httpx.post(
                    URL_GROQ_CHAT,
                    headers={"Authorization": f"Bearer {self.clave}"},
                    json=self._peticion(transcripcion, modo),
                    timeout=self.timeout,
                )
            except httpx.TimeoutException as error:
                raise ErrorGeneracion("El servicio de IA ha tardado demasiado en responder.") from error
            except httpx.HTTPError as error:
                raise ErrorGeneracion("No se pudo conectar con el servicio de IA.") from error

            if respuesta.status_code == 401:
                raise ErrorGeneracion("La clave del servicio de IA no es válida.")
            if respuesta.status_code == 429:
                raise ErrorGeneracion("Se ha alcanzado el límite gratuito del servicio de IA. Espera unos minutos.")
            if respuesta.status_code != 200:
                ultimo_error = f"HTTP {respuesta.status_code}"
                registro.warning("Generación PAyV, modo %s: HTTP %s — %s", modo, respuesta.status_code, self._motivo_error(respuesta))
                continue

            try:
                contenido = respuesta.json()["choices"][0]["message"]["content"]
                resultado = RespuestaModelo.model_validate(json.loads(contenido))
            except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError) as error:
                ultimo_error = type(error).__name__
                registro.warning("Generación PAyV, modo %s: respuesta no válida (%s)", modo, ultimo_error)
                continue
            if modo != "estricto":
                registro.info("Generación PAyV resuelta en modo %s", modo)
            return resultado

        raise ErrorGeneracion(f"La IA no devolvió un borrador válido ({ultimo_error}). Inténtalo de nuevo.")


def obtener_generador() -> Generador:
    clave = os.getenv("GROQ_API_KEY", "").strip()
    if not clave:
        raise ErrorGeneracion("Falta GROQ_API_KEY en el archivo .env del servidor.")
    return GeneradorGroq(clave=clave)


# --- Orquestación -----------------------------------------------------------

def generar_borrador(transcripcion: str, generador: Generador) -> dict:
    """Genera el borrador completo listo para la pantalla de revisión."""
    inicio = time.perf_counter()
    respuesta = generador.generar(transcripcion)
    campos = respuesta.campos.model_dump()
    evidencias = respuesta.evidencias.model_dump()

    payv = {campo: (campos.get(campo) or "").strip() for campo in CAMPOS_IA}
    payv["fechaElaboracion"] = datetime.now().strftime("%d/%m/%Y")

    return {
        "estado": "borrador",
        "payv": payv,
        "evidencias": evidencias,
        "pendientesDeConfirmar": [p.strip() for p in respuesta.pendientesDeConfirmar if p.strip()],
        "noMencionado": [ETIQUETAS_CAMPOS.get(n.strip(), n.strip()) for n in respuesta.noMencionado if n.strip()],
        "propuestasDelEquipo": [p.strip() for p in respuesta.propuestasDelEquipo if p.strip()],
        "avisos": comprobar_evidencias(transcripcion, campos, evidencias)
        + comprobar_contenido_reflejado(campos, evidencias)
        + comprobar_omisiones(
            transcripcion, evidencias, otros_textos=respuesta.pendientesDeConfirmar + respuesta.propuestasDelEquipo
        )
        + comprobar_duplicados(campos),
        "segundosProceso": round(time.perf_counter() - inicio, 1),
        "modelo": getattr(generador, "modelo", "desconocido"),
    }

"""Schema helpers for the Plan de Atención y Vida form."""

from datetime import datetime
import re
import unicodedata

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


CAMPOS_PAYV = [
    "nombreCompleto",
    "comoQuiereQueLeLlamen",
    "fechaNacimiento",
    "edad",
    "idiomaPreferente",
    "unidadConvivencia",
    "profesionalReferencia",
    "fechaElaboracion",
    "resumenHistoriaVida",
    "lugarNacimientoYOtrosLugaresImportantes",
    "familiaYPersonasImportantes",
    "trabajoYRolesSignificativos",
    "aficionesGustosIntereses",
    "fortalezasYCapacidades",
    "valoresEIdentidad",
]

ETIQUETAS_CAMPOS = {
    "nombreCompleto": "Nombre completo",
    "comoQuiereQueLeLlamen": "Cómo quiere que le llamen",
    "fechaNacimiento": "Fecha de nacimiento",
    "edad": "Edad",
    "idiomaPreferente": "Idioma preferente",
    "unidadConvivencia": "Unidad de convivencia",
    "profesionalReferencia": "Profesional de referencia",
    "fechaElaboracion": "Fecha de elaboración",
    "resumenHistoriaVida": "Resumen de historia de vida",
    "lugarNacimientoYOtrosLugaresImportantes": "Lugares importantes para mí",
    "familiaYPersonasImportantes": "Familia y personas importantes",
    "trabajoYRolesSignificativos": "Trabajo, roles y experiencias significativas",
    "aficionesGustosIntereses": "Aficiones, gustos e intereses",
    "fortalezasYCapacidades": "Fortalezas y capacidades",
    "valoresEIdentidad": "Valores e identidad",
}


class InformePAYV(BaseModel):
    """Validated flat structure used by the current PAyV PDF template."""

    model_config = ConfigDict(extra="ignore")

    nombreCompleto: str = ""
    comoQuiereQueLeLlamen: str = ""
    fechaNacimiento: str = ""
    edad: str = ""
    idiomaPreferente: str = ""
    unidadConvivencia: str = ""
    profesionalReferencia: str = ""
    fechaElaboracion: str = ""
    resumenHistoriaVida: str = ""
    lugarNacimientoYOtrosLugaresImportantes: str = ""
    familiaYPersonasImportantes: str = ""
    trabajoYRolesSignificativos: str = ""
    aficionesGustosIntereses: str = ""
    fortalezasYCapacidades: str = ""
    valoresEIdentidad: str = ""

    @model_validator(mode="before")
    @classmethod
    def normalizar_claves(cls, valor):
        if not isinstance(valor, dict):
            return valor
        def clave(texto):
            texto = unicodedata.normalize("NFKD", str(texto))
            return re.sub(r"[^a-z0-9]", "", texto.encode("ascii", "ignore").decode().lower())
        aliases = {clave(campo): campo for campo in CAMPOS_PAYV}
        aliases.update({clave(etiqueta): campo for campo, etiqueta in ETIQUETAS_CAMPOS.items()})
        datos = {aliases.get(clave(k), k): v for k, v in valor.items()}
        datos.update({k: v for k, v in valor.items() if k in CAMPOS_PAYV})
        if valor and not any(k in datos for k in CAMPOS_PAYV):
            raise ValueError("El JSON no contiene ningún campo PAyV reconocido.")
        return datos

    @field_validator("*", mode="before")
    @classmethod
    def convertir_a_texto(cls, valor):
        """The PDF form expects strings, even when the model returns numbers."""
        if valor is None:
            return ""
        if isinstance(valor, (dict, list, bool)):
            raise ValueError("Se esperaba texto o un número, no una estructura anidada ni un booleano.")
        return str(valor)


def validar_informe_payv(informe: dict) -> dict:
    """Validate model output and return a complete PAyV dict."""
    modelo = InformePAYV.model_validate(informe)
    datos = modelo.model_dump()

    if not datos["fechaElaboracion"].strip():
        datos["fechaElaboracion"] = datetime.now().strftime("%d/%m/%Y")

    return datos


def normalizar_informe_payv(informe: dict) -> dict:
    """Return a flat dict with all PAyV fields as strings."""
    return validar_informe_payv(informe)


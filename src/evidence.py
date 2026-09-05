"""Evidence traceability helpers for generated PAyV fields."""

from datetime import datetime

from src.payv_schema import CAMPOS_PAYV, ETIQUETAS_CAMPOS, normalizar_informe_payv


def _normalizar_lista_evidencias(valor) -> list[str]:
    """Convert model evidence output into a clean list of snippets."""
    if valor is None:
        return []

    if isinstance(valor, str):
        valores = [valor]
    elif isinstance(valor, list):
        valores = valor
    else:
        valores = [str(valor)]

    return [
        str(item).strip()
        for item in valores
        if str(item).strip()
    ]


def extraer_evidencias(informe_modelo: dict) -> dict[str, list[str]]:
    """
    Extract field-level evidence returned by the model.

    Expected shape:
    {
      "evidencias": {
        "campoPayv": ["fragmento literal o casi literal"]
      }
    }
    """
    evidencias_raw = informe_modelo.get("evidencias", {})
    if not isinstance(evidencias_raw, dict):
        evidencias_raw = {}

    evidencias = {}
    for campo in CAMPOS_PAYV:
        evidencias[campo] = _normalizar_lista_evidencias(evidencias_raw.get(campo))

    return evidencias


def crear_registro_trazabilidad(
    informe_payv: dict,
    evidencias: dict[str, list[str]],
    texto_transcrito: str,
    modo_estructuracion: str,
) -> dict:
    """Create a complete traceability record for audit and review."""
    datos = normalizar_informe_payv(informe_payv)

    return {
        "metadata": {
            "fechaRegistro": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "modoEstructuracion": modo_estructuracion,
            "tipo": "payv_con_evidencias",
        },
        "payv": datos,
        "evidencias": evidencias,
        "transcripcionRevisada": texto_transcrito,
    }


def campos_con_evidencia(evidencias: dict[str, list[str]]) -> list[str]:
    """Return fields that have at least one evidence snippet."""
    return [
        campo for campo, fragmentos in evidencias.items()
        if fragmentos
    ]


def etiquetas_campos_evidencia(campos: list[str]) -> list[str]:
    """Return human-readable labels for evidence fields."""
    return [ETIQUETAS_CAMPOS.get(campo, campo) for campo in campos]

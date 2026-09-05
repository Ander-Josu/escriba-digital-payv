"""Quality checks for generated PAyV reports."""

from src.payv_schema import CAMPOS_PAYV, ETIQUETAS_CAMPOS, normalizar_informe_payv


CAMPOS_BASICOS = [
    "nombreCompleto",
    "comoQuiereQueLeLlamen",
    "fechaNacimiento",
    "edad",
    "idiomaPreferente",
    "unidadConvivencia",
    "profesionalReferencia",
    "fechaElaboracion",
]

CAMPOS_NARRATIVOS = [
    "resumenHistoriaVida",
    "lugarNacimientoYOtrosLugaresImportantes",
    "familiaYPersonasImportantes",
    "trabajoYRolesSignificativos",
    "aficionesGustosIntereses",
    "fortalezasYCapacidades",
    "valoresEIdentidad",
]

CAMPOS_RECOMENDADOS = [
    "comoQuiereQueLeLlamen",
    "edad",
    "resumenHistoriaVida",
    "familiaYPersonasImportantes",
    "aficionesGustosIntereses",
    "valoresEIdentidad",
]


def _esta_completo(valor: str) -> bool:
    return bool(str(valor or "").strip())


def evaluar_calidad_payv(informe: dict) -> dict:
    """Compute practical quality indicators for a generated PAyV report."""
    datos = normalizar_informe_payv(informe)

    campos_completos = [
        campo for campo in CAMPOS_PAYV
        if _esta_completo(datos.get(campo, ""))
    ]
    campos_vacios = [
        campo for campo in CAMPOS_PAYV
        if not _esta_completo(datos.get(campo, ""))
    ]
    recomendados_vacios = [
        campo for campo in CAMPOS_RECOMENDADOS
        if not _esta_completo(datos.get(campo, ""))
    ]

    narrativos_contenido = [
        campo for campo in CAMPOS_NARRATIVOS
        if len(datos.get(campo, "").strip()) >= 40
    ]
    narrativos_breves = [
        campo for campo in CAMPOS_NARRATIVOS
        if 0 < len(datos.get(campo, "").strip()) < 40
    ]

    total_campos = len(CAMPOS_PAYV)
    total_narrativos = len(CAMPOS_NARRATIVOS)

    advertencias = []
    if recomendados_vacios:
        advertencias.append("Faltan campos recomendados para una revision completa.")
    if narrativos_breves:
        advertencias.append("Hay campos narrativos con contenido muy breve.")
    if len(campos_completos) / total_campos < 0.5:
        advertencias.append("El PAyV tiene menos de la mitad de campos completados.")

    return {
        "total_campos": total_campos,
        "campos_completos": len(campos_completos),
        "campos_vacios": len(campos_vacios),
        "porcentaje_completitud": round(len(campos_completos) / total_campos * 100, 1),
        "narrativos_con_contenido": len(narrativos_contenido),
        "total_narrativos": total_narrativos,
        "porcentaje_narrativo": round(
            len(narrativos_contenido) / total_narrativos * 100,
            1,
        ),
        "campos_vacios_detalle": campos_vacios,
        "recomendados_vacios": recomendados_vacios,
        "narrativos_breves": narrativos_breves,
        "advertencias": advertencias,
    }


def etiquetas_campos(campos: list[str]) -> list[str]:
    """Return human-readable field labels."""
    return [ETIQUETAS_CAMPOS.get(campo, campo) for campo in campos]


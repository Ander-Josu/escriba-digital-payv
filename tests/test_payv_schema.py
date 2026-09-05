from pydantic import ValidationError

from src.payv_schema import CAMPOS_PAYV, normalizar_informe_payv


def test_normalizar_informe_completa_campos_faltantes():
    informe = {
        "nombreCompleto": "Maria Lopez",
        "edad": 87,
        "campoNoUsado": "valor extra",
    }

    normalizado = normalizar_informe_payv(informe)

    assert set(normalizado) == set(CAMPOS_PAYV)
    assert normalizado["nombreCompleto"] == "Maria Lopez"
    assert normalizado["edad"] == "87"
    assert normalizado["fechaElaboracion"]


def test_normalizar_informe_convierte_none_a_cadena_vacia():
    normalizado = normalizar_informe_payv({"nombreCompleto": None})

    assert normalizado["nombreCompleto"] == ""


def test_normalizar_informe_rechaza_entrada_no_dict():
    try:
        normalizar_informe_payv("no es un diccionario")
    except ValidationError:
        return

    raise AssertionError("Se esperaba un ValidationError")

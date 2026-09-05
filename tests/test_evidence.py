from src.evidence import (
    campos_con_evidencia,
    crear_registro_trazabilidad,
    extraer_evidencias,
)


def test_extraer_evidencias_normaliza_campos_y_listas():
    informe = {
        "evidencias": {
            "edad": "Tiene 96 anos.",
            "familiaYPersonasImportantes": ["Recuerda a su marido."],
            "campoInexistente": ["No debe aparecer."],
        }
    }

    evidencias = extraer_evidencias(informe)

    assert evidencias["edad"] == ["Tiene 96 anos."]
    assert evidencias["familiaYPersonasImportantes"] == ["Recuerda a su marido."]
    assert "campoInexistente" not in evidencias
    assert evidencias["nombreCompleto"] == []


def test_crear_registro_trazabilidad_incluye_metadata_payv_y_transcripcion():
    registro = crear_registro_trazabilidad(
        {"edad": "96"},
        {"edad": ["Tiene 96 anos."]},
        "Texto revisado",
        "API de OpenAI",
    )

    assert registro["metadata"]["tipo"] == "payv_con_evidencias"
    assert registro["metadata"]["modoEstructuracion"] == "API de OpenAI"
    assert registro["payv"]["edad"] == "96"
    assert registro["evidencias"]["edad"] == ["Tiene 96 anos."]
    assert registro["transcripcionRevisada"] == "Texto revisado"


def test_campos_con_evidencia_detecta_campos_no_vacios():
    campos = campos_con_evidencia({"edad": ["Tiene 96 anos."], "nombreCompleto": []})

    assert campos == ["edad"]

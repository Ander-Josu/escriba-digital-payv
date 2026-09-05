from docx import Document

from src.docx_writer import generar_docx_payv


def test_generar_docx_payv_crea_documento_revisable(tmp_path):
    informe = {
        "comoQuiereQueLeLlamen": "Mariloli",
        "edad": "96",
        "resumenHistoriaVida": "Recuerda con carino a su marido y las flores de primavera.",
        "familiaYPersonasImportantes": "Su marido fue una persona importante.",
        "valoresEIdentidad": "Valora el carino y los detalles sencillos.",
    }

    ruta_docx = generar_docx_payv(informe, tmp_path)

    assert ruta_docx.exists()
    assert ruta_docx.suffix == ".docx"

    documento = Document(ruta_docx)
    textos = [p.text for p in documento.paragraphs if p.text.strip()]

    assert "Plan de Atención y Vida" in textos
    assert any("Revisión profesional" in texto for texto in textos)
    assert len(documento.tables) >= 2


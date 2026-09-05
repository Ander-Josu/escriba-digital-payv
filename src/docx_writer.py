"""DOCX generation helpers for professional PAyV review."""

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from src.payv_schema import ETIQUETAS_CAMPOS, normalizar_informe_payv


SECCIONES_NARRATIVAS = [
    "resumenHistoriaVida",
    "lugarNacimientoYOtrosLugaresImportantes",
    "familiaYPersonasImportantes",
    "trabajoYRolesSignificativos",
    "aficionesGustosIntereses",
    "fortalezasYCapacidades",
    "valoresEIdentidad",
]

DATOS_BASICOS = [
    "nombreCompleto",
    "comoQuiereQueLeLlamen",
    "fechaNacimiento",
    "edad",
    "idiomaPreferente",
    "unidadConvivencia",
    "profesionalReferencia",
    "fechaElaboracion",
]


def _configurar_documento(documento: Document) -> None:
    """Set page geometry and base typography."""
    section = documento.sections[0]
    section.top_margin = Inches(0.8)
    section.bottom_margin = Inches(0.8)
    section.left_margin = Inches(0.9)
    section.right_margin = Inches(0.9)

    styles = documento.styles
    normal = styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.08

    for style_name, size in [
        ("Title", 18),
        ("Heading 1", 14),
        ("Heading 2", 12),
    ]:
        style = styles[style_name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True


def _agregar_metadatos(documento: Document, datos: dict) -> None:
    """Add title and document context."""
    titulo = documento.add_paragraph()
    titulo.style = "Title"
    titulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    titulo.add_run("Plan de Atención y Vida")

    subtitulo = documento.add_paragraph()
    subtitulo.alignment = WD_ALIGN_PARAGRAPH.CENTER
    subtitulo.add_run("Borrador revisable generado a partir de entrevista").italic = True

    aviso = documento.add_paragraph()
    aviso.add_run("Aviso de uso: ").bold = True
    aviso.add_run(
        "este documento es un borrador de apoyo. Debe revisarse y consensuarse "
        "con la persona, familia/personas allegadas y equipo profesional."
    )

    fecha = datos.get("fechaElaboracion", "")
    if fecha:
        parrafo_fecha = documento.add_paragraph()
        parrafo_fecha.add_run("Fecha de elaboración: ").bold = True
        parrafo_fecha.add_run(fecha)


def _agregar_tabla_datos_basicos(documento: Document, datos: dict) -> None:
    """Add compact key-value table for identification data."""
    documento.add_heading("Datos básicos", level=1)

    tabla = documento.add_table(rows=0, cols=2)
    tabla.style = "Table Grid"
    tabla.autofit = True

    for campo in DATOS_BASICOS:
        valor = datos.get(campo, "").strip()
        if not valor:
            continue

        fila = tabla.add_row().cells
        fila[0].text = ETIQUETAS_CAMPOS[campo]
        fila[1].text = valor

        for paragraph in fila[0].paragraphs:
            for run in paragraph.runs:
                run.bold = True

    if not tabla.rows:
        documento.add_paragraph("No se han completado datos básicos.")


def _agregar_secciones_narrativas(documento: Document, datos: dict) -> None:
    """Add one prose section per PAyV narrative field."""
    documento.add_heading("Contenido del PAyV", level=1)

    for campo in SECCIONES_NARRATIVAS:
        valor = datos.get(campo, "").strip()
        if not valor:
            continue

        documento.add_heading(ETIQUETAS_CAMPOS[campo], level=2)
        documento.add_paragraph(valor)


def _agregar_espacio_revision(documento: Document) -> None:
    """Add a professional review area at the end of the document."""
    documento.add_page_break()
    documento.add_heading("Revisión profesional", level=1)
    documento.add_paragraph(
        "Espacio para observaciones, correcciones y acuerdos tras la revisión."
    )

    tabla = documento.add_table(rows=4, cols=2)
    tabla.style = "Table Grid"
    encabezados = ["Aspecto revisado", "Observaciones / acuerdos"]

    for idx, texto in enumerate(encabezados):
        celda = tabla.rows[0].cells[idx]
        celda.text = texto
        for paragraph in celda.paragraphs:
            for run in paragraph.runs:
                run.bold = True

    for row in tabla.rows[1:]:
        row.cells[0].text = ""
        row.cells[1].text = ""

    documento.add_paragraph()
    firmas = documento.add_table(rows=2, cols=3)
    firmas.style = "Table Grid"
    for idx, texto in enumerate(["Persona", "Familia / allegados", "Profesional"]):
        firmas.rows[0].cells[idx].text = texto
    for celda in firmas.rows[1].cells:
        celda.text = "\n\nFirma / fecha"


def generar_docx_payv(informe: dict, carpeta_informes_docx: Path) -> Path:
    """Generate a review-friendly DOCX from validated PAyV data."""
    datos = normalizar_informe_payv(informe)
    carpeta_informes_docx.mkdir(parents=True, exist_ok=True)

    documento = Document()
    _configurar_documento(documento)
    _agregar_metadatos(documento, datos)
    _agregar_tabla_datos_basicos(documento, datos)
    _agregar_secciones_narrativas(documento, datos)
    _agregar_espacio_revision(documento)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta_docx = carpeta_informes_docx / f"payv_revision_{timestamp}.docx"
    documento.save(ruta_docx)

    return ruta_docx


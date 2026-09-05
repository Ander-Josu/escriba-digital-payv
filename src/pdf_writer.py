"""PDF form generation helpers."""

from datetime import datetime
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from src.payv_schema import normalizar_informe_payv


def preparar_datos_pdf(informe: dict) -> dict:
    """Prepare reviewed data before filling the editable PDF."""
    return normalizar_informe_payv(informe)


def mostrar_campos_pdf(plantilla_pdf: Path) -> list:
    """Return the editable field names detected in the PDF template."""
    reader = PdfReader(str(plantilla_pdf))
    campos = reader.get_fields()

    if not campos:
        return []

    return list(campos.keys())


def rellenar_pdf_editable(
    plantilla_pdf: Path,
    datos: dict,
    carpeta_informes_pdf: Path,
) -> Path:
    """Fill the editable PDF template and save a completed PDF."""
    if not plantilla_pdf.exists():
        raise FileNotFoundError(f"No se encontro la plantilla PDF: {plantilla_pdf}")

    carpeta_informes_pdf.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    salida_pdf = carpeta_informes_pdf / f"payv_streamlit_cumplimentado_{timestamp}.pdf"

    reader = PdfReader(str(plantilla_pdf))
    writer = PdfWriter()

    writer.clone_reader_document_root(reader)
    writer.set_need_appearances_writer(True)

    for page in writer.pages:
        writer.update_page_form_field_values(page, datos, auto_regenerate=True)

    with open(salida_pdf, "wb") as f:
        writer.write(f)

    return salida_pdf

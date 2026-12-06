"""Generación del PDF del PAyV a partir de la plantilla editable del proyecto.

El PDF se genera en memoria y se entrega al navegador: no se guarda en el servidor.

La plantilla limita cada campo a 100 caracteres (/MaxLen) y usa letra de 12 puntos.
Al generar el PDF se quita ese límite y, si el texto no cabe en su recuadro, se
reduce el tamaño de letra hasta un mínimo legible. La plantilla original no se modifica.
"""

import io
import math
import re
import unicodedata
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject, TextStringObject

from src.payv_schema import normalizar_informe_payv

PLANTILLA_PDF = Path(__file__).resolve().parents[1] / "templates" / "Proyecto_PAyV.pdf"
TAMANO_LETRA_MAXIMO = 12
TAMANO_LETRA_MINIMO = 9
ANCHO_MEDIO_CARACTER = 0.5  # ancho medio de un carácter en Helvetica, en proporción al tamaño
INTERLINEADO = 1.2
ES_MULTILINEA = 1 << 12


def _cabe(texto: str, ancho: float, alto: float, tamano: float, multilinea: bool) -> bool:
    """Estimación de si el texto cabe en el recuadro con un tamaño de letra dado."""
    caracteres_por_linea = max(1, int((ancho - 4) / (tamano * ANCHO_MEDIO_CARACTER)))
    if not multilinea:
        return len(texto) <= caracteres_por_linea
    lineas = sum(max(1, math.ceil(len(parrafo) / caracteres_por_linea)) for parrafo in texto.split("\n"))
    return lineas * tamano * INTERLINEADO <= alto - 4


def elegir_tamano_letra(texto: str, ancho: float, alto: float, multilinea: bool) -> int:
    for tamano in range(TAMANO_LETRA_MAXIMO, TAMANO_LETRA_MINIMO - 1, -1):
        if _cabe(texto, ancho, alto, tamano, multilinea):
            return tamano
    return TAMANO_LETRA_MINIMO


def _preparar_campos(escritor: PdfWriter, datos: dict) -> list[str]:
    """Quita el límite de caracteres y ajusta el tamaño de letra. Devuelve avisos."""
    avisos = []
    for pagina in escritor.pages:
        for anotacion in pagina.get("/Annots", []) or []:
            campo = anotacion.get_object()
            nombre = campo.get("/T")
            if nombre not in datos:
                continue
            if "/MaxLen" in campo:
                del campo["/MaxLen"]
            x1, y1, x2, y2 = (float(v) for v in campo["/Rect"])
            multilinea = bool(int(campo.get("/Ff", 0)) & ES_MULTILINEA)
            texto = datos[nombre] or ""
            tamano = elegir_tamano_letra(texto, x2 - x1, y2 - y1, multilinea)
            if texto and not _cabe(texto, x2 - x1, y2 - y1, tamano, multilinea):
                avisos.append(str(nombre))
            da = str(campo.get("/DA", "/Helv 12 Tf 0 g"))
            campo[NameObject("/DA")] = TextStringObject(re.sub(r"[\d.]+ Tf", f"{tamano} Tf", da, count=1))
    return avisos


def generar_pdf_payv(payv: dict, plantilla: Path = PLANTILLA_PDF) -> bytes:
    """Rellena la plantilla con los 15 campos del PAyV y devuelve el PDF en bytes."""
    if not plantilla.exists():
        raise FileNotFoundError(f"No se encuentra la plantilla PDF: {plantilla.name}")

    datos = normalizar_informe_payv(payv)
    lector = PdfReader(str(plantilla))
    escritor = PdfWriter()
    escritor.clone_reader_document_root(lector)
    _preparar_campos(escritor, datos)
    escritor.set_need_appearances_writer(True)
    for pagina in escritor.pages:
        escritor.update_page_form_field_values(pagina, datos, auto_regenerate=True)

    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()


def nombre_archivo_pdf(payv: dict, fecha: str) -> str:
    """Nombre de archivo seguro, p. ej. PAyV_Arantza_2026-12-05.pdf"""
    nombre = unicodedata.normalize("NFKD", payv.get("nombreCompleto") or "persona")
    nombre = nombre.encode("ascii", "ignore").decode()
    nombre = re.sub(r"[^A-Za-z0-9]+", "_", nombre).strip("_") or "persona"
    return f"PAyV_{nombre[:40]}_{fecha}.pdf"

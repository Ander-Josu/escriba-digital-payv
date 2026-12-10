"""Pruebas de los endpoints de generación del borrador y de descarga del PDF."""

from fastapi.testclient import TestClient
from pypdf import PdfReader
import io

from api.generacion import CamposPAYV, EvidenciasPAYV, RespuestaModelo
from api.main import app, generador_configurado

cliente = TestClient(app)
TRANSCRIPCION = "Arantza tiene 82 años y es natural de Zeanuri. Le gusta escuchar la radio."


class GeneradorFalso:
    modelo = "falso"

    def generar(self, transcripcion):
        campos = {c: "" for c in CamposPAYV.model_fields}
        evidencias = {c: [] for c in EvidenciasPAYV.model_fields}
        campos.update(
            nombreCompleto="Arantza",
            edad="82",
            lugarNacimientoYOtrosLugaresImportantes="Nací en Zeanuri.",
            aficionesGustosIntereses="Me gusta escuchar la radio.",
        )
        evidencias.update(
            nombreCompleto=["Arantza"],
            edad=["Arantza tiene 82 años"],
            lugarNacimientoYOtrosLugaresImportantes=["es natural de Zeanuri"],
            aficionesGustosIntereses=["Le gusta escuchar la radio"],
        )
        return RespuestaModelo(
            campos=CamposPAYV(**campos),
            evidencias=EvidenciasPAYV(**evidencias),
            pendientesDeConfirmar=[],
            noMencionado=[],
            propuestasDelEquipo=[],
        )


def teardown_function():
    app.dependency_overrides.clear()


def test_generar_payv_devuelve_borrador():
    app.dependency_overrides[generador_configurado] = lambda: GeneradorFalso()
    respuesta = cliente.post("/api/generar-payv", json={"transcripcion": TRANSCRIPCION})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "borrador"
    assert datos["payv"]["nombreCompleto"] == "Arantza"
    assert datos["avisos"] == []


def test_transcripcion_demasiado_corta_se_rechaza():
    app.dependency_overrides[generador_configurado] = lambda: GeneradorFalso()
    respuesta = cliente.post("/api/generar-payv", json={"transcripcion": "hola"})
    assert respuesta.status_code == 422


def test_pdf_sin_revision_profesional_se_rechaza():
    respuesta = cliente.post("/api/pdf", json={"payv": {"nombreCompleto": "Arantza"}})
    assert respuesta.status_code == 400


def test_pdf_revisado_rellena_la_plantilla(tmp_path, monkeypatch):
    import api.main as principal

    monkeypatch.setattr(principal, "CARPETA_DOCUMENTOS", tmp_path / "documentos_generados")
    payv = {"nombreCompleto": "Arantza", "edad": "82", "aficionesGustosIntereses": "Me gusta escuchar la radio."}
    respuesta = cliente.post("/api/pdf", json={"payv": payv, "revisadoPorProfesional": True})
    assert respuesta.status_code == 200
    assert respuesta.headers["content-type"] == "application/pdf"
    assert "PAyV_Arantza_" in respuesta.headers["content-disposition"]
    campos = PdfReader(io.BytesIO(respuesta.content)).get_fields()
    assert campos["nombreCompleto"].get("/V") == "Arantza"
    assert campos["aficionesGustosIntereses"].get("/V") == "Me gusta escuchar la radio."


def test_pdf_no_corta_textos_largos(tmp_path, monkeypatch):
    import api.main as principal

    monkeypatch.setattr(principal, "CARPETA_DOCUMENTOS", tmp_path / "documentos_generados")
    largo = "Disfruto de la costura, la jardinería, la música vasca y los paseos al aire libre. " * 4
    respuesta = cliente.post(
        "/api/pdf", json={"payv": {"aficionesGustosIntereses": largo.strip()}, "revisadoPorProfesional": True}
    )
    campo = PdfReader(io.BytesIO(respuesta.content)).get_fields()["aficionesGustosIntereses"]
    assert len(largo.strip()) > 100
    assert campo.get("/V") == largo.strip()
    assert campo.get("/MaxLen") is None


def test_letra_se_reduce_si_el_texto_no_cabe():
    from api.documentos import TAMANO_LETRA_MAXIMO, TAMANO_LETRA_MINIMO, elegir_tamano_letra

    assert elegir_tamano_letra("Texto corto.", 495, 184, True) == TAMANO_LETRA_MAXIMO
    tamano = elegir_tamano_letra("Texto muy largo. " * 60, 495, 184, True)
    assert TAMANO_LETRA_MINIMO <= tamano < TAMANO_LETRA_MAXIMO



def test_pdf_se_guarda_una_copia_en_la_carpeta_del_proyecto(tmp_path, monkeypatch):
    import api.main as principal

    carpeta = tmp_path / "documentos_generados"
    monkeypatch.setattr(principal, "CARPETA_DOCUMENTOS", carpeta)
    monkeypatch.setattr(principal, "GUARDAR_PDF", True)
    respuesta = cliente.post("/api/pdf", json={"payv": {"nombreCompleto": "Arantza"}, "revisadoPorProfesional": True})
    assert respuesta.status_code == 200
    guardados = list(carpeta.glob("PAyV_Arantza_*.pdf"))
    assert len(guardados) == 1
    assert guardados[0].read_bytes() == respuesta.content
    assert respuesta.headers["X-Guardado-En"] == f"documentos_generados/{guardados[0].name}"


def test_pdf_no_se_guarda_si_esta_desactivado(tmp_path, monkeypatch):
    import api.main as principal

    carpeta = tmp_path / "documentos_generados"
    monkeypatch.setattr(principal, "CARPETA_DOCUMENTOS", carpeta)
    monkeypatch.setattr(principal, "GUARDAR_PDF", False)
    respuesta = cliente.post("/api/pdf", json={"payv": {"nombreCompleto": "Arantza"}, "revisadoPorProfesional": True})
    assert respuesta.status_code == 200
    assert not carpeta.exists()
    assert "X-Guardado-En" not in respuesta.headers

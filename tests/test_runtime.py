import json
from unittest.mock import Mock

import pytest
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from src.config import BASE_DIR, PLANTILLA_PDF
from src.payv_generation import construir_prompt_ollama_payv, estructurar_con_ollama, extraer_json_desde_texto
from src.payv_schema import normalizar_informe_payv
from src.pdf_writer import rellenar_pdf_editable
from pypdf import PdfReader


def test_prompt_ollama_and_response(monkeypatch):
    prompt = construir_prompt_ollama_payv("Entrevista sintética")
    assert '"evidencias": {' in prompt
    response = Mock()
    response.json.return_value = {"response": '{"nombreCompleto": "Demo"}'}
    post = Mock(return_value=response)
    monkeypatch.setattr("src.payv_generation.requests.post", post)
    assert estructurar_con_ollama("Demo", "http://localhost:11434/api/generate", "modelo")["nombreCompleto"] == "Demo"
    assert post.call_args.kwargs["json"]["format"] == "json"


def test_normalization_rejects_bad_structures():
    assert normalizar_informe_payv({"nombre_completo": "Demo"})["nombreCompleto"] == "Demo"
    for payload in ({"nombreCompleto": {"nombre": "Demo"}}, {"unknown": "Demo"}):
        with pytest.raises(ValidationError):
            normalizar_informe_payv(payload)
    assert extraer_json_desde_texto('```json\n{"edad": 80}\n```')["edad"] == 80


def test_pdf_export_preserves_fields(tmp_path):
    output = rellenar_pdf_editable(PLANTILLA_PDF, normalizar_informe_payv({"nombreCompleto": "Caso sintetico"}), tmp_path)
    fields = PdfReader(output).get_fields()
    assert fields["nombreCompleto"]["/V"] == "Caso sintetico"


def test_streamlit_demo_from_other_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("src.config.verificar_ollama", lambda: False)
    app = AppTest.from_file(str(BASE_DIR / "app" / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception
    next(b for b in app.button if b.label == "Cargar caso demo").click().run()
    assert not app.exception
    assert app.session_state["informe_payv"]
    next(b for b in app.button if b.label == "Confirmar revisión humana").click().run()
    assert not app.exception
    for label in ("Generar PDF PAyV", "Generar DOCX revisable"):
        matches = [b for b in app.button if b.label == label]
        assert len(matches) == 1
        matches[0].click().run()
        assert not app.exception
        assert not app.error
    assert app.session_state["ruta_pdf_generado"]
    assert app.session_state["ruta_docx_generado"]

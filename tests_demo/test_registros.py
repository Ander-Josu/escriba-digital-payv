"""Pruebas del registro local de transcripciones y borradores."""

import json

from api import registros


def test_guarda_registro_json(tmp_path, monkeypatch):
    monkeypatch.setenv("GUARDAR_REGISTROS", "1")
    ruta = registros.guardar_registro("transcripcion", {"texto": "Arantza tiene 82 años."}, carpeta=tmp_path / "r")
    assert ruta.startswith("r/") and ruta.endswith("_transcripcion.json")
    archivos = list((tmp_path / "r").glob("*.json"))
    assert len(archivos) == 1
    datos = json.loads(archivos[0].read_text(encoding="utf-8"))
    assert datos["texto"] == "Arantza tiene 82 años."
    assert datos["tipo"] == "transcripcion"


def test_no_guarda_si_esta_desactivado(tmp_path, monkeypatch):
    monkeypatch.setenv("GUARDAR_REGISTROS", "0")
    assert registros.guardar_registro("borrador", {"x": 1}, carpeta=tmp_path / "r") is None
    assert not (tmp_path / "r").exists()

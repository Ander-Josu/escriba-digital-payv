"""Configuración común de los tests: nunca escribir en las carpetas reales del proyecto."""

import pytest


@pytest.fixture(autouse=True)
def carpetas_temporales(tmp_path, monkeypatch):
    import api.main as principal
    from api import registros

    monkeypatch.setattr(principal, "CARPETA_DOCUMENTOS", tmp_path / "documentos_generados")
    monkeypatch.setattr(registros, "CARPETA_REGISTROS", tmp_path / "registros_demo")

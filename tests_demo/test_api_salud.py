"""Pruebas del esqueleto de la API del demostrador."""

from fastapi.testclient import TestClient

from api.main import app

cliente = TestClient(app)


def test_salud_responde_ok():
    respuesta = cliente.get("/api/salud")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "ok"
    assert datos["modo"] == "demo"



def test_pantalla_inicio_se_sirve():
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "Escriba digital PAyV" in respuesta.text
    assert "Nuevo PAyV" in respuesta.text
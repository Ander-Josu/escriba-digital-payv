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



def test_interfaz_no_se_guarda_en_cache():
    respuesta = cliente.get("/app.js")
    assert respuesta.status_code == 200
    assert respuesta.headers["cache-control"] == "no-store"



def test_audio_prueba_devuelve_formato_y_tamano_sin_guardar():
    archivos = {"audio": ("grabacion.webm", b"\x1a\x45\xdf\xa3datos", "audio/webm")}
    respuesta = cliente.post("/api/audio/prueba", files=archivos)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["recibido"] is True
    assert datos["tipo"] == "audio/webm"
    assert datos["bytes"] == 9
    assert datos["guardado"] is False


def test_audio_vacio_se_rechaza():
    archivos = {"audio": ("grabacion.webm", b"", "audio/webm")}
    respuesta = cliente.post("/api/audio/prueba", files=archivos)
    assert respuesta.status_code == 400
"""Pruebas del endpoint de transcripción con un proveedor simulado (sin llamar a Groq)."""

from fastapi.testclient import TestClient

from api.main import app, transcriptor_configurado
from api.transcripcion import ErrorTranscripcion, ResultadoTranscripcion, Segmento

cliente = TestClient(app)
AUDIO = {"audio": ("grabacion.webm", b"\x1a\x45\xdf\xa3datos", "audio/webm")}


class TranscriptorFalso:
    def __init__(self, texto="Arantza tiene 82 años.", error=None):
        self.texto = texto
        self.error = error

    def transcribir(self, contenido, nombre, tipo):
        if self.error:
            raise ErrorTranscripcion(self.error)
        return ResultadoTranscripcion(
            texto=self.texto,
            idioma="es",
            duracion_segundos=3.0,
            segundos_proceso=0.1,
            proveedor="falso",
            modelo="falso",
            segmentos=[Segmento(0.0, 3.0, self.texto)],
        )


def usar(transcriptor):
    app.dependency_overrides[transcriptor_configurado] = lambda: transcriptor


def teardown_function():
    app.dependency_overrides.clear()


def test_transcribe_y_devuelve_texto_y_segmentos():
    usar(TranscriptorFalso())
    respuesta = cliente.post("/api/transcribir", files=AUDIO)
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["texto"] == "Arantza tiene 82 años."
    assert datos["segmentos"][0]["texto"] == "Arantza tiene 82 años."


def test_error_del_proveedor_se_muestra_al_usuario():
    usar(TranscriptorFalso(error="Límite alcanzado"))
    respuesta = cliente.post("/api/transcribir", files=AUDIO)
    assert respuesta.status_code == 502
    assert respuesta.json()["detail"] == "Límite alcanzado"


def test_audio_sin_voz_no_genera_transcripcion_vacia():
    usar(TranscriptorFalso(texto=""))
    respuesta = cliente.post("/api/transcribir", files=AUDIO)
    assert respuesta.status_code == 422


def test_sin_clave_responde_503(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    respuesta = cliente.post("/api/transcribir", files=AUDIO)
    assert respuesta.status_code == 503
    assert "GROQ_API_KEY" in respuesta.json()["detail"]


def test_detecta_fragmento_perdido_entre_segmentos():
    from api.transcripcion import detectar_cortes

    segmentos = [
        Segmento(21.7, 28.1, "Mi hija Maite es mi principal persona de confianza. Ingresé en la residencia hace"),
        Segmento(28.1, 41.1, "Tengo diabetes tipo 2, hipertensión y artrosis."),
    ]
    avisos = detectar_cortes(segmentos)
    assert len(avisos) == 1
    assert "0:28" in avisos[0] and "residencia hace" in avisos[0]


def test_frases_completas_no_generan_aviso():
    from api.transcripcion import detectar_cortes

    segmentos = [
        Segmento(0, 5, "Me llamo Miren."),
        Segmento(5, 9, "Prefiero que me llamen Mirenchu, y que me hablen"),
        Segmento(9, 12, "en euskera."),
    ]
    assert detectar_cortes(segmentos) == []


def test_audio_subido_conserva_su_nombre_y_formato():
    recibido = {}

    class TranscriptorQueAnota(TranscriptorFalso):
        def transcribir(self, contenido, nombre, tipo):
            recibido.update(nombre=nombre, tipo=tipo)
            return super().transcribir(contenido, nombre, tipo)

    usar(TranscriptorQueAnota())
    archivos = {"audio": ("entrevista_miren.mp3", b"ID3datos", "audio/mpeg")}
    respuesta = cliente.post("/api/transcribir", files=archivos)
    assert respuesta.status_code == 200
    assert recibido == {"nombre": "entrevista_miren.mp3", "tipo": "audio/mpeg"}

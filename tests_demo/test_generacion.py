"""Pruebas de la generación del borrador PAyV con un generador simulado (sin llamar a Groq)."""

from api.generacion import (
    CamposPAYV,
    EvidenciasPAYV,
    RespuestaModelo,
    _esquema_estricto,
    comprobar_evidencias,
    generar_borrador,
)
from src.payv_schema import CAMPOS_PAYV

TRANSCRIPCION = (
    "Arantza tiene 82 años, es natural de Zeanuri. Su sobrina Nerea nos ha dicho que antes "
    "disfrutaba de la música de los años sesenta, pero todavía tenemos que preguntárselo a Arantza."
)
VACIOS = {campo: "" for campo in CamposPAYV.model_fields}
SIN_EVIDENCIAS = {campo: [] for campo in EvidenciasPAYV.model_fields}


class GeneradorFalso:
    modelo = "falso"

    def __init__(self, campos=None, evidencias=None, pendientes=None):
        self.campos = {**VACIOS, **(campos or {})}
        self.evidencias = {**SIN_EVIDENCIAS, **(evidencias or {})}
        self.pendientes = pendientes or []

    def generar(self, transcripcion):
        return RespuestaModelo(
            campos=CamposPAYV(**self.campos),
            evidencias=EvidenciasPAYV(**self.evidencias),
            pendientesDeConfirmar=self.pendientes,
            noMencionado=["Valores e identidad"],
            propuestasDelEquipo=[],
        )


def test_borrador_incluye_los_15_campos_y_queda_como_borrador():
    borrador = generar_borrador(TRANSCRIPCION, GeneradorFalso(campos={"edad": "82"}, evidencias={"edad": ["82 años"]}))
    assert borrador["estado"] == "borrador"
    assert set(borrador["payv"]) == set(CAMPOS_PAYV)
    assert borrador["payv"]["edad"] == "82"
    assert borrador["payv"]["fechaElaboracion"]  # la pone el sistema, no la IA


def test_evidencia_literal_no_genera_avisos():
    avisos = comprobar_evidencias(
        TRANSCRIPCION,
        {"lugarNacimientoYOtrosLugaresImportantes": "Nací en Zeanuri."},
        {"lugarNacimientoYOtrosLugaresImportantes": ["es natural de Zeanuri"]},
    )
    assert avisos == []


def test_evidencia_inventada_genera_aviso():
    avisos = comprobar_evidencias(
        TRANSCRIPCION,
        {"aficionesGustosIntereses": "Me encanta bailar."},
        {"aficionesGustosIntereses": ["le encanta bailar"]},
    )
    assert len(avisos) == 1
    assert "no aparece literalmente" in avisos[0]


def test_campo_con_contenido_sin_evidencia_genera_aviso():
    avisos = comprobar_evidencias(TRANSCRIPCION, {"valoresEIdentidad": "Soy muy creyente."}, {})
    assert len(avisos) == 1
    assert "ninguna frase" in avisos[0]


def test_evidencia_tolera_mayusculas_tildes_y_puntuacion():
    avisos = comprobar_evidencias(
        TRANSCRIPCION,
        {"edad": "82"},
        {"edad": ["ARANTZA TIENE 82 ANOS"]},
    )
    assert avisos == []


def test_pendientes_se_conservan():
    pendiente = "Mi sobrina Nerea cuenta que me gustaba la música de los sesenta (confirmar conmigo)."
    borrador = generar_borrador(TRANSCRIPCION, GeneradorFalso(pendientes=[pendiente, "  "]))
    assert borrador["pendientesDeConfirmar"] == [pendiente]


def test_esquema_estricto_sin_referencias_y_todo_obligatorio():
    esquema = _esquema_estricto(RespuestaModelo)
    texto = str(esquema)
    assert "$ref" not in texto and "$defs" not in texto
    assert esquema["additionalProperties"] is False
    assert set(esquema["required"]) == {"campos", "evidencias", "pendientesDeConfirmar", "noMencionado", "propuestasDelEquipo"}
    assert "fechaElaboracion" not in esquema["properties"]["campos"]["properties"]


def test_omision_de_una_frase_genera_aviso():
    from api.generacion import comprobar_omisiones

    texto = (
        "Su sobrina Nerea suele visitarla los jueves. "
        "Le gustaría seguir manteniendo el contacto con sus antiguas vecinas."
    )
    avisos = comprobar_omisiones(texto, {"familiaYPersonasImportantes": ["Su sobrina Nerea suele visitarla los jueves"]})
    assert len(avisos) == 1
    assert "antiguas vecinas" in avisos[0]


def test_sin_omisiones_no_hay_avisos():
    from api.generacion import comprobar_omisiones

    texto = "Su sobrina Nerea suele visitarla los jueves."
    assert comprobar_omisiones(texto, {"x": ["Su sobrina Nerea suele visitarla los jueves"]}) == []


def test_no_mencionado_usa_etiquetas_legibles():
    class ConNoMencionado(GeneradorFalso):
        def generar(self, transcripcion):
            r = super().generar(transcripcion)
            r.noMencionado = ["comoQuiereQueLeLlamen"]
            return r

    borrador = generar_borrador(TRANSCRIPCION, ConNoMencionado())
    assert borrador["noMencionado"] == ["Cómo quiere que le llamen"]


def test_dato_repetido_en_dos_apartados_genera_aviso():
    from api.generacion import comprobar_duplicados

    frase = "Mi sobrina cuenta que antes disfrutaba mucho de la música de los años sesenta."
    avisos = comprobar_duplicados({"familiaYPersonasImportantes": frase, "aficionesGustosIntereses": frase})
    assert len(avisos) == 1
    assert "repetido" in avisos[0]


def test_resumen_de_historia_puede_repetir():
    from api.generacion import comprobar_duplicados

    frase = "Trabajé durante treinta años en una panadería."
    assert comprobar_duplicados({"resumenHistoriaVida": frase, "trabajoYRolesSignificativos": frase}) == []


def test_si_groq_rechaza_el_modo_estricto_se_prueba_el_siguiente(monkeypatch):
    import json as _json

    import httpx

    from api import generacion

    valida = RespuestaModelo(
        campos=CamposPAYV(**{**VACIOS, "edad": "84"}),
        evidencias=EvidenciasPAYV(**SIN_EVIDENCIAS),
        pendientesDeConfirmar=[],
        noMencionado=[],
        propuestasDelEquipo=[],
    ).model_dump()
    modos = []

    def falso_post(url, headers, json, timeout):
        estricto = json["response_format"].get("json_schema", {}).get("strict")
        modos.append(estricto)
        peticion = httpx.Request("POST", url)
        if estricto:
            return httpx.Response(400, json={"error": {"code": "json_validate_failed", "message": "x"}}, request=peticion)
        contenido = {"choices": [{"message": {"content": _json.dumps(valida)}}]}
        return httpx.Response(200, json=contenido, request=peticion)

    monkeypatch.setattr(generacion.httpx, "post", falso_post)
    resultado = generacion.GeneradorGroq(clave="x").generar("texto")
    assert resultado.campos.edad == "84"
    assert modos == [True, False]


def test_si_todos_los_modos_fallan_se_informa_al_usuario(monkeypatch):
    import httpx
    import pytest

    from api import generacion

    def falso_post(url, headers, json, timeout):
        return httpx.Response(400, json={"error": {"message": "x"}}, request=httpx.Request("POST", url))

    monkeypatch.setattr(generacion.httpx, "post", falso_post)
    with pytest.raises(generacion.ErrorGeneracion):
        generacion.GeneradorGroq(clave="x").generar("texto")


def test_frase_citada_pero_no_reflejada_genera_aviso():
    from api.generacion import comprobar_contenido_reflejado

    campos = {"fortalezasYCapacidades": "Utilizo andador para caminar."}
    evidencias = {
        "fortalezasYCapacidades": [
            "le cuesta un poco caminar por el dolor de rodillas y que tiene miedo a caerse. Utiliza andador."
        ]
    }
    avisos = comprobar_contenido_reflejado(campos, evidencias)
    assert len(avisos) == 1 and "rodillas" in avisos[0]


def test_cambio_a_primera_persona_no_genera_aviso():
    from api.generacion import comprobar_contenido_reflejado

    campos = {"aficionesGustosIntereses": "No me gusta madrugar; me levanto sobre las nueve y media en mi casa."}
    evidencias = {"aficionesGustosIntereses": ["no le gusta madrugar, que en casa se levanta sobre las 9 y media"]}
    assert comprobar_contenido_reflejado(campos, evidencias) == []


def test_propuestas_del_equipo_no_cuentan_como_omision():
    from api.generacion import comprobar_omisiones

    texto = "Me gustaría hablar con fisioterapia para ver si podemos empezar a dar pequeños paseos por el exterior."
    assert comprobar_omisiones(texto, {}) != []
    propuesta = "Hablar con fisioterapia para empezar a dar pequeños paseos por el exterior."
    assert comprobar_omisiones(texto, {}, otros_textos=[propuesta]) == []

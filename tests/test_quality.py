from src.quality import evaluar_calidad_payv


def test_evaluar_calidad_payv_calcula_completitud():
    informe = {
        "comoQuiereQueLeLlamen": "Mariloli",
        "edad": "96",
        "resumenHistoriaVida": "Recuerda con carino a su marido y las flores de primavera.",
        "familiaYPersonasImportantes": "Su marido fue una persona importante.",
        "valoresEIdentidad": "Valora el carino y los detalles sencillos.",
    }

    calidad = evaluar_calidad_payv(informe)

    assert calidad["total_campos"] == 15
    assert calidad["campos_completos"] >= 5
    assert calidad["porcentaje_completitud"] > 0
    assert calidad["recomendados_vacios"]

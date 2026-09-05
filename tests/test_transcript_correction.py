from src.transcript_correction import guardar_transcripcion_corregida


def test_guardar_transcripcion_corregida_crea_txt(tmp_path):
    ruta = guardar_transcripcion_corregida("Nació en Llodio.", tmp_path)

    assert ruta.exists()
    assert ruta.suffix == ".txt"
    assert "Nació en Llodio." in ruta.read_text(encoding="utf-8")

from src.demo import cargar_casos_demo, cargar_json_demo


def test_cargar_casos_demo_detecta_jsons(tmp_path):
    casos_csv = tmp_path / "casos.csv"
    json_dir = tmp_path / "json"
    json_dir.mkdir()
    casos_csv.write_text(
        "case_id,titulo,descripcion,transcripcion_referencia\n"
        "case_x,Titulo,Descripcion,Texto demo\n",
        encoding="utf-8",
    )
    (json_dir / "case_x_mock.json").write_text('{"edad": "96"}', encoding="utf-8")

    casos = cargar_casos_demo(casos_csv, json_dir)

    assert len(casos) == 1
    assert casos[0].case_id == "case_x"
    assert casos[0].json_demo_path is not None
    assert cargar_json_demo(casos[0].json_demo_path)["edad"] == "96"

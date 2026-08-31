import izicv_store


def _ctx(cargo, faltantes=None, ats=None):
    return {
        "cargo_objetivo": cargo,
        "empresa": "Empresa X",
        "score_idoneidad": 70,
        "keywords_faltantes": faltantes or [],
        "keywords_ats": ats or [],
        "keywords_coincidentes": [],
    }


def test_desactivado_por_defecto(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    assert izicv_store.esta_activo() is False
    assert izicv_store.cargar_ofertas() == []


def test_activar_y_desactivar_persisten(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    assert izicv_store.esta_activo() is True
    izicv_store.desactivar()
    assert izicv_store.esta_activo() is False
    assert izicv_store.cargar_ofertas() == []


def test_guardar_oferta_no_op_cuando_inactivo(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.guardar_oferta(_ctx("Vendedor", ["Excel"]))
    assert izicv_store.cargar_ofertas() == []


def test_guardar_oferta_acumula_cuando_activo(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta(_ctx("Vendedor", ["Excel", "SAP"]))
    izicv_store.guardar_oferta(_ctx("Asesor", ["excel", "Ingles"]))
    ofertas = izicv_store.cargar_ofertas()
    assert len(ofertas) == 2
    assert ofertas[0]["cargo_objetivo"] == "Vendedor"
    assert ofertas[1]["cargo_objetivo"] == "Asesor"


def test_guardar_oferta_ignora_entrada_sin_cargo(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta({"cargo_objetivo": "", "keywords_faltantes": ["X"]})
    assert izicv_store.cargar_ofertas() == []


def test_top_keywords_batch_cuenta_y_ordena(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta(_ctx("Vendedor", ["Excel", "SAP"]))
    izicv_store.guardar_oferta(_ctx("Asesor", ["Excel", "Ingles"]))
    izicv_store.guardar_oferta(_ctx("Ejecutivo", ["EXCEL"]))
    top = izicv_store.top_keywords_batch()
    assert top[0]["keyword"] == "Excel"
    assert top[0]["veces"] == 3
    veces = {k["keyword"].lower(): k["veces"] for k in top}
    assert veces["sap"] == 1
    assert veces["ingles"] == 1


def test_cargar_ofertas_archivo_corrupto_devuelve_vacio(tmp_path, monkeypatch):
    p = tmp_path / "izicv_state.json"
    p.write_text("no json", encoding="utf-8")
    monkeypatch.setattr(izicv_store, "IZICV_PATH", p)
    assert izicv_store.cargar_ofertas() == []


def test_guardar_oferta_estado_sin_clave_ofertas_no_revienta(tmp_path, monkeypatch):
    p = tmp_path / "izicv_state.json"
    p.write_text('{"activo": true}', encoding="utf-8")
    monkeypatch.setattr(izicv_store, "IZICV_PATH", p)
    ini = izicv_store.cargar_ofertas()
    assert ini == []
    izicv_store.guardar_oferta(_ctx("Vendedor", ["Excel"]))
    ofertas = izicv_store.cargar_ofertas()
    assert len(ofertas) == 1
    assert ofertas[0]["cargo_objetivo"] == "Vendedor"
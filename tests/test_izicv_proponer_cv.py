from fastapi.testclient import TestClient

import izicv_store
import perfil_store
import server
from server import app

client = TestClient(app)


def test_proponer_cv_por_defecto_pasa_modo_alinear(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta({
        "cargo_objetivo": "Vendedor",
        "keywords_faltantes": ["Ventas B2B"],
        "keywords_ats": ["ventas"],
    })
    llamadas = []
    monkeypatch.setattr(
        server, "optimizar_cv_con_ia",
        lambda cv, keywords, modo=None: llamadas.append((cv, keywords, modo)) or {
            "perfil_profesional": "x",
            "experiencia": [],
            "habilidades": [],
            "clasificacion": {"tiene": [], "transferible": [], "no_tiene": []},
        },
    )
    r = client.post("/izicv/proponer_cv")
    assert r.status_code == 200
    assert llamadas and llamadas[0][2] == "alinear"


def test_proponer_cv_creativo_pasa_modo_creativo(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta({
        "cargo_objetivo": "Vendedor",
        "keywords_faltantes": ["Ventas B2B"],
        "keywords_ats": ["ventas"],
    })
    llamadas = []
    monkeypatch.setattr(
        server, "optimizar_cv_con_ia",
        lambda cv, keywords, modo=None: llamadas.append((cv, keywords, modo)) or {
            "perfil_profesional": "x",
            "experiencia": [],
            "habilidades": [],
            "clasificacion": {"tiene": [], "transferible": [], "no_tiene": []},
        },
    )
    r = client.post("/izicv/proponer_cv", json={"modo": "creativo"})
    assert r.status_code == 200
    assert llamadas and llamadas[0][2] == "creativo"


def test_proponer_cv_sin_ofertas_no_optimiza(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    r = client.post("/izicv/proponer_cv")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["keywords_usadas"] == []
    assert data["optimizado"] is False
    assert data["cv"]["nombre"] == perfil_store.get_perfil().get("nombre")


def test_proponer_cv_con_ofertas_devuelve_cv_y_clasificacion(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    izicv_store.activar()
    izicv_store.guardar_oferta({
        "cargo_objetivo": "Vendedor",
        "keywords_faltantes": ["Excel avanzado"],
        "keywords_ats": ["ventas"],
    })
    r = client.post("/izicv/proponer_cv")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["keywords_usadas"] == ["Excel avanzado"]
    assert set(data["clasificacion"].keys()) == {"tiene", "transferible", "no_tiene"}
    assert "experiencia" in data["cv"]
    # "optimizado" puede ser False si la IA no devolvio JSON valido (sin keys en CI).
    assert isinstance(data["optimizado"], bool)

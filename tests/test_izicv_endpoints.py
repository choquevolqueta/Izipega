from fastapi.testclient import TestClient

import izicv_store
from server import app

client = TestClient(app)


def test_izicv_estado_desactivado_por_defecto(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    r = client.get("/izicv/estado")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["activo"] is False
    assert data["ofertas_capturadas"] == 0


def test_izicv_activar_y_desactivar(tmp_path, monkeypatch):
    monkeypatch.setattr(izicv_store, "IZICV_PATH", tmp_path / "izicv_state.json")
    r = client.post("/izicv/activar")
    assert r.status_code == 200
    assert client.get("/izicv/estado").json()["activo"] is True
    r = client.post("/izicv/desactivar")
    assert r.status_code == 200
    assert client.get("/izicv/estado").json()["activo"] is False

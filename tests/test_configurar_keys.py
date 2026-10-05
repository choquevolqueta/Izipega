"""Tests del endpoint /configurar_keys: persistencia del proveedor unico.

Importante: cada test redirija perfil_store.ENV_PATH a un .env temporal para
no pisar el .env real del usuario (que tiene sus API keys).
"""

import pytest
from fastapi.testclient import TestClient

import perfil_store
import server

client = TestClient(server.app)


@pytest.fixture
def env_tmp(tmp_path, monkeypatch):
    """.env aislado en tmp_path. Devuelve la ruta."""
    ruta = tmp_path / ".env"
    monkeypatch.setattr(perfil_store, "ENV_PATH", ruta)
    monkeypatch.setattr(server.perfil_store, "ENV_PATH", ruta)
    return ruta


def test_configurar_keys_persiste_proveedor_ia_gemini(env_tmp, monkeypatch):
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True, "proveedor_ia": "gemini"})
    r = client.post(
        "/configurar_keys",
        json={
            "deepseek_api_key": "sk-test",
            "gemini_api_key": "gem-test",
            "proveedor_ia": "gemini",
        },
    )
    assert r.status_code == 200
    assert r.json()["proveedor_ia"] == "gemini"

    datos = perfil_store.leer_env_actual()
    assert datos["PROVEEDOR_IA"] == "gemini"
    assert datos["GEMINI_API_KEY"] == "gem-test"


def test_configurar_keys_persiste_proveedor_ia_deepseek(env_tmp, monkeypatch):
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True, "proveedor_ia": "deepseek"})
    r = client.post(
        "/configurar_keys",
        json={"deepseek_api_key": "sk-test", "proveedor_ia": "deepseek"},
    )
    assert r.status_code == 200
    assert perfil_store.leer_env_actual()["PROVEEDOR_IA"] == "deepseek"


def test_configurar_keys_sin_proveedor_conserva_el_actual(env_tmp, monkeypatch):
    """Si la extension no manda proveedor_ia, no se pisa el ya configurado."""
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    env_tmp.write_text(
        "DEEPSEEK_API_KEY=sk-viejo\nGEMINI_API_KEY=gem-viejo\nPROVEEDOR_IA=gemini\n",
        encoding="utf-8",
    )
    r = client.post("/configurar_keys", json={"deepseek_api_key": "sk-nuevo"})
    assert r.status_code == 200
    assert perfil_store.leer_env_actual()["PROVEEDOR_IA"] == "gemini"


def test_configurar_keys_ignora_proveedor_invalido(env_tmp, monkeypatch):
    """Un proveedor basura no debe terminar en el .env (caeria a deepseek)."""
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    r = client.post(
        "/configurar_keys",
        json={"deepseek_api_key": "sk-test", "proveedor_ia": "inventado"},
    )
    assert r.status_code == 200
    assert perfil_store.leer_env_actual()["PROVEEDOR_IA"] == "deepseek"


def test_configurar_keys_borra_el_vision_legacy_muerto(env_tmp, monkeypatch):
    """PROVEEDOR_VISION ya no se lee en ningun lado; no debe quedar en el .env."""
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    env_tmp.write_text(
        "DEEPSEEK_API_KEY=sk-viejo\nPROVEEDOR_VISION=gemini\n",
        encoding="utf-8",
    )
    r = client.post("/configurar_keys", json={"deepseek_api_key": "sk-test"})
    assert r.status_code == 200
    assert "PROVEEDOR_VISION" not in perfil_store.leer_env_actual()


def test_configurar_keys_acepta_solo_gemini_sin_deepseek(env_tmp, monkeypatch):
    """Con proveedor=gemini basta la key de Gemini: no exigir DeepSeek."""
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    r = client.post(
        "/configurar_keys",
        json={"gemini_api_key": "gem-test", "proveedor_ia": "gemini"},
    )
    assert r.status_code == 200
    assert perfil_store.leer_env_actual()["PROVEEDOR_IA"] == "gemini"


def test_configurar_keys_sin_ninguna_key_sigue_fallando(env_tmp):
    r = client.post("/configurar_keys", json={})
    assert r.status_code == 400


def test_configurar_keys_exige_la_key_del_proveedor_elegido(env_tmp, monkeypatch):
    """Cambiar a gemini sin key de Gemini debe fallar claro, no cortar en silencio."""
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    r = client.post(
        "/configurar_keys",
        json={"deepseek_api_key": "sk-test", "proveedor_ia": "gemini"},
    )
    assert r.status_code == 400
    assert "Gemini" in r.json()["detail"]


def test_configurar_keys_conserva_gemini_si_no_se_manda(env_tmp, monkeypatch):
    monkeypatch.setattr(server, "reload_ia", lambda: {"ok": True})
    env_tmp.write_text(
        "DEEPSEEK_API_KEY=sk-viejo\nGEMINI_API_KEY=gem-viejo\n",
        encoding="utf-8",
    )
    r = client.post("/configurar_keys", json={"deepseek_api_key": "sk-nuevo"})
    assert r.status_code == 200
    assert perfil_store.leer_env_actual()["GEMINI_API_KEY"] == "gem-viejo"
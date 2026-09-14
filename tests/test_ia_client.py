import time

import ia_client


def test_proveedor_ia_default_es_deepseek(monkeypatch):
    monkeypatch.delenv("PROVEEDOR_IA", raising=False)
    assert ia_client._proveedor_ia() == "deepseek"


def test_proveedor_ia_gemini(monkeypatch):
    monkeypatch.setenv("PROVEEDOR_IA", "gemini")
    assert ia_client._proveedor_ia() == "gemini"


def test_proveedor_ia_invalido_cae_a_deepseek(monkeypatch):
    monkeypatch.setenv("PROVEEDOR_IA", "otro")
    assert ia_client._proveedor_ia() == "deepseek"


def test_vision_con_proveedor_deepseek_y_cliente_usa_deepseek(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = object()
    cliente._gemini_client = None
    llamados = []

    def _ds(prompt, imagen_bytes):
        llamados.append((prompt, imagen_bytes))
        return "descripcion"

    monkeypatch.setattr(cliente, "_deepseek_vision", _ds)
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "deepseek")
    assert cliente.vision("que ves?", b"\x89PNG\r\n") == "descripcion"
    assert llamados


def test_vision_con_proveedor_gemini_usa_gemini(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = None
    cliente._gemini_client = object()
    llamados = []

    def _gv(prompt, imagen_bytes):
        llamados.append((prompt, imagen_bytes))
        return "texto gemini"

    monkeypatch.setattr(cliente, "_gemini_vision", _gv)
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    assert cliente.vision("que ves?", b"\x89PNG\r\n") == "texto gemini"
    assert llamados


def test_vision_disponible_sigue_al_proveedor_activo(monkeypatch):
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = None
    cliente._gemini_client = object()
    assert cliente.vision_disponible() is True

    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "deepseek")
    cliente2 = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente2._sin_cuota = False
    cliente2._cooldown_until = 0.0
    cliente2._client = object()
    cliente2._gemini_client = None
    assert cliente2.vision_disponible() is True


def test_estado_incluye_proveedor_ia_y_no_vision_proveedor(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = None
    cliente._gemini_client = None
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    estado = cliente.estado()
    assert estado["proveedor_ia"] == "gemini"
    assert estado["texto_proveedor"] == "gemini"
    assert "vision_proveedor" not in estado


class _FakeResp:
    text = "respuesta"


class _FakeModels:
    def __init__(self, resp):
        self._resp = resp
        self.calls = []

    def generate_content(self, model, contents, config):
        self.calls.append((model, contents, config))
        return self._resp


class _FakeGemini:
    def __init__(self, models):
        self.models = models


def test_chat_con_proveedor_gemini_usa_gemini(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = object()
    cliente._gemini_client = object()
    llamados = []

    def _gc(prompt, fallback="", max_tokens=300, pensar=False):
        llamados.append((prompt, fallback, max_tokens, pensar))
        return "respuesta gemini"

    monkeypatch.setattr(cliente, "_gemini_chat", _gc)
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    assert cliente.chat("hola", max_tokens=500, pensar=True) == "respuesta gemini"
    assert llamados == [("hola", "", 500, True)]


def test_chat_proveedor_deepseek_no_usa_gemini(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = None
    cliente._gemini_client = object()
    llamados = []

    def _gc(prompt, fallback="", max_tokens=300, pensar=False):
        llamados.append(prompt)

    monkeypatch.setattr(cliente, "_gemini_chat", _gc)
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "deepseek")
    assert cliente.chat("hola", fallback="fb") == "fb"
    assert llamados == []


def test_chat_gemini_sin_cliente_cae_a_fallback(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = object()
    cliente._gemini_client = None
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    assert cliente.chat("hola", fallback="fb") == "fb"


def test_gemini_chat_usa_generate_content_y_config(monkeypatch):
    fake = _FakeGemini(_FakeModels(_FakeResp()))
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._gemini_client = fake
    out = cliente._gemini_chat("hola", max_tokens=500, pensar=True)
    assert out == "respuesta"
    model_name, contents, config = fake.models.calls[0]
    assert model_name == ia_client.GEMINI_MODEL
    assert contents == "hola"
    assert config.max_output_tokens == 500
    assert config.thinking_config is not None


def test_gemini_marcar_error_quota(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._gemini_client = object()
    cliente._gemini_marcar_error(Exception("quota exceeded"))
    assert cliente._sin_cuota is True


def test_gemini_marcar_error_key_invalida(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._gemini_client = object()
    cliente._gemini_marcar_error(Exception("API key not valid"))
    assert cliente._gemini_client is None


def test_gemini_marcar_error_rate_limit_setea_cooldown(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._gemini_client = object()
    cliente._gemini_marcar_error(Exception("429 rate limit"))
    assert cliente._cooldown_until > 0.0


def test_gemini_chat_respeta_cooldown(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = time.time() + 60
    cliente._client = None
    cliente._gemini_client = object()

    assert cliente._gemini_disponible() is False

    def _gc(prompt, fallback="", max_tokens=300, pensar=False):
        raise AssertionError("no deberia llamarse durante cooldown")

    monkeypatch.setattr(cliente, "_gemini_chat", _gc)
    monkeypatch.setattr(ia_client, "_proveedor_ia", lambda: "gemini")
    assert cliente.chat("hola", fallback="fb") == "fb"

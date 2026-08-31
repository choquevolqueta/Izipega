import ia_client


def test_proveedor_vision_default_es_deepseek(monkeypatch):
    monkeypatch.delenv("PROVEEDOR_VISION", raising=False)
    assert ia_client._proveedor_vision() == "deepseek"


def test_proveedor_vision_gemini(monkeypatch):
    monkeypatch.setenv("PROVEEDOR_VISION", "gemini")
    assert ia_client._proveedor_vision() == "gemini"


def test_proveedor_vision_invalido_cae_a_deepseek(monkeypatch):
    monkeypatch.setenv("PROVEEDOR_VISION", "otro")
    assert ia_client._proveedor_vision() == "deepseek"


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
    monkeypatch.setattr(ia_client, "_proveedor_vision", lambda: "deepseek")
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
    monkeypatch.setattr(ia_client, "_proveedor_vision", lambda: "gemini")
    assert cliente.vision("que ves?", b"\x89PNG\r\n") == "texto gemini"
    assert llamados


def test_estado_incluye_proveedor_vision(monkeypatch):
    cliente = ia_client.IAClient.__new__(ia_client.IAClient)
    cliente._sin_cuota = False
    cliente._cooldown_until = 0.0
    cliente._client = None
    cliente._gemini_client = None
    monkeypatch.setattr(ia_client, "_proveedor_vision", lambda: "deepseek")
    assert cliente.estado()["vision_proveedor"] == "deepseek"

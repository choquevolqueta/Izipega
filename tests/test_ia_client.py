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
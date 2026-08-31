"""
izicv_store.py
--------------
Estado y persistencia del "modo IZICV": flag de activacion y el lote de
ofertas capturadas durante el modo. Autocontenido para no tocar el flujo
normal de Izipega (perfil_store/historial quedan intactos).

Mismo patron que perfil_store: estado mutable expuesto via funciones
get_/set_ para que los modulos consumidores lean el valor actual.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

log = logging.getLogger("server")

IZICV_PATH = Path(__file__).parent / "izicv_state.json"


def _leer() -> dict:
    if IZICV_PATH.exists():
        try:
            data = json.loads(IZICV_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except Exception as e:
            log.warning(f"izicv: no pude leer {IZICV_PATH.name}: {e}")
    return {"activo": False, "ofertas": []}


def _escribir(estado: dict) -> None:
    try:
        IZICV_PATH.write_text(
            json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    except Exception as e:
        log.warning(f"izicv: no pude escribir {IZICV_PATH.name}: {e}")


def esta_activo() -> bool:
    return bool(_leer().get("activo"))


def activar() -> None:
    estado = _leer()
    estado["activo"] = True
    _escribir(estado)
    log.info("izicv: modo activado.")


def desactivar() -> None:
    _escribir({"activo": False, "ofertas": []})
    log.info("izicv: modo desactivado, lote borrado.")


def guardar_oferta(ctx: dict) -> None:
    """Anade la oferta analizada al lote. No-op si el modo esta inactivo."""
    if not esta_activo():
        return
    if not ctx or not ctx.get("cargo_objetivo"):
        return
    estado = _leer()
    estado.setdefault("ofertas", []).append(
        {
            "fecha": datetime.now().isoformat(timespec="seconds"),
            "cargo_objetivo": ctx.get("cargo_objetivo", ""),
            "empresa": ctx.get("empresa", ""),
            "score_idoneidad": ctx.get("score_idoneidad"),
            "keywords_faltantes": ctx.get("keywords_faltantes", []),
            "keywords_coincidentes": ctx.get("keywords_coincidentes", []),
            "keywords_ats": ctx.get("keywords_ats", []),
        }
    )
    _escribir(estado)
    log.info(f"izicv: oferta '{ctx['cargo_objetivo']}' agregada al lote ({len(estado['ofertas'])}).")


def cargar_ofertas() -> list[dict]:
    ofertas = _leer().get("ofertas")
    return ofertas if isinstance(ofertas, list) else []


def top_keywords_batch() -> list[dict]:
    """Cuenta cuantas veces aparece cada keyword_faltante en el lote actual,
    ordenado de mas a menos frecuente."""
    conteo: dict[str, dict] = {}
    for oferta in cargar_ofertas():
        for kw in oferta.get("keywords_faltantes", []):
            clave = (kw or "").strip().lower()
            if not clave:
                continue
            if clave not in conteo:
                conteo[clave] = {"keyword": kw.strip(), "veces": 0}
            conteo[clave]["veces"] += 1
    return sorted(conteo.values(), key=lambda x: x["veces"], reverse=True)
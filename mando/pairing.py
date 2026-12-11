"""Agregar un dispositivo desde otro que ya tiene sesión: un código de un solo uso (QR o enlace) que vence en
pocos minutos. Así no hace falta buscar el token para entrar desde un notebook u otro teléfono.

Los códigos viven solo en memoria (si el servidor se reinicia, dejan de servir) y se guarda solo su hash."""

import hashlib
import re
import secrets
import time
from typing import Any

PAIR_TTL = 300          # segundos
PAIR_MAX = 5            # códigos vigentes a la vez
ORIGIN_RE = re.compile(r"^https?://[A-Za-z0-9.\-]+(:\d{1,5})?$|^https?://\[[0-9a-fA-F:]+\](:\d{1,5})?$")

PAIRINGS: dict[str, dict[str, Any]] = {}


def _hash(code: str) -> str:
    return hashlib.sha256(code.encode()).hexdigest()


def _prune() -> None:
    now = time.time()
    for h in [h for h, p in PAIRINGS.items() if p["exp"] < now]:
        del PAIRINGS[h]


def create(by_label: str, by_id: str) -> tuple[str, dict[str, Any]]:
    """Código nuevo (los más viejos se descartan si ya hay PAIR_MAX vigentes)."""
    _prune()
    while len(PAIRINGS) >= PAIR_MAX:
        del PAIRINGS[min(PAIRINGS, key=lambda h: PAIRINGS[h]["exp"])]
    code = secrets.token_urlsafe(18)
    info = {"id": _hash(code)[:10], "exp": time.time() + PAIR_TTL, "by": by_label, "by_id": by_id}
    PAIRINGS[_hash(code)] = info
    return code, info


def valid(code: str) -> dict[str, Any] | None:
    _prune()
    return PAIRINGS.get(_hash(code)) if code else None


def use(code: str) -> dict[str, Any] | None:
    """Gasta el código: sirve una sola vez."""
    _prune()
    return PAIRINGS.pop(_hash(code), None) if code else None


def cancel(pair_id: str) -> bool:
    h = next((h for h, p in PAIRINGS.items() if p["id"] == pair_id), None)
    return bool(h) and PAIRINGS.pop(h, None) is not None

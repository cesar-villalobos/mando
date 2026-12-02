"""Estado persistente en disco: token, carpeta, sesión de Claude, modo, reglas y 2FA."""

from __future__ import annotations

import json
import os
import secrets
from typing import Any

from .config import STATE_FILE


def load_state() -> dict[str, Any]:
    try:
        return json.loads(STATE_FILE.read_text())
    except Exception:  # noqa: BLE001
        return {}


def save_state(data: dict[str, Any]) -> None:
    STATE_FILE.write_text(json.dumps(data, indent=2))
    STATE_FILE.chmod(0o600)


def ensure_token(state: dict[str, Any]) -> str:
    """Token de acceso. Uno nuevo se guarda al tiro: así el enlace/QR de --mostrar-acceso (u otro proceso
    que arranca a la vez, como el inicio automático) usa el mismo que el servidor."""
    env = os.getenv("ACCESS_TOKEN")
    if env or state.get("token"):
        return env or state["token"]
    token = secrets.token_urlsafe(24)
    if state:  # ya hay estado, solo le faltaba el token
        save_state({**state, "token": token})
        return token
    try:  # O_EXCL: si otro proceso lo creó recién, gana el suyo
        fd = os.open(STATE_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return load_state().get("token") or token
    except OSError:
        return token
    with os.fdopen(fd, "w") as f:
        json.dump({"token": token}, f, indent=2)
    return token


STATE = load_state()


ACCESS_TOKEN = ensure_token(STATE)


STATE["token"] = ACCESS_TOKEN


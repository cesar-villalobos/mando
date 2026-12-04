"""Sesiones de los dispositivos conectados (una por navegador, revocables)."""

from __future__ import annotations

import hashlib
import secrets
import time
from typing import Any

from .config import DEVICE_DAYS, SESSION_DAYS
from .hub import HUB
from .state import STATE, save_state


def ua_label(ua: str) -> str:
    """«iPhone · Safari», «Mac · Chrome», etc. a partir del User-Agent."""
    device = next((name for key, name in (("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"),
                                          ("Macintosh", "Mac"), ("Windows", "Windows"), ("Linux", "Linux"))
                   if key in ua), "Dispositivo")
    browser = next((name for key, name in (("Edg/", "Edge"), ("Firefox/", "Firefox"), ("CriOS", "Chrome"),
                                           ("Chrome/", "Chrome"), ("Safari/", "Safari")) if key in ua), "")
    if not ua:
        return "Cliente sin navegador"
    return f"{device} · {browser}" if browser else device


# Por qué terminó una sesión o una llave de dispositivo: se muestra en la página de entrada de ese dispositivo
ENDED_MAX = 300
ENDED_DAYS = 60
WHY_TEXT = {
    "revoked": "La sesión de este dispositivo se cerró desde {by}.",
    "logout": "Cerraste la sesión en este dispositivo.",
    "rotated": "Se rotó el token de acceso: entra con el token nuevo.",
    "totp": "Se activó el segundo factor: entra con el token y el código.",
    "expired": "La sesión de este dispositivo venció (dura {days} días).",
    "key_used": "Por seguridad, entra con el token: la llave de este dispositivo ya se había usado en otro navegador.",
    "key_expired": "Este dispositivo no se usó en {key_days} días: entra con el token.",
    "unknown": "El PC no reconoce la sesión de este dispositivo: entra con el token.",
}


class Sessions:
    """Una sesión por dispositivo. La cookie guarda un identificador aleatorio; aquí solo su hash.

    Además, cada dispositivo puede tener una «llave de dispositivo recordado» (en su almacenamiento local, aparte
    de la cookie): si pierde la sesión, la llave le abre una nueva sin el token. La llave sirve una sola vez (se
    cambia en cada uso), vence tras DEVICE_DAYS sin usarse y se anula al cerrar la sesión o rotar el token."""

    def __init__(self) -> None:
        self.data: dict[str, dict[str, Any]] = STATE.setdefault("sessions", {})
        self.keys: dict[str, dict[str, Any]] = STATE.setdefault("device_keys", {})
        self.ended: dict[str, dict[str, Any]] = STATE.setdefault("ended", {})
        self._last_saved: dict[str, float] = {}

    @staticmethod
    def _hash(raw: str) -> str:
        return hashlib.sha256(raw.encode()).hexdigest()

    def create(self, ip: str, ua: str) -> tuple[str, dict[str, Any]]:
        raw = secrets.token_urlsafe(32)
        h = self._hash(raw)
        now = time.time()
        info = {"id": h[:10], "created": now, "last_seen": now, "ip": ip, "ua": ua[:300], "label": ua_label(ua)}
        self.data[h] = info
        self.prune()
        save_state(STATE)
        return raw, info

    def get(self, raw: str | None, ip: str = "") -> dict[str, Any] | None:
        if not raw:
            return None
        h = self._hash(raw)
        info = self.data.get(h)
        if info is None:
            return None
        if time.time() - info["created"] > SESSION_DAYS * 86400:
            self.data.pop(h, None)
            self._end(h, "expired")
            save_state(STATE)
            return None
        info["last_seen"] = time.time()
        if ip:
            info["ip"] = ip
        if time.time() - self._last_saved.get(h, 0) > 300:  # no escribir el disco en cada petición
            self._last_saved[h] = time.time()
            for k in self.keys.values():   # usar el dispositivo mantiene viva su llave
                if k["session"] == h:
                    k["last_seen"] = time.time()
            save_state(STATE)
        return info

    def find(self, public_id: str) -> tuple[str, dict[str, Any]] | None:
        return next(((h, i) for h, i in self.data.items() if i["id"] == public_id), None)

    # ---------- por qué terminó ----------
    def _end(self, h: str, why: str, by: str = "") -> None:
        now = time.time()
        self.ended[h] = {"why": why, "at": now, "by": by}
        old = [k for k, v in self.ended.items() if now - v["at"] > ENDED_DAYS * 86400]
        old += sorted(self.ended, key=lambda k: self.ended[k]["at"])[:max(0, len(self.ended) - ENDED_MAX)]
        for k in set(old):
            self.ended.pop(k, None)

    def why(self, raw: str | None, kind: str = "session") -> str:
        """Texto para la página de entrada: por qué ya no sirve esta cookie (o esta llave)."""
        if not raw:
            return ""
        e = self.ended.get(self._hash(raw) if kind == "session" else "k" + self._hash(raw))
        why = e["why"] if e else "unknown"
        return WHY_TEXT.get(why, WHY_TEXT["unknown"]).format(by=(e or {}).get("by") or "otro dispositivo",
                                                             days=SESSION_DAYS, key_days=DEVICE_DAYS)

    # ---------- cerrar ----------
    def revoke(self, public_id: str, why: str = "revoked", by: str = "") -> dict[str, Any] | None:
        found = self.find(public_id)
        if found:
            h, info = found
            del self.data[h]
            self._end(h, why, by)
            self._drop_keys(lambda k: k["session"] == h, why, by)
        else:  # dispositivo recordado cuya sesión ya venció
            kh = next((kh for kh, k in self.keys.items() if k["id"] == public_id), None)
            if kh is None:
                return None
            info = self.keys.pop(kh)
            self._end(kh, why, by)
        from .push import (
            unsubscribe,  # el dispositivo cerrado deja de recibir avisos
        )
        unsubscribe(public_id)
        save_state(STATE)
        HUB.emit("revoked", session=public_id)  # el dispositivo afectado se desconecta al instante
        return info

    def revoke_all_except(self, public_id: str | None, why: str = "revoked", by: str = "") -> int:
        victims = [info["id"] for info in self.data.values() if info["id"] != public_id]
        victims += [k["id"] for k in self.keys.values()
                    if k["session"] not in self.data and k["id"] not in victims]   # recordados sin sesión
        for pid in victims:
            self.revoke(pid, why, by)
        return len(victims)

    def _drop_keys(self, match, why: str, by: str = "") -> None:
        for kh in [kh for kh, k in self.keys.items() if match(k)]:
            del self.keys[kh]
            self._end(kh, why, by)

    # ---------- dispositivo recordado ----------
    def issue_key(self, session: dict[str, Any]) -> str:
        """Llave nueva para el dispositivo de esta sesión (la anterior deja de servir). '' si están desactivadas."""
        found = self.find(session["id"])
        if not DEVICE_DAYS or not found:
            return ""
        h, info = found
        self._drop_keys(lambda k: k["session"] == h, "key_used")
        raw = secrets.token_urlsafe(32)
        now = time.time()
        self.keys["k" + self._hash(raw)] = {"id": "d" + self._hash(raw)[:9], "session": h, "label": info["label"],
                                            "ip": info["ip"], "created": now, "last_seen": now}
        info["key"] = True
        save_state(STATE)
        return raw

    def has_key(self, session: dict[str, Any]) -> bool:
        found = self.find(session["id"])
        return bool(found) and any(k["session"] == found[0] for k in self.keys.values())

    def check_key(self, raw: str) -> dict[str, Any] | None:
        """La llave sirve (sin usarla todavía): para pedir el código 2FA antes de gastarla."""
        if not raw or not DEVICE_DAYS:
            return None
        kh = "k" + self._hash(raw)
        k = self.keys.get(kh)
        if k and time.time() - k["last_seen"] > DEVICE_DAYS * 86400:
            del self.keys[kh]
            self._end(kh, "key_expired")
            save_state(STATE)
            return None
        return k

    def use_key(self, raw: str) -> dict[str, Any] | None:
        """Gasta la llave: cierra la sesión vieja de ese dispositivo (si queda) y devuelve sus datos."""
        k = self.check_key(raw)
        if not k:
            return None
        kh = "k" + self._hash(raw)
        del self.keys[kh]
        self._end(kh, "key_used")
        old = self.data.pop(k["session"], None)
        if old:
            self._end(k["session"], "unknown")
        save_state(STATE)
        return k

    def prune(self) -> None:
        now = time.time()
        for h in [h for h, i in self.data.items() if now - i["created"] > SESSION_DAYS * 86400]:
            del self.data[h]
            self._end(h, "expired")
        for kh in [kh for kh, k in self.keys.items() if now - k["last_seen"] > DEVICE_DAYS * 86400]:
            del self.keys[kh]
            self._end(kh, "key_expired")

    def listing(self, current: str | None) -> list[dict[str, Any]]:
        items = sorted(self.data.values(), key=lambda i: i["last_seen"], reverse=True)
        out = [{k: i[k] for k in ("id", "label", "ip", "created", "last_seen")}
               | {"current": i["id"] == current, "remembered": bool(i.get("key"))} for i in items]
        # Recordados cuya sesión venció: pueden volver sin token, así que también se muestran (y se pueden cerrar)
        out += [{k: v[k] for k in ("id", "label", "ip", "created", "last_seen")} | {"current": False, "remembered": True,
                                                                                    "asleep": True}
                for v in self.keys.values() if v["session"] not in self.data]
        return out


SESSIONS = Sessions()

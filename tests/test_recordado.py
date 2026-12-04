"""Retomar la sesión: dispositivo recordado, motivo en la página de entrada, QR sin sesiones duplicadas
y guardar el token en el gestor de contraseñas."""

import json
import time

from conftest import TOKEN
from test_browser import new_context
from test_totp import authed, code_at, enable, form

IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 Version/18.0 Mobile Safari/604.1"


def key_of(s) -> str:
    st, r = s.api("/api/cmd", {"cmd": "device_key", "have": False})
    assert st == 200 and len(r["key"]) > 30
    return r["key"]


def resume(s, key: str) -> tuple[int, dict]:
    st, _, raw = s.request("POST", "/resume", {"key": key})
    return st, json.loads(raw or b"{}")


def sessions(s) -> list[dict]:
    return s.api("/api/cmd", {"cmd": "sessions_list"})[1]["sessions"]


def entry(s, **headers) -> str:
    st, _, body = s.request("GET", "/", headers=headers)
    assert st == 200
    return body.decode()


def test_el_qr_no_acumula_sesiones(srv):
    srv.login()
    srv.login()                                    # escanear el QR otra vez con sesión abierta
    assert form(srv, "/login", token=TOKEN)[0] == 200   # y enviar el formulario
    assert len(sessions(srv)) == 1


def test_dispositivo_recordado_retoma_sin_token(srv):
    srv.login()
    key = key_of(srv)
    phone = srv.clone()                            # el mismo navegador sin la cookie
    st, r = resume(phone, key)
    assert st == 200 and r["ok"] and len(r["key"]) > 30 and r["key"] != key
    assert authed(phone)
    assert not authed(srv)                         # la cookie vieja de ese dispositivo ya no sirve
    assert len(sessions(phone)) == 1 and sessions(phone)[0]["remembered"]
    # La llave sirve una sola vez: una copia usada después no entra y dice por qué
    st, r = resume(srv.clone(), key)
    assert st == 401 and "ya se había usado" in r["why"]
    assert '"via": "dispositivo recordado"' in (srv.log.parent / ".mando-audit.jsonl").read_text()


def test_cerrar_o_rotar_anula_la_llave_y_lo_explica(srv):
    srv.login()
    key = key_of(srv)
    pc = srv.clone()
    pc.login()
    phone_id = next(x["id"] for x in sessions(pc) if not x["current"])
    assert pc.api("/api/cmd", {"cmd": "session_revoke", "arg": phone_id})[0] == 200
    st, r = resume(srv.clone(), key)
    assert st == 401 and "se cerró desde" in r["why"]
    assert "se cerró desde" in entry(srv)          # la página de entrada del dispositivo cerrado también


def test_rotar_el_token_anula_las_llaves_de_los_demas(make_server, tmp_path):
    s = make_server(ACCESS_TOKEN="")                # sin token fijo en .env, para poder rotarlo
    token = json.loads((tmp_path / "state.json").read_text())["token"]
    s.request("GET", f"/?token={token}")
    key = key_of(s)
    pc = s.clone()
    pc.request("GET", f"/?token={token}")
    mine = key_of(pc)
    assert pc.api("/api/cmd", {"cmd": "rotate_token"})[0] == 200
    st, r = resume(s.clone(), key)
    assert st == 401 and "rotó el token" in r["why"]
    assert resume(pc.clone(), mine)[0] == 200       # la del dispositivo que rotó sigue sirviendo


def test_motivos_en_la_pagina_de_entrada(srv):
    phone = srv.clone()
    assert "la app y Safari guardan la sesión por separado" in entry(phone, **{"User-Agent": IPHONE})
    assert "Safari" not in entry(phone)            # en otros navegadores no hace falta la nota
    phone.login()
    assert phone.request("POST", "/logout")[0] == 200
    assert "Cerraste la sesión" in entry(phone)
    body = phone.request("GET", "/", cookies=False, headers={"Cookie": "cr_session=inventada"})[2].decode()
    assert "no reconoce la sesión" in body


def test_con_2fa_pide_el_codigo_y_luego_gasta_la_llave(srv):
    srv.login()
    secret = enable(srv)
    key = key_of(srv)
    phone = srv.clone()
    st, r = resume(phone, key)
    assert st == 200 and r["ticket"] and "ok" not in r
    st, _ = form(phone, "/login", ticket=r["ticket"], code="000000")
    assert st == 401 and not authed(phone)
    st, _ = form(phone, "/login", ticket=r["ticket"], code=code_at(secret, 1))
    assert authed(phone)
    assert resume(srv.clone(), key)[0] == 401      # gastada


def test_llave_vencida_o_desactivada(make_server):
    s = make_server(DEVICE_DAYS="0")
    s.login()
    st, r = s.api("/api/cmd", {"cmd": "device_key", "have": False})
    assert st == 200 and r["key"] == "" and r["off"]
    assert resume(s.clone(), "x" * 40)[0] == 401


def test_llave_sin_cookie_tampoco_abre_con_llave_inventada(srv):
    st, r = resume(srv, "inventada" * 5)
    assert st == 401 and "entra con el token" in r["why"]
    st, _, _ = srv.request("POST", "/resume", {"key": "x"}, headers={"X-CR": ""})
    assert st == 403


def test_guardar_el_token_en_el_gestor(srv):
    assert srv.clone().request("GET", "/guardar-acceso", cookies=False)[0] == 401
    srv.login()
    st, _, body = srv.request("GET", "/guardar-acceso")
    page = body.decode()
    assert st == 200 and f'value="{TOKEN}"' in page and 'autocomplete="username"' in page
    assert 'data-resume="no"' in page
    assert form(srv, "/login", username="Mando", token=TOKEN)[0] == 200
    assert len(sessions(srv)) == 1                  # reusó la sesión


def test_retoma_en_el_navegador_sin_el_token(browser, make_server):
    s = make_server("basic")
    ctx = new_context(browser, s)
    page = ctx.new_page()
    page.goto(f"{s.base}/?token={TOKEN}")
    page.wait_for_function("localStorage.getItem('cr_dk')", timeout=10000)
    first = page.evaluate("localStorage.getItem('cr_dk')")
    ctx.clear_cookies()                            # se perdió la sesión
    page.goto(s.base + "/")
    page.wait_for_selector("#menu [data-cmd=new]", state="attached", timeout=10000)
    page.wait_for_function(f"localStorage.getItem('cr_dk') && localStorage.getItem('cr_dk') !== {first!r}")
    # Cerrar sesión borra la llave: vuelve a pedir el token y explica por qué
    page.evaluate("document.querySelector('#menu [data-cmd=logout]').click()")
    page.wait_for_selector("input[name=token]")
    assert page.evaluate("localStorage.getItem('cr_dk')") is None
    assert "Cerraste la sesión" in page.inner_text("form")
    ctx.close()


def test_llave_revocada_en_el_navegador_muestra_el_motivo(browser, make_server):
    s = make_server("basic")
    ctx = new_context(browser, s)
    page = ctx.new_page()
    page.goto(f"{s.base}/?token={TOKEN}")
    page.wait_for_function("localStorage.getItem('cr_dk')", timeout=10000)
    pc = s.clone()
    pc.login()
    phone_id = next(x["id"] for x in sessions(pc) if not x["current"])
    pc.api("/api/cmd", {"cmd": "session_revoke", "arg": phone_id})
    page.wait_for_selector("input[name=token]", timeout=10000)   # el evento «revoked» la saca al instante
    page.wait_for_selector("p.why")
    assert "se cerró desde" in page.inner_text("p.why")
    assert page.evaluate("localStorage.getItem('cr_dk')") is None
    time.sleep(0.2)
    ctx.close()

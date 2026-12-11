"""Agregar un dispositivo con un QR de un solo uso, y «↻ Reintentar» en las tareas que fallaron."""

from conftest import TOKEN
from test_browser import new_context
from test_recordado import sessions
from test_totp import authed, code_at, enable, form


def pair(s) -> dict:
    st, r = s.api("/api/cmd", {"cmd": "pair_start", "origin": s.base})
    assert st == 200 and r["ok"] and r["url"].startswith(s.base + "/?pair=") and r["ttl"] == 300
    return r


def test_qr_de_un_solo_uso(srv):
    srv.login()
    r = pair(srv)
    laptop = srv.clone()
    st, _, _ = laptop.request("GET", r["url"].removeprefix(srv.base), cookies=True)
    assert st == 200 and authed(laptop)
    assert len(sessions(srv)) == 2
    log = (srv.log.parent / ".mando-audit.jsonl").read_text()
    assert '"event": "pair_created"' in log and '"via": "agregado desde ' in log
    # Una segunda vez ya no sirve, y la página dice por qué
    other = srv.clone()
    st, _, body = other.request("GET", r["url"].removeprefix(srv.base))
    assert st == 401 and not authed(other) and "venció o ya se usó" in body.decode()


def test_cancelar_y_validaciones(srv):
    srv.login()
    r = pair(srv)
    assert srv.api("/api/cmd", {"cmd": "pair_cancel", "arg": r["id"]})[1]["cancelled"]
    other = srv.clone()
    assert other.request("GET", r["url"].removeprefix(srv.base))[0] == 401
    assert srv.api("/api/cmd", {"cmd": "pair_start", "origin": "javascript:alert(1)"})[0] == 400
    assert srv.clone().api("/api/cmd", {"cmd": "pair_start", "origin": srv.base})[0] == 401   # sin sesión, no
    # Un dispositivo que ya tiene sesión no gasta el código
    r = pair(srv)
    srv.request("GET", r["url"].removeprefix(srv.base))
    laptop = srv.clone()
    laptop.request("GET", r["url"].removeprefix(srv.base))
    assert authed(laptop)


def test_con_2fa_tambien_pide_el_codigo(srv):
    srv.login()
    secret = enable(srv)
    r = pair(srv)
    assert r["totp"]
    laptop = srv.clone()
    st, _, body = laptop.request("GET", r["url"].removeprefix(srv.base))
    assert st == 200 and not authed(laptop) and 'name="ticket"' in body.decode()
    ticket = body.decode().split('name="ticket" value="', 1)[1].split('"', 1)[0]
    form(laptop, "/login", ticket=ticket, code=code_at(secret, 1))
    assert authed(laptop)
    assert '"via": "agregado desde ' in (srv.log.parent / ".mando-audit.jsonl").read_text()


def test_qr_en_el_navegador_se_cierra_al_usarse(browser, make_server):
    s = make_server("basic")
    ctx = new_context(browser, s)
    page = ctx.new_page()
    page.goto(f"{s.base}/?token={TOKEN}")
    page.wait_for_selector("#menu [data-cmd=security]", state="attached")
    page.evaluate("document.querySelector('#menu [data-cmd=security]').click()")
    page.click("#pairStart")
    page.wait_for_selector("#pairUrl")
    url = page.inner_text("#pairUrl")
    assert url.startswith(s.base + "/?pair=")
    assert "Vence en 4:" in page.inner_text("#pairLeft") or "Vence en 5:" in page.inner_text("#pairLeft")
    other = browser.new_context(locale="es-CL", ignore_https_errors=True).new_page()
    other.goto(url)
    other.wait_for_selector("#menu [data-cmd=new]", state="attached")   # entró sin el token
    page.wait_for_selector("#dlg:not([open])", state="attached")       # el QR se cerró solo
    page.wait_for_selector("#log .info:has-text('📲 Dispositivo agregado')")
    other.context.close()
    ctx.close()


def test_reintentar_tarea_fallida(browser, make_server):
    s = make_server("falla")
    ctx = new_context(browser, s)
    page = ctx.new_page()
    page.goto(f"{s.base}/?token={TOKEN}")
    page.wait_for_selector("#input")
    page.fill("#input", "arregla el build")
    page.click("#send")
    page.wait_for_selector("#log .done .retry")
    assert "Terminó con error" in page.inner_text("#log .done")
    page.click("#log .done .retry")
    page.wait_for_selector("#log .done >> nth=1")
    assert "✅ Listo" in page.inner_text("#log .done >> nth=1")
    assert page.locator("#log .done >> nth=1").locator(".retry").count() == 0   # las que terminan bien no lo tienen
    users = page.locator("#log .msg.user").all_inner_texts()
    assert len(users) == 2 and all(u.startswith("arregla el build") for u in users)
    assert page.locator("#log .done .retry").first.is_disabled()
    ctx.close()

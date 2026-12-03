"""Interfaz en inglés: diccionario (i18n.js), selector de idioma, login, dictado y avisos."""

import json
import re

import pytest

from conftest import ROOT, TOKEN
from test_browser import new_context

I18N = (ROOT / "i18n.js").read_text(encoding="utf-8")
EN = json.loads(I18N.split("/*DICT*/", 1)[1].split("/*END*/", 1)[0])


def test_diccionario_valido():
    assert len(EN) > 900
    for k, v in EN.items():
        assert v.strip(), k
        # lo variable ({0}, {1}…) de la traducción tiene que venir del texto original
        assert set(re.findall(r"\{\d+\}", v)) <= set(re.findall(r"\{\d+\}", k)), k
        assert k == re.sub(r"\s+", " ", k).strip(), k


def test_menu_completo_en_ingles():
    """Cada opción del menú y cada botón fijo de ui.html tiene traducción."""
    html = (ROOT / "ui.html").read_text(encoding="utf-8")
    menu = html.split('<nav id="menu"', 1)[1].split("</nav>", 1)[0]
    labels = re.findall(r'</span>([^<]+)</button>', menu) + re.findall(r"<h4>([^<]+)</h4>", menu)
    assert len(labels) > 20
    assert [x for x in labels if x not in EN and x not in ("Jira",)] == []
    for attr in re.findall(r'(?:title|placeholder|aria-label)="([^"$]+)"', html.split("<body>", 1)[1].split("<script>", 1)[0]):
        if re.search(r"[a-záéíóúñ]{3}", attr) and attr not in ("Mando",):
            assert attr in EN, attr


def test_i18n_publico_y_login_traducible(srv):
    status, h, body = srv.request("GET", "/i18n.js", cookies=False)
    assert status == 200 and "javascript" in h.get("Content-Type", "") and b"/*DICT*/" in body
    status, _, body = srv.request("GET", "/", cookies=False)
    assert status == 200 and b'<script src="/i18n.js"></script>' in body


def ui(browser, s, locale, **kw):
    ctx = new_context(browser, s, locale=locale, **kw)
    page = ctx.new_page()
    page.goto(f"{s.base}/?token={TOKEN}")
    page.wait_for_selector("#menu [data-cmd=new]", state="attached")
    return ctx, page


def test_idioma_ingles_segun_el_navegador(browser, make_server):
    s = make_server("slow")   # un permiso de edición y termina
    ctx, page = ui(browser, s, "en-US")
    assert page.evaluate("document.documentElement.lang") == "en"
    assert page.text_content("#menu [data-cmd=new]").strip().endswith("New conversation")
    assert page.get_attribute("#input", "placeholder") == "Type a task…"
    assert page.get_attribute("#send", "title") == "Send"
    page.fill("#input", "Cerrar")                       # lo que escribe el usuario no se traduce
    page.click("#send")
    page.wait_for_selector("#log .card .actions button")
    assert page.inner_text("#log .card .actions button >> nth=0") == "✅ Approve"
    page.click("#log .card .actions button >> nth=0")
    page.wait_for_selector("#log .done")
    assert page.text_content("#log .done").startswith("✅ Done")
    assert page.locator("#log .msg.user").first.inner_text().startswith("Cerrar")
    # Diálogo generado por JavaScript
    page.evaluate("document.querySelector('#menu [data-cmd=rules]').click()")
    page.wait_for_selector("#dlg[open]")
    assert "⚖️ Approval rules" in page.inner_text("#dlgBody")
    ctx.close()


def test_idioma_espanol_y_cambio_desde_el_menu(browser, make_server):
    s = make_server("basic")
    ctx, page = ui(browser, s, "es-CL")
    assert page.evaluate("I18N.lang") == "es"
    assert page.text_content("#menu [data-cmd=new]").strip().endswith("Conversación nueva")
    page.evaluate("document.querySelector('#menu [data-cmd=lang]').click()")
    page.wait_for_selector("[data-lang-opt=en]")
    with page.expect_navigation():
        page.click("[data-lang-opt=en]")
    page.wait_for_selector("#menu [data-cmd=new]", state="attached")
    assert page.evaluate("I18N.lang") == "en" and page.evaluate("localStorage.getItem('cr_lang')") == "en"
    assert page.get_attribute("#input", "placeholder") == "Type a task…"
    page.evaluate("document.querySelector('#menu [data-cmd=lang]').click()")
    page.wait_for_selector("[data-lang-opt=auto]")
    with page.expect_navigation():
        page.click("[data-lang-opt=auto]")                # vuelve al idioma del navegador
    page.wait_for_selector("#menu [data-cmd=new]", state="attached")
    assert page.evaluate("I18N.lang") == "es" and page.evaluate("localStorage.getItem('cr_lang')") is None
    ctx.close()


def test_login_en_ingles(browser, make_server):
    s = make_server("basic")
    ctx = new_context(browser, s, locale="en-US")
    page = ctx.new_page()
    page.goto(f"{s.base}/")
    page.wait_for_selector("button")
    assert page.inner_text("button") == "Sign in"
    assert page.get_attribute("input[name=token]", "placeholder") == "Access token"
    page.fill("input[name=token]", "malo")
    page.click("button")
    page.wait_for_selector("p")
    assert page.inner_text("p") == "Wrong token"
    ctx.close()


@pytest.mark.parametrize("texto,esperado", [
    ("⚠️ no se pudo subir: rechazado", "⚠️ couldn't push: rechazado"),          # patrón con {0}
    ("🛂 💻 Ejecutar comando", "🛂 💻 Run command"),                            # emoji delante
    ("Edición de archivos ·", "File editing ·"),                                # puntuación al final
    ("Principal · /a/b · toca para renombrar o cerrar", "Main · /a/b · tap to rename or close"),
    ("Texto que no está en el diccionario", "Texto que no está en el diccionario"),
    ("lun, mié a las 09:00", "Mon, Wed at 09:00"),
])
def test_traduccion_de_textos_variables(browser, make_server, texto, esperado):
    s = make_server("basic")
    ctx, page = ui(browser, s, "en-US")
    assert page.evaluate("t => I18N.t(t)", texto) == esperado
    ctx.close()


def test_dictado_en_el_idioma_de_la_interfaz(browser, make_server):
    s = make_server("basic", FAKE_WHISPER="1")
    ctx, page = ui(browser, s, "en-US")
    page.wait_for_selector("#mic:not([hidden])")
    page.click("#mic")
    page.wait_for_selector("#mic.rec")
    assert "Recording" in page.get_attribute("#input", "placeholder")
    page.wait_for_timeout(1200)
    page.click("#mic")
    page.wait_for_function("document.querySelector('#input').value.includes('texto dictado')", timeout=10000)
    assert page.input_value("#input").endswith("[en]")            # Whisper recibió el idioma de la interfaz
    ctx.close()


def test_aviso_push_en_ingles():
    """El service worker usa el idioma que la página guardó en la Cache API."""
    node = __import__("shutil").which("node")
    if not node:
        pytest.skip("sin node")
    sw = (ROOT / "sw.js").read_text(encoding="utf-8")
    code = """
const handlers = {}, shown = [];
const self = { addEventListener: (n, f) => handlers[n] = f, skipWaiting() {}, clients: { claim() {} },
  registration: { showNotification: (t, o) => { shown.push([t, o.body]); return Promise.resolve(); } } };
let lang = 'en';
const caches = { open: async () => ({ match: async () => ({ text: async () => lang }) }) };
""" + sw + """
(async () => {
  for (const l of ['en', 'es']) {
    lang = l;
    let p; handlers.push({ data: { json: () => ({ k: 'done', d: 75, f: 2 }) }, waitUntil: x => p = x }); await p;
  }
  console.log(JSON.stringify(shown));
})();
"""
    r = __import__("subprocess").run([node, "-e", code], capture_output=True, text=True, timeout=20)
    assert r.returncode == 0, r.stderr
    shown = json.loads(r.stdout)
    assert shown[0] == ["Claude finished a task", "Took 1 min · changed 2 files. Open Mando to see the result."]
    assert shown[1] == ["Claude terminó una tarea", "Duró 1 min · cambió 2 archivos. Abre Mando para ver el resultado."]

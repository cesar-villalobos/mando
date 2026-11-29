"""Detener una tarea: sin tarjetas huérfanas aunque llegue una pregunta justo al interrumpir."""

import time

import pytest
from conftest import run_python


def test_pregunta_que_llega_al_detener_no_queda_abierta(make_server):
    s = make_server("detener_pregunta")
    s.login()
    s.api("/api/send", {"text": "algo largo"})
    s.wait_for(lambda e: e["type"] == "assistant")
    assert s.api("/api/cmd", {"cmd": "stop"})[0] == 200
    s.wait_for(lambda e: e["type"] == "info" and "Interrumpido" in e.get("text", ""))
    time.sleep(1)
    with pytest.raises(AssertionError, match="no llegó"):
        s.wait_for(lambda e: e["type"] == "question", timeout=2)       # ya no aparece la tarjeta
    st = s.api("/api/cmd", {"cmd": "status"})[1]["status"]
    assert st["pending"] == 0 and not st["busy"]
    assert "FAKE interrupt" in s.log.read_text()


def test_decision_cancelada_se_cierra_en_todos_lados(tmp_path):
    r = run_python(tmp_path, """
import asyncio
from mando.decisions import PENDING, Pending, wait_decision
from mando.hub import HUB
async def main():
    PENDING["p1"] = Pending(future=asyncio.get_running_loop().create_future(), kind="question", tab="t1")
    t = asyncio.create_task(wait_decision("p1"))
    await asyncio.sleep(0.05)
    t.cancel()
    try:
        await t
    except asyncio.CancelledError:
        pass
    ev = [e for e in HUB.history if e["type"] == "decided"]
    print(ev[-1]["ref"], ev[-1]["label"].split(":")[0], ev[-1]["tab"], "p1" in PENDING)
    # si el usuario pidió detener, el motivo es ese
    PENDING["p2"] = Pending(future=asyncio.get_running_loop().create_future(), kind="perm", tab="t1")
    t = asyncio.create_task(wait_decision("p2", lambda: True))
    await asyncio.sleep(0.05)
    t.cancel()
    try:
        await t
    except asyncio.CancelledError:
        pass
    print([e for e in HUB.history if e["type"] == "decided"][-1]["label"])
asyncio.run(main())
""")
    assert r.returncode == 0, r.stderr
    first, second = r.stdout.strip().splitlines()
    assert first == "p1 ↩️ Claude retiró esta solicitud t1 False"     # la retiró el agente, no el usuario
    assert second == "⏹️ Cancelada: detuviste la tarea"


def test_despues_de_detener_la_siguiente_tarea_pide_permisos(make_server):
    s = make_server("basic")
    s.login()
    s.api("/api/send", {"text": "una"})
    s.wait_for(lambda e: e["type"] == "perm")
    s.api("/api/cmd", {"cmd": "stop"})
    s.wait_for(lambda e: e["type"] == "decided" and "Cancelada" in e.get("label", ""))
    for _ in range(50):
        if not s.api("/api/cmd", {"cmd": "status"})[1]["status"]["busy"]:
            break
        time.sleep(0.1)
    s.api("/api/send", {"text": "otra"})
    perm, _ = s.wait_for(lambda e: e["type"] == "perm")                 # «detener» no afecta a la próxima
    assert perm["title"] == "💻 Ejecutar comando"



def two_pending(s):
    """Espera a que la pestaña tenga las dos aprobaciones en paralelo pendientes; devuelve sus refs."""
    for _ in range(100):
        st = s.api("/api/cmd", {"cmd": "status"})[1]["status"]
        if len(st.get("pending_refs", [])) == 2:
            return st["pending_refs"]
        time.sleep(0.1)
    raise AssertionError("no llegaron las dos aprobaciones")


def test_aprobar_todo_lo_de_esta_tarea(make_server):
    s = make_server("varios")
    s.login()
    s.api("/api/send", {"text": "revisa todo"})
    refs = two_pending(s)
    assert s.api("/api/decide", {"ref": refs[0], "choice": "t"})[0] == 200
    # las dos pendientes se aprueban, y lo que pide después ya no muestra tarjeta
    _, evs = s.wait_for(lambda e: e["type"] == "done")
    assert [e["label"] for e in evs if e["type"] == "decided"] == ["⏩ Aprobado · todo lo de esta tarea"] * 2
    assert sum(1 for e in evs if e["type"] == "perm") == 2
    assert any(e["type"] == "assistant" and e["text"] == "Resultados: Allow Allow Allow Allow" for e in evs)
    assert sum(1 for e in evs if e["type"] == "info" and e["text"].startswith("⏩ Aprobado (toda la tarea)")) == 2
    # solo valía para esa tarea: la siguiente vuelve a preguntar
    for _ in range(50):
        st = s.api("/api/cmd", {"cmd": "status"})[1]["status"]
        if not st["busy"]:
            break
        time.sleep(0.1)
    assert st["approve_task"] is False
    s.api("/api/send", {"text": "otra vez"})
    s.wait_for(lambda e: e["type"] == "perm" and e["ref"] not in refs)
    audit = (s.log.parent / ".mando-audit.jsonl").read_text()
    assert '"approve_task"' in audit and '"toda la tarea"' in audit


def test_volver_a_preguntar_en_la_tarea(make_server):
    s = make_server("varios")
    s.login()
    s.api("/api/send", {"text": "revisa todo"})
    refs = two_pending(s)
    s.api("/api/decide", {"ref": refs[0], "choice": "t"})
    j = s.api("/api/cmd", {"cmd": "approve_task_off"})[1]
    assert j["ok"]
    perm, _ = s.wait_for(lambda e: e["type"] == "perm" and e["ref"] not in refs)   # «git status» vuelve a preguntar
    assert "git status" in perm["detail"]

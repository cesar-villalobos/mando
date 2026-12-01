"""Resumen de cambios al terminar una tarea: herramientas de edición y, en git, todo lo que cambió."""

import json
import subprocess

import pytest
from conftest import run_python


def git(cwd, *args):
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True,
                   env={"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
                        "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin:/usr/local/bin", "HOME": str(cwd)})


def project(tmp_path, with_git=True):
    w = tmp_path / "proy"
    w.mkdir()
    (w / "app.py").write_text("def f():\n    return 1\n")
    (w / "viejo.txt").write_text("adiós\n")
    (w / "conf.ini").write_text("a=1\n")
    (w / "otro.py").write_text("antes\n")
    if with_git:
        git(w, "init", "-q")
        git(w, "add", ".")
        git(w, "commit", "-qm", "inicio")
        (w / "otro.py").write_text("cambio mío previo\n")   # cambio del usuario, anterior a la tarea
    return w


def run_task(make_server, w, **env):
    s = make_server("cambios", CLAUDE_WORKDIR=str(w), ALLOWED_ROOTS=str(w), **env)
    s.login()
    s.api("/api/send", {"text": "arregla f"})
    while True:
        ev, seen = s.wait_for(lambda e: e["type"] in ("perm", "done"))
        if ev["type"] == "done":
            break
        s.api("/api/decide", {"ref": ev["ref"], "choice": "y"})
    return s


def changes_event(s):
    ev, _ = s.wait_for(lambda e: e["type"] == "changes", timeout=8)
    return ev


def test_resumen_en_repositorio_git(make_server, tmp_path):
    w = project(tmp_path)
    s = run_task(make_server, w)
    ev = changes_event(s)
    files = {f["path"]: f for f in ev["files"]}
    assert set(files) == {"app.py", "conf.ini", "logo.png", "nuevo.py", "viejo.txt"}   # no «otro.py» (era previo)
    assert files["app.py"]["status"] == "modified" and files["app.py"]["add"] == 1 and files["app.py"]["del"] == 1
    assert [l["s"] for l in files["app.py"]["diff"]["lines"] if l["t"] == "add"] == ["    return 2"]
    assert files["nuevo.py"]["status"] == "added" and files["nuevo.py"]["diff"]["new_file"]
    assert files["viejo.txt"]["status"] == "deleted"            # hecho «con un comando»: lo ve git
    assert files["conf.ini"]["status"] == "modified"
    assert files["logo.png"].get("binary") and "diff" not in files["logo.png"]
    assert ev["git"] is True and ev["total"] == 5 and ev["tab"]
    # no toca el repositorio
    st = subprocess.run(["git", "-C", str(w), "status", "--porcelain"], capture_output=True, text=True).stdout
    assert " M otro.py" in st
    _, body = s.api("/api/cmd", {"cmd": "audit", "q": "cambios"})
    assert body["events"][0]["event"] == "changes" and body["events"][0]["files"] == 5


def test_sin_git_solo_las_herramientas(make_server, tmp_path):
    w = project(tmp_path, with_git=False)
    s = run_task(make_server, w)
    ev = changes_event(s)
    assert {f["path"] for f in ev["files"]} == {"app.py", "nuevo.py"} and ev["git"] is False


def test_desactivado(make_server, tmp_path):
    w = project(tmp_path)
    s = run_task(make_server, w, CHANGES_SUMMARY="0")
    with pytest.raises(AssertionError, match="no llegó"):
        s.wait_for(lambda e: e["type"] == "changes", timeout=2)


def test_solo_lo_cambiado_en_la_tarea(tmp_path):
    w = project(tmp_path)   # otro.py ya tiene un cambio previo
    code = f"""
from pathlib import Path
from mando.changes import Tracker
w = Path({str(w)!r})
t = Tracker(str(w))
(w / "otro.py").write_text("cambio mío previo\\nmás de la tarea\\n")
s = t.summary()
f = s["files"][0]
print(s["total"], f["path"], f["add"], f["del"], [l["s"] for l in f["diff"]["lines"] if l["t"] == "add"])
t2 = Tracker(str(w))
print(t2.summary())
"""
    r = run_python(tmp_path, code)
    assert r.returncode == 0, r.stderr
    out = r.stdout.splitlines()
    assert out[0] == "1 otro.py 1 0 ['más de la tarea']"     # solo la línea nueva, no el cambio previo
    assert out[1] == "None"                                     # sin cambios: sin resumen


def test_deshacer_los_cambios_de_una_tarea(make_server, tmp_path):
    w = project(tmp_path)
    s = run_task(make_server, w)
    ev = changes_event(s)
    assert ev["undo"] and ev["undoable"] == 5                      # incluye el binario nuevo (logo.png)
    (w / "conf.ini").write_text("a=9\n")                          # el usuario lo cambió después: no se toca
    st, j = s.api("/api/cmd", {"cmd": "undo_changes", "arg": ev["undo"]})
    assert st == 200, j
    assert sorted(j["done"]) == ["app.py", "logo.png", "nuevo.py", "viejo.txt"]
    assert j["skipped"] == [{"path": "conf.ini", "reason": "cambió después de la tarea"}]
    assert (w / "app.py").read_text() == "def f():\n    return 1\n"
    assert not (w / "nuevo.py").exists() and not (w / "logo.png").exists()   # los creados se borran
    assert (w / "viejo.txt").read_text() == "adiós\n"              # el borrado «con un comando» vuelve
    assert (w / "conf.ini").read_text() == "a=9\n"
    assert (w / "otro.py").read_text() == "cambio mío previo\n"    # lo previo a la tarea, intacto
    info, _ = s.wait_for(lambda e: e["type"] == "info" and e["text"].startswith("↩️"))
    assert "4 archivos" in info["text"] and "conf.ini (cambió después de la tarea)" in info["text"]
    s.wait_for(lambda e: e["type"] == "changes_undone" and e["ref"] == ev["undo"])
    assert s.api("/api/cmd", {"cmd": "undo_changes", "arg": ev["undo"]})[0] == 410   # una sola vez
    audit = (s.log.parent / ".mando-audit.jsonl").read_text()
    assert '"undo_changes"' in audit


def test_deshacer_fuera_de_las_carpetas_permitidas(tmp_path):
    code = """
import json
from pathlib import Path
from mando import changes
w = Path.cwd() / "w"; w.mkdir(); f = w / "a.txt"; f.write_text("antes")
t = changes.Tracker(str(w)); t.before_tool("Write", {"file_path": str(f)}); f.write_text("después")
ev = t.summary()
r = changes.undo(ev["undo"], allowed=lambda p: False)
print(json.dumps([r, f.read_text(), changes.undo("nada")]))
"""
    p = run_python(tmp_path, code)
    assert p.returncode == 0, p.stderr
    r, content, missing = json.loads(p.stdout.strip().splitlines()[-1])
    assert r == {"done": [], "skipped": [{"path": "a.txt", "reason": "fuera de las carpetas permitidas"}]}
    assert content == "después" and missing is None

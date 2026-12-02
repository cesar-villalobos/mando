"""@archivos y commit/push/PR desde el resumen de cambios (mando/gitops.py)."""
import subprocess

from test_cambios import changes_event, run_task
from test_cambios import project as base_project

from mando import gitops


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True).stdout


def project(tmp_path):
    w = base_project(tmp_path)
    git(w, "config", "user.name", "Prueba")          # identidad local: el PC del usuario ya la tiene
    git(w, "config", "user.email", "t@t")
    return w


def test_buscar_archivos(tmp_path):
    w = tmp_path / "p"
    (w / "src" / "auth").mkdir(parents=True)
    for f in ("src/app.py", "src/auth/login.py", "README.md", "src/auth/test_login.py"):
        (w / f).write_text("x")
    (w / "node_modules" / "lib").mkdir(parents=True)
    (w / "node_modules" / "lib" / "login.js").write_text("x")       # sin git: se saltan carpetas pesadas
    gitops._cache.clear()
    assert gitops.find_files(str(w), "login") == ["src/auth/login.py", "src/auth/test_login.py"]
    assert gitops.find_files(str(w), "srcap")[0] == "src/app.py"      # letras en orden, aunque no seguidas
    assert gitops.find_files(str(w), "readme")[0] == "README.md"
    assert len(gitops.find_files(str(w), "")) == 4
    # en un repo: lo versionado y lo nuevo, sin lo ignorado
    git(w, "init", "-q")
    (w / ".gitignore").write_text("secreto.txt\n")
    (w / "secreto.txt").write_text("x")
    gitops._cache.clear()
    assert "secreto.txt" not in gitops.find_files(str(w), "secreto")


def test_commit_solo_de_los_archivos_de_la_tarea(tmp_path):
    w = project(tmp_path)                                  # otro.py tiene un cambio previo del usuario
    remote = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    git(w, "remote", "add", "origin", str(remote))
    (w / "app.py").write_text("def f():\n    return 2\n")
    (w / "nuevo.py").write_text("print(1)\n")
    (w / "viejo.txt").unlink()
    inf = gitops.info(str(w))
    assert inf["repo"] and inf["remote"] and inf["branch"] in ("main", "master")
    r = gitops.commit(str(w), ["app.py", "nuevo.py", "viejo.txt"], "Arregla f\n\n- app.py", push=True)
    assert r["ok"] and r["files"] == 3 and r["pushed"], r
    log = git(w, "show", "--stat", "--format=%s%n%b", "HEAD")
    assert "Arregla f" in log and "app.py" in log and "nuevo.py" in log and "viejo.txt" in log
    assert "otro.py" not in log                                       # lo del usuario queda sin commit
    assert "otro.py" in git(w, "status", "--short")
    assert git(remote, "log", "--format=%s", "-1") .strip() == "Arregla f"   # se subió
    # otra vez lo mismo: ya no hay cambios
    assert gitops.commit(str(w), ["app.py"], "x")["error"].startswith("Esos archivos no tienen cambios")


def test_commit_en_rama_nueva_y_rutas_invalidas(tmp_path):
    w = project(tmp_path)
    (w / "app.py").write_text("y\n")
    assert gitops.commit(str(w), ["../fuera.txt"], "x")["error"] == "No hay archivos válidos para el commit"
    assert gitops.commit(str(w), [".git/config"], "x")["error"] == "No hay archivos válidos para el commit"
    assert gitops.commit(str(w), ["app.py"], "  ")["error"] == "Escribe un mensaje para el commit"
    assert "inválido" in gitops.commit(str(w), ["app.py"], "x", branch="mala rama")["error"]
    r = gitops.commit(str(w), ["app.py"], "En rama", branch="mando/arregla-f", pr=True)
    assert r["ok"] and r["branch"] == "mando/arregla-f"
    assert "push_error" in r                                          # sin remoto: el commit queda, el push no
    assert gitops.info(str(tmp_path))["repo"] is False


def test_commit_desde_la_api(make_server, tmp_path):
    w = project(tmp_path)
    s = run_task(make_server, w)
    ev = changes_event(s)
    assert ev["git"] and ev["cid"]
    st, j = s.api("/api/cmd", {"cmd": "files", "arg": "app"})
    assert st == 200 and j["files"][0] == "app.py"
    paths = [f["path"] for f in ev["files"]]
    assert s.api("/api/cmd", {"cmd": "git_commit", "paths": ["/etc/passwd"], "message": "x"})[0] == 400
    st, j = s.api("/api/cmd", {"cmd": "git_commit", "paths": paths, "message": "Arregla f", "ref": ev["cid"]})
    assert st == 200 and j["sha"], j
    done, _ = s.wait_for(lambda e: e["type"] == "changes_committed")
    assert done["ref"] == ev["cid"] and done["sha"] == j["sha"]
    info = next(e for e in s.events if e["type"] == "info" and e["text"].startswith("✔️ Commit"))
    assert j["sha"] in info["text"]
    assert "otro.py" in git(w, "status", "--short")                 # lo previo del usuario, intacto
    assert '"git_commit"' in (s.log.parent / ".mando-audit.jsonl").read_text()

"""Instalación en un paso: install.sh / install.ps1 y la configuración guiada (server.py --configurar)."""
import os
import shutil
import stat
import subprocess
import sys

from conftest import ROOT

from mando.instalar import fill_env, quote


def configurar(tmp_path, *args, **env):
    """Corre la configuración guiada sin preguntas, con HOME y .env temporales."""
    e = {k: v for k, v in os.environ.items()
         if not k.upper().endswith("_PROXY") and not k.startswith(("ANTHROPIC_", "CR_", "CLAUDE_", "ALLOWED_"))}
    e.update(HOME=str(tmp_path), CR_ENV_FILE=str(tmp_path / ".env"), STATE_FILE=str(tmp_path / "state.json"),
             CR_AUTOSTART_DRYRUN="1", CR_AUTOSTART_OS="Linux", PYTHONUNBUFFERED="1", **({"MANDO_LANG": "es"} | env))
    return subprocess.run([sys.executable, str(ROOT / "server.py"), "--configurar", "--si", *args],
                          cwd=ROOT, env=e, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL,
                          check=False)


def test_configuracion_guiada_crea_el_env_y_muestra_el_qr(tmp_path):
    proj = tmp_path / "proyectos" / "app"
    proj.mkdir(parents=True)
    r = configurar(tmp_path, "--carpeta", str(proj), "--puerto", "8799", "--sin-inicio",
                   ANTHROPIC_BASE_URL="https://gateway.example.invalid", HTTPS_PROXY="http://proxy:8080")
    assert r.returncode == 0, r.stdout + r.stderr
    env = (tmp_path / ".env").read_text()
    assert f"CLAUDE_WORKDIR={proj}" in env
    assert f"ALLOWED_ROOTS={tmp_path / 'proyectos'}" in env                 # la carpeta de arriba, dentro de HOME
    assert "PORT=8799" in env
    assert "ANTHROPIC_BASE_URL=https://gateway.example.invalid" in env      # copiadas de la terminal
    assert "HTTPS_PROXY=http://proxy:8080" in env
    assert stat.S_IMODE((tmp_path / ".env").stat().st_mode) == 0o600       # solo tu usuario
    assert "BIND_HOST=0.0.0.0" in env                                       # el resto, como en el ejemplo
    out = r.stdout
    assert "1/4" in out and "4/4" in out
    assert "https://gateway" not in out                                     # los valores no se muestran
    assert ":8799/?token=" in out                                           # el QR/enlace, con el puerto nuevo
    assert "python server.py" in out                                        # sin arranque automático: cómo iniciarlo


def test_configuracion_respeta_un_env_existente_e_instala_el_inicio(tmp_path):
    (tmp_path / ".env").write_text("PORT=8798\nCLAUDE_WORKDIR=/algo\n")
    r = configurar(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / ".env").read_text() == "PORT=8798\nCLAUDE_WORKDIR=/algo\n"   # no se toca
    assert "se mantiene" in r.stdout
    assert "Arranque automático instalado" in r.stdout                      # con --si, sí lo instala
    unit = tmp_path / ".config/systemd/user/mando.service"
    assert unit.exists() and "server.py" in unit.read_text()
    assert ":8798/?token=" in r.stdout


def test_completar_el_env():
    tpl = "# comentario\nPORT=8765\nCLAUDE_WORKDIR=~/x\n# ALLOWED_ROOTS=nada\nOTRA=1\n"
    out = fill_env(tpl, {"PORT": "9000", "CLAUDE_WORKDIR": "/mi carpeta", "NUEVA": "v"})
    assert "PORT=9000" in out and 'CLAUDE_WORKDIR="/mi carpeta"' in out
    assert "# ALLOWED_ROOTS=nada" in out and "OTRA=1" in out               # comentarios y demás, intactos
    assert out.rstrip().endswith("NUEVA=v")                                 # lo que no estaba, al final
    assert quote('"ya"') == '"ya"' and quote("sin_espacios") == "sin_espacios"


def test_scripts_de_instalacion():
    sh = ROOT / "install.sh"
    assert os.access(sh, os.X_OK)
    assert subprocess.run(["bash", "-n", str(sh)], check=False).returncode == 0
    text = sh.read_text()
    assert "server.py --configurar" in text and "requirements.txt" in text and "set -euo pipefail" in text
    ps = (ROOT / "install.ps1").read_text()
    assert "server.py --configurar" in ps and "requirements.txt" in ps
    if shutil.which("pwsh"):   # si hay PowerShell, al menos que se pueda leer
        r = subprocess.run(["pwsh", "-NoProfile", "-Command",
                            f"$null = [System.Management.Automation.Language.Parser]::ParseFile('{ROOT / 'install.ps1'}', [ref]$null, [ref]$e); exit $e.Count"],
                           check=False)
        assert r.returncode == 0


def test_configuracion_en_ingles_con_las_opciones_en_ingles(tmp_path):
    proj = tmp_path / "projects" / "app"
    proj.mkdir(parents=True)
    r = configurar(tmp_path, "--yes", "--folder", str(proj), "--port", "8798", "--no-autostart", MANDO_LANG="en")
    assert r.returncode == 0, r.stdout + r.stderr
    out = r.stdout
    assert "Mando · guided setup" in out and "1/4 · Checking the computer" in out and "4/4 · Autostart" in out
    assert "🎉 Done. Scan the QR code" in out and "Mando 0" not in out
    assert "Revisando" not in out and "Listo" not in out
    assert "ready. Open it on your phone" in out                       # el banner del QR también
    env = (tmp_path / ".env").read_text()
    assert f"CLAUDE_WORKDIR={proj}" in env and "PORT=8798" in env and "MANDO_LANG=en" in env


def test_idioma_de_la_consola(monkeypatch):
    from mando import consola
    for k in ("MANDO_LANG", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("LANG", "es_CL.UTF-8")
    assert consola.detect() == "es"
    monkeypatch.setenv("LANG", "en_US.UTF-8")
    assert consola.detect() == "en"
    monkeypatch.setenv("LC_ALL", "es_ES.UTF-8")
    assert consola.detect() == "es"
    monkeypatch.setenv("MANDO_LANG", "en")
    assert consola.detect() == "en"
    # Todo lo traducible tiene los mismos {campos} en los dos idiomas
    import re
    for k, v in consola.EN.items():
        assert set(re.findall(r"\{(\w+)\}", k)) == set(re.findall(r"\{(\w+)\}", v)), k


def test_server_en_ingles(tmp_path):
    e = {k: v for k, v in os.environ.items() if not k.upper().endswith("_PROXY")}
    e.update(HOME=str(tmp_path), CR_ENV_FILE=str(tmp_path / ".env"), STATE_FILE=str(tmp_path / "state.json"),
             CR_NO_DOTENV="1", MANDO_LANG="en", CR_AUTOSTART_DRYRUN="1", CR_AUTOSTART_OS="Linux",
             CLAUDE_WORKDIR=str(tmp_path), ALLOWED_ROOTS=str(tmp_path))
    run = lambda *a: subprocess.run([sys.executable, str(ROOT / "server.py"), *a], cwd=tmp_path, env=e,  # noqa: E731
                                    capture_output=True, text=True, timeout=60, check=False)
    h = run("--help").stdout
    assert "control Claude Code from your phone" in h and "--show-access" in h and "--install-autostart" in h
    r = run("--show-access")
    assert r.returncode == 0 and "ready. Open it on your phone" in r.stdout and "On this computer:" in r.stdout
    r = run("--install-autostart")
    assert r.returncode == 0 and "✅ Autostart installed (systemd user service)." in r.stdout
    assert "Autostart: installed" in run("--autostart-status").stdout
    assert "Autostart removed." in run("--remove-autostart").stdout


def test_install_sh_en_ingles(tmp_path):
    """Los mensajes del instalador siguen el idioma del sistema (sin Python adecuado, avisa y sale)."""
    bash = shutil.which("bash")
    if not bash:
        import pytest
        pytest.skip("sin bash")
    fake = tmp_path / "bin"   # un PATH sin Python (solo lo que el script usa antes de buscarlo)
    fake.mkdir()
    (fake / "dirname").symlink_to(shutil.which("dirname"))
    for lang, msg in (("en_US.UTF-8", "Python 3.10 or newer is required"), ("es_CL.UTF-8", "Se necesita Python 3.10")):
        r = subprocess.run([bash, str(ROOT / "install.sh")], env={"PATH": str(fake), "LANG": lang, "HOME": str(tmp_path)},
                           capture_output=True, text=True, timeout=30, check=False)
        assert r.returncode == 1 and msg in r.stdout, r.stdout + r.stderr

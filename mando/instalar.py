"""Configuración guiada: deja Mando listo para usar en unos pasos (python server.py --configurar).

La llaman install.sh (macOS/Linux) e install.ps1 (Windows) después de crear el entorno e
instalar las dependencias, pero también sirve sola para revisar o rehacer la configuración.

No importa la configuración de Mando (mando.config): esa lee el .env al cargarse, y aquí lo
estamos creando. Los pasos que necesitan el .env nuevo (arranque automático y QR) se corren en
un proceso aparte.

Opciones (para usarla sin preguntas, p. ej. en un script):
    --si             acepta lo propuesto sin preguntar
    --carpeta RUTA   carpeta del proyecto (CLAUDE_WORKDIR)
    --raiz RUTA      carpetas permitidas (ALLOWED_ROOTS), separadas por coma
    --puerto N       puerto del servidor
    --sin-inicio     no instala el arranque automático
    --voz            instala el dictado con Whisper (requirements-voz.txt)
"""
from __future__ import annotations

import argparse
import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

from .consola import LANG, _

APP_DIR = Path(__file__).resolve().parent.parent
GATEWAY_HINTS = ("ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_API_KEY", "ANTHROPIC_CUSTOM_HEADERS",
                 "ANTHROPIC_MODEL", "CLAUDE_CODE_USE_BEDROCK", "CLAUDE_CODE_USE_VERTEX", "AWS_REGION",
                 "AWS_PROFILE", "CLOUD_ML_REGION", "ANTHROPIC_VERTEX_PROJECT_ID", "HTTPS_PROXY", "HTTP_PROXY",
                 "NO_PROXY", "NODE_EXTRA_CA_CERTS")


def env_file() -> Path:
    return Path(os.getenv("CR_ENV_FILE") or APP_DIR / ".env")


class Wizard:
    def __init__(self, args: argparse.Namespace):
        self.args = args
        self.interactive = not args.si and sys.stdin.isatty()

    # -- preguntas ------------------------------------------------------------
    def ask(self, question: str, default: str) -> str:
        if not self.interactive:
            print(f"   {_(question)}: {default}")
            return default
        try:
            ans = input(f"   {_(question)} [{default}]: ").strip()
        except EOFError:
            ans = ""
        return ans or default

    def yes(self, question: str, default: bool) -> bool:
        question = _(question)
        if not self.interactive:
            print(f"   {question} {_('sí') if default else 'no'}")
            return default
        opts = _("S/n" if default else "s/N")
        try:
            ans = input(f"   {question} [{opts}]: ").strip().lower()
        except EOFError:
            ans = ""
        return default if not ans else ans in ("s", "si", "sí", "y", "yes")

    # -- pasos ----------------------------------------------------------------
    def check(self) -> bool:
        print(_("\n1/4 · Revisando el equipo"))
        ok = sys.version_info >= (3, 10)
        print(f"   {'✅' if ok else '❌'} Python {sys.version.split()[0]}" + ("" if ok else _(" (se necesita 3.10 o más nuevo)")))
        try:
            import claude_agent_sdk  # noqa: F401
            print(_("   ✅ claude-agent-sdk instalado"))
        except ImportError:
            print(_("   ❌ Falta claude-agent-sdk: corre  pip install -r requirements.txt  (o ./install.sh)"))
            ok = False
        cli = shutil.which("claude")
        where = _("en {cli}", cli=cli) if cli else _("no está en el PATH: Mando usa el que trae claude-agent-sdk")
        print(f"   {'✅' if cli else 'ℹ️ '} Claude Code {where}")
        if shutil.which("codex"):
            print(_("   ✅ Codex CLI encontrado: podrás elegirlo al crear una pestaña"))
        if shutil.which("git"):
            print(_("   ✅ git encontrado (resumen de cambios, deshacer y commit)"))
        return ok

    def write_env(self) -> None:
        print(_("\n2/4 · Configuración (.env)"))
        f = env_file()
        if f.exists():
            print(_("   ✅ Ya tienes {f}: se mantiene tal cual. (Para cambiar algo, edítalo y reinicia Mando.)", f=f))
            return
        home = Path.home()
        default_dir = self.args.carpeta or str(next((p for p in (home / "proyectos", home / "projects", home / "code")
                                                     if p.is_dir()), home))
        workdir = Path(self.ask("Carpeta del proyecto con el que trabajarás", default_dir)).expanduser()
        if not workdir.is_dir() and self.yes(_("{workdir} no existe. ¿Crearla?", workdir=workdir), True):
            workdir.mkdir(parents=True, exist_ok=True)
        parent = workdir.parent if workdir.parent != home and home in workdir.parents else workdir
        roots = self.args.raiz or self.ask("Carpetas que podrás elegir desde el celular (separadas por coma)", str(parent))
        port = self.args.puerto or self.ask("Puerto", str(free_port(8765)))
        # El idioma de la consola queda fijo en el .env: el arranque automático no ve el de la terminal
        values = {"CLAUDE_WORKDIR": str(workdir), "ALLOWED_ROOTS": roots, "PORT": str(port), "MANDO_LANG": LANG}
        found = [k for k in GATEWAY_HINTS if os.environ.get(k)]
        if found:
            print(_("   Encontré en tu terminal: {found}", found=", ".join(found)))
            print(_("   (el arranque automático no ve las variables de la terminal; en .env sí las tendrá)"))
            if self.yes("¿Copiarlas al .env?", True):
                values.update({k: os.environ[k] for k in found})
        text = fill_env((APP_DIR / ".env.example").read_text(encoding="utf-8"), values)
        f.write_text(text, encoding="utf-8")
        try:
            f.chmod(0o600)
        except OSError:
            pass
        print(_("   ✅ Creado {f} (solo tu usuario puede leerlo)", f=f))
        if os.environ.get("ANTHROPIC_AUTH_TOKEN") or os.environ.get("ANTHROPIC_API_KEY"):
            print(_("   ℹ️  Contiene tu clave del gateway: no lo compartas ni lo subas a git (ya está en .gitignore)."))

    def voice(self) -> None:
        print(_("\n3/4 · Dictado por voz (opcional)"))
        want = self.args.voz or self.yes("¿Instalar el dictado con Whisper en este PC? (≈ 200 MB; el audio no sale de tu red)", False)
        if not want:
            print(_("   Puedes instalarlo después con  pip install -r requirements-voz.txt"))
            return
        r = subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", str(APP_DIR / "requirements-voz.txt")],
                           check=False)
        print(_("   ✅ Dictado con Whisper instalado" if r.returncode == 0 else
                "   ⚠️  No se pudo instalar (revisa la conexión o el proxy); Mando funciona igual sin él."))

    def autostart(self) -> bool:
        print(_("\n4/4 · Arranque automático"))
        if self.args.sin_inicio or not self.yes("¿Que Mando se inicie solo cada vez que inicias sesión en este PC?", True):
            print(_("   Para iniciarlo a mano:  python server.py   (desde esta carpeta, con el entorno .venv)"))
            return False
        r = run_server("--instalar-inicio")
        return r == 0


def fill_env(template: str, values: dict[str, str]) -> str:
    """Completa las líneas KEY= del ejemplo; las que no están, se agregan al final."""
    out, done = [], set()
    for line in template.splitlines():
        key = line.split("=", 1)[0].strip() if "=" in line and not line.lstrip().startswith("#") else ""
        if key in values:
            out.append(f"{key}={quote(values[key])}")
            done.add(key)
        else:
            out.append(line)
    extra = [f"{k}={quote(v)}" for k, v in values.items() if k not in done]
    if extra:
        out += ["", _("# ---------- Copiado de tu terminal al configurar ----------"), *extra]
    return "\n".join(out) + "\n"


def quote(v: str) -> str:
    return f'"{v}"' if any(c in v for c in " #'\"") and not (v.startswith('"') and v.endswith('"')) else v


def free_port(start: int) -> int:
    for port in range(start, start + 20):
        with socket.socket() as s:
            try:
                s.bind(("0.0.0.0", port))
                return port
            except OSError:
                continue
    return start


def run_server(*args: str) -> int:
    """server.py en otro proceso, para que lea el .env recién creado."""
    return subprocess.run([sys.executable, str(APP_DIR / "server.py"), *args], cwd=APP_DIR, check=False).returncode


def main(argv: list[str]) -> int:
    # Cada opción tiene también su nombre en inglés (--yes, --folder, --roots, --port, --no-autostart, --voice)
    p = argparse.ArgumentParser(prog="server.py --configurar", description=_("Configuración guiada de Mando"))
    p.add_argument("--configurar", "--setup", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("--si", "--yes", action="store_true", help=_("acepta lo propuesto sin preguntar"))
    p.add_argument("--carpeta", "--folder", help=_("carpeta del proyecto (CLAUDE_WORKDIR)"))
    p.add_argument("--raiz", "--roots", help=_("carpetas permitidas (ALLOWED_ROOTS)"))
    p.add_argument("--puerto", "--port", type=int, help=_("puerto del servidor"))
    p.add_argument("--sin-inicio", "--no-autostart", action="store_true", help=_("no instala el arranque automático"))
    p.add_argument("--voz", "--voice", action="store_true", help=_("instala el dictado con Whisper"))
    args = p.parse_args(argv)
    print(_("🛠️  Mando · configuración guiada") + ("" if sys.stdin.isatty() and not args.si else _(" (sin preguntas)")))
    w = Wizard(args)
    if not w.check():
        print(_("\n❌ Corrige lo de arriba y vuelve a correr la configuración."))
        return 1
    w.write_env()
    w.voice()
    started = w.autostart()
    print("\n" + "─" * 64)
    print(_("🎉 Listo. Escanea el QR con el celular (en la misma red Wi-Fi o por la VPN):"))
    run_server("--mostrar-acceso")
    if not started:
        print(_("\nInicia el servidor con:  python server.py"))
    print(_("Dentro de Mando, ☰ → ❓ Ayuda y guía explica cada función."))
    return 0

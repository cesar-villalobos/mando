"""Idioma de la consola (configuración guiada, banner, arranque automático y opciones de server.py).

Los textos se escriben en español; en inglés se traducen con EN. El idioma sale de MANDO_LANG (es/en) o, si no
está, del idioma del sistema (LC_ALL, LC_MESSAGES, LANG o la configuración regional): español si empieza por
«es», inglés en los demás casos. No importa nada de Mando, para que lo pueda usar la configuración guiada antes
de que exista el .env.
"""
from __future__ import annotations

import locale
import os


def detect() -> str:
    forced = (os.getenv("MANDO_LANG") or "").strip().lower()[:2]
    if forced in ("es", "en"):
        return forced
    for var in ("LC_ALL", "LC_MESSAGES", "LANG"):
        v = os.getenv(var)
        if v and v not in ("C", "POSIX") and not v.startswith(("C.", "POSIX.")):
            return "es" if v.lower().startswith("es") else "en"
    try:
        loc = (locale.getlocale()[0] or "").lower()   # Windows: «Spanish_Chile», «es_CL»…
    except (ValueError, TypeError):
        loc = ""
    return "es" if loc.startswith(("es", "spanish")) else "en"


LANG = detect()

EN: dict[str, str] = {
    # Configuración guiada
    "🛠️  Mando · configuración guiada": "🛠️  Mando · guided setup",
    " (sin preguntas)": " (no questions)",
    "\n1/4 · Revisando el equipo": "\n1/4 · Checking the computer",
    " (se necesita 3.10 o más nuevo)": " (3.10 or newer is required)",
    "   ✅ claude-agent-sdk instalado": "   ✅ claude-agent-sdk installed",
    "   ❌ Falta claude-agent-sdk: corre  pip install -r requirements.txt  (o ./install.sh)":
        "   ❌ claude-agent-sdk is missing: run  pip install -r requirements.txt  (or ./install.sh)",
    "en {cli}": "at {cli}",
    "no está en el PATH: Mando usa el que trae claude-agent-sdk":
        "isn't on the PATH: Mando uses the one bundled with claude-agent-sdk",
    "   ✅ Codex CLI encontrado: podrás elegirlo al crear una pestaña":
        "   ✅ Codex CLI found: you can pick it when creating a tab",
    "   ✅ git encontrado (resumen de cambios, deshacer y commit)":
        "   ✅ git found (summary of changes, undo and commit)",
    "\n2/4 · Configuración (.env)": "\n2/4 · Configuration (.env)",
    "   ✅ Ya tienes {f}: se mantiene tal cual. (Para cambiar algo, edítalo y reinicia Mando.)":
        "   ✅ You already have {f}: it's kept as is. (To change something, edit it and restart Mando.)",
    "Carpeta del proyecto con el que trabajarás": "Folder of the project you'll work on",
    "{workdir} no existe. ¿Crearla?": "{workdir} doesn't exist. Create it?",
    "Carpetas que podrás elegir desde el celular (separadas por coma)":
        "Folders you'll be able to pick from the phone (comma-separated)",
    "Puerto": "Port",
    "   Encontré en tu terminal: {found}": "   Found in your terminal: {found}",
    "   (el arranque automático no ve las variables de la terminal; en .env sí las tendrá)":
        "   (autostart doesn't see the terminal's variables; in .env it will have them)",
    "¿Copiarlas al .env?": "Copy them to .env?",
    "   ✅ Creado {f} (solo tu usuario puede leerlo)": "   ✅ Created {f} (only your user can read it)",
    "   ℹ️  Contiene tu clave del gateway: no lo compartas ni lo subas a git (ya está en .gitignore).":
        "   ℹ️  It contains your gateway key: don't share it or push it to git (it's already in .gitignore).",
    "\n3/4 · Dictado por voz (opcional)": "\n3/4 · Voice dictation (optional)",
    "¿Instalar el dictado con Whisper en este PC? (≈ 200 MB; el audio no sale de tu red)":
        "Install Whisper dictation on this PC? (≈ 200 MB; the audio doesn't leave your network)",
    "   Puedes instalarlo después con  pip install -r requirements-voz.txt":
        "   You can install it later with  pip install -r requirements-voz.txt",
    "   ✅ Dictado con Whisper instalado": "   ✅ Whisper dictation installed",
    "   ⚠️  No se pudo instalar (revisa la conexión o el proxy); Mando funciona igual sin él.":
        "   ⚠️  Couldn't install it (check the connection or the proxy); Mando works without it.",
    "\n4/4 · Arranque automático": "\n4/4 · Autostart",
    "¿Que Mando se inicie solo cada vez que inicias sesión en este PC?":
        "Start Mando automatically every time you log in to this PC?",
    "   Para iniciarlo a mano:  python server.py   (desde esta carpeta, con el entorno .venv)":
        "   To start it by hand:  python server.py   (from this folder, with the .venv environment)",
    "\n❌ Corrige lo de arriba y vuelve a correr la configuración.":
        "\n❌ Fix the above and run the setup again.",
    "🎉 Listo. Escanea el QR con el celular (en la misma red Wi-Fi o por la VPN):":
        "🎉 Done. Scan the QR code with your phone (on the same Wi-Fi network or through the VPN):",
    "\nInicia el servidor con:  python server.py": "\nStart the server with:  python server.py",
    "Dentro de Mando, ☰ → ❓ Ayuda y guía explica cada función.":
        "Inside Mando, ☰ → ❓ Help and guide explains each feature.",
    "sí": "yes",
    "S/n": "Y/n",
    "s/N": "y/N",
    "Configuración guiada de Mando": "Mando guided setup",
    "acepta lo propuesto sin preguntar": "accept the proposed values without asking",
    "carpeta del proyecto (CLAUDE_WORKDIR)": "project folder (CLAUDE_WORKDIR)",
    "carpetas permitidas (ALLOWED_ROOTS)": "allowed folders (ALLOWED_ROOTS)",
    "puerto del servidor": "server port",
    "no instala el arranque automático": "don't install autostart",
    "instala el dictado con Whisper": "install Whisper dictation",
    "# ---------- Copiado de tu terminal al configurar ----------":
        "# ---------- Copied from your terminal during setup ----------",
    # Banner y opciones de server.py
    " (pip install qrcode para ver un QR aquí)": " (pip install qrcode to see a QR code here)",
    " Mando {version} (LAN) listo. Abre en el celular (misma red Wi-Fi o por la VPN):":
        " Mando {version} (LAN) ready. Open it on your phone (same Wi-Fi network or through the VPN):",
    " ✅ Se corrigió el costo de {fixed} tareas anteriores (se sumaba el total acumulado de la sesión). "
    "Copia del original: {bak}":
        " ✅ The cost of {fixed} earlier tasks was fixed (the session's running total was being added). "
        "Copy of the original: {bak}",
    " ✅ Se migraron tus datos de «Claude Remoto» al nombre nuevo: {files}":
        " ✅ Your “Claude Remoto” data was migrated to the new name: {files}",
    "\n 💻 En este equipo: {url}": "\n 💻 On this computer: {url}",
    " 📜 CA para instalar en el teléfono: {url}": " 📜 CA to install on the phone: {url}",
    " Carpeta: {dirs}": " Folder: {dirs}",
    "<IP-de-este-equipo>": "<this-computer's-IP>",
    "Mando escuchando en {scheme}://{ips}:{port} (carpeta {dirs}). Para ver el enlace con token y el QR: "
    "python server.py --mostrar-acceso":
        "Mando listening on {scheme}://{ips}:{port} (folder {dirs}). To see the link with the token and the QR code: "
        "python server.py --show-access",
    "El puerto {port} ya está en uso: probablemente Mando ya está corriendo (¿arranque automático?). "
    "Mira el estado con: python server.py --estado-inicio\nPara ver el enlace y el QR: python server.py --mostrar-acceso":
        "Port {port} is already in use: Mando is probably already running (autostart?). "
        "Check its status with: python server.py --autostart-status\nTo see the link and the QR code: "
        "python server.py --show-access",
    "Segundo factor desactivado. Vuelve a iniciar el servidor sin la opción.":
        "Two-step verification turned off. Start the server again without the option.",
    "Mando: control de Claude Code desde el celular.": "Mando: control Claude Code from your phone.",
    "muestra el enlace con token y el QR, sin iniciar": "show the link with the token and the QR code, without starting",
    "arranque automático al iniciar sesión": "start automatically when you log in",
    "quita el arranque automático": "remove autostart",
    "estado del arranque automático": "autostart status",
    "quita el segundo factor (si perdiste el teléfono)": "turn off two-step verification (if you lost your phone)",
    "escribe el registro en un archivo (lo usa el arranque automático)": "write the log to a file (used by autostart)",
    "configuración guiada (.env, voz, arranque automático y QR)": "guided setup (.env, voice, autostart and QR code)",
    "muestra la versión": "show the version",
    "ARCHIVO": "FILE",
    # Arranque automático
    "🧹 Se quitó el arranque automático anterior («Claude Remoto»).": "🧹 The previous autostart (“Claude Remoto”) was removed.",
    "No se encontró systemd (systemctl). Configura el arranque con tu gestor de sesión.":
        "systemd (systemctl) wasn't found. Set up autostart with your session manager.",
    "systemd de usuario": "systemd user service",
    "Programador de tareas": "Task Scheduler",
    "✅ Arranque automático instalado ({how}).": "✅ Autostart installed ({how}).",
    "   Se inicia al iniciar sesión, desde {dir}, con {python}.": "   It starts when you log in, from {dir}, with {python}.",
    "   Registro: {log}": "   Log: {log}",
    "   Para ver la dirección y el QR:  python server.py --mostrar-acceso":
        "   To see the address and the QR code:  python server.py --show-access",
    "   Para que arranque aunque no inicies sesión:  loginctl enable-linger $USER":
        "   To start it even if you don't log in:  loginctl enable-linger $USER",
    "\n⚠️  Estas variables están en tu terminal pero no en .env, y el arranque automático no las verá:":
        "\n⚠️  These variables are in your terminal but not in .env, and autostart won't see them:",
    "   Cópialas a .env (en la carpeta del proyecto) y reinicia el servicio.":
        "   Copy them to .env (in the project folder) and restart the service.",
    "Arranque automático quitado. El servidor ya no se iniciará solo.":
        "Autostart removed. The server won't start by itself anymore.",
    "Arranque automático: {state} ({f})": "Autostart: {state} ({f})",
    "instalado": "installed",
    "no instalado": "not installed",
    "⚠️  Sigue instalado el arranque automático de «Claude Remoto» (nombre anterior). "
    "Para reemplazarlo: python server.py --instalar-inicio":
        "⚠️  The “Claude Remoto” autostart (old name) is still installed. "
        "To replace it: python server.py --install-autostart",
    "Registro: {log}": "Log: {log}",
}


def _(text: str, **kw: object) -> str:
    """Traduce (si la consola está en inglés) y completa {campos}."""
    out = EN.get(text, text) if LANG == "en" else text
    return out.format(**kw) if kw else out

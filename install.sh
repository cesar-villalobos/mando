#!/usr/bin/env bash
# Instalación en un paso de Mando (macOS y Linux).
#
#   git clone https://github.com/cesar-villalobos/mando.git ~/mando && cd ~/mando && ./install.sh
#
# Crea el entorno (.venv), instala las dependencias y abre la configuración guiada:
# .env, dictado por voz (opcional), arranque automático y el QR para el celular.
# Se puede volver a correr para actualizar: mantiene tu .env y reinstala lo que haga falta.
# Las opciones se pasan a la configuración, p. ej.:  ./install.sh --si --carpeta ~/proyectos/app
# (en inglés: ./install.sh --yes --folder ~/projects/app). Mensajes en el idioma del sistema o MANDO_LANG=es|en.
set -euo pipefail
cd "$(dirname "$0")"

say() { printf '%s\n' "$*"; }
# Idioma: MANDO_LANG=es|en o el del sistema (español si empieza por «es»)
case "${MANDO_LANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}" in es*) ES=1 ;; *) ES=0 ;; esac
t() { if [ "$ES" = 1 ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }

# Python 3.10 o más nuevo
PY=""
for c in python3.13 python3.12 python3.11 python3.10 python3; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    PY="$c"; break
  fi
done
if [ -z "$PY" ]; then
  t "❌ Se necesita Python 3.10 o más nuevo." "❌ Python 3.10 or newer is required."
  say "   macOS:  brew install python@3.12      Ubuntu/Debian:  sudo apt install python3 python3-venv"
  exit 1
fi
t "🐍 Usando $($PY --version) ($(command -v "$PY"))" "🐍 Using $($PY --version) ($(command -v "$PY"))"

if [ ! -x .venv/bin/python ]; then
  t "📦 Creando el entorno .venv…" "📦 Creating the .venv environment…"
  "$PY" -m venv .venv || { t "❌ No se pudo crear el entorno. En Ubuntu/Debian: sudo apt install python3-venv" \
                             "❌ Couldn't create the environment. On Ubuntu/Debian: sudo apt install python3-venv"; exit 1; }
fi

t "📥 Instalando dependencias…" "📥 Installing dependencies…"
.venv/bin/python -m pip install -q --upgrade pip
.venv/bin/python -m pip install -q -r requirements.txt

exec .venv/bin/python server.py --configurar "$@"

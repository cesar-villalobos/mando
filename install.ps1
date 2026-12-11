# Instalación en un paso de Mando (Windows, PowerShell).
#
#   git clone https://github.com/cesar-villalobos/mando.git $HOME\mando; cd $HOME\mando; .\install.ps1
#
# Si PowerShell no deja correr scripts:  powershell -ExecutionPolicy Bypass -File .\install.ps1
# Crea el entorno (.venv), instala las dependencias y abre la configuración guiada:
# .env, dictado por voz (opcional), arranque automático y el QR para el celular.
# Se puede volver a correr para actualizar: mantiene tu .env.
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

# Idioma: MANDO_LANG=es|en o el de Windows (español si empieza por «es»)
$es = if ($env:MANDO_LANG) { $env:MANDO_LANG -like "es*" } else { (Get-Culture).Name -like "es*" }
function Say($spanish, $english) { if ($es) { Write-Host $spanish } else { Write-Host $english } }

# Python 3.10 o más nuevo: el lanzador «py -3» si está, si no «python»
$py = $null
foreach ($cand in @(@("py", "-3"), @("python"))) {
    if (Get-Command $cand[0] -ErrorAction SilentlyContinue) {
        $rest = @($cand | Select-Object -Skip 1)
        & $cand[0] @rest -c "import sys; sys.exit(sys.version_info < (3, 10))" 2>$null
        if ($LASTEXITCODE -eq 0) { $py = $cand; break }
    }
}
if (-not $py) {
    Say "❌ Se necesita Python 3.10 o más nuevo: https://www.python.org/downloads/ (marca «Add python.exe to PATH»)" `
        "❌ Python 3.10 or newer is required: https://www.python.org/downloads/ (check “Add python.exe to PATH”)"
    exit 1
}
Say "🐍 Usando $($py -join ' ')" "🐍 Using $($py -join ' ')"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Say "📦 Creando el entorno .venv…" "📦 Creating the .venv environment…"
    $rest = @($py | Select-Object -Skip 1)
    & $py[0] @rest -m venv .venv
    if ($LASTEXITCODE -ne 0) { Say "❌ No se pudo crear el entorno .venv" "❌ Couldn't create the .venv environment"; exit 1 }
}

Say "📥 Instalando dependencias…" "📥 Installing dependencies…"
& .venv\Scripts\python.exe -m pip install -q --upgrade pip
& .venv\Scripts\python.exe -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Say "❌ No se pudieron instalar las dependencias (revisa la conexión o el proxy)" `
        "❌ Couldn't install the dependencies (check the connection or the proxy)"
    exit 1
}

& .venv\Scripts\python.exe server.py --configurar @args
exit $LASTEXITCODE

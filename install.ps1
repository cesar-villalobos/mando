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
    Write-Host "❌ Se necesita Python 3.10 o más nuevo: https://www.python.org/downloads/ (marca «Add python.exe to PATH»)"
    exit 1
}
Write-Host "🐍 Usando $($py -join ' ')"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "📦 Creando el entorno .venv…"
    $rest = @($py | Select-Object -Skip 1)
    & $py[0] @rest -m venv .venv
    if ($LASTEXITCODE -ne 0) { Write-Host "❌ No se pudo crear el entorno .venv"; exit 1 }
}

Write-Host "📥 Instalando dependencias…"
& .venv\Scripts\python.exe -m pip install -q --upgrade pip
& .venv\Scripts\python.exe -m pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) { Write-Host "❌ No se pudieron instalar las dependencias (revisa la conexión o el proxy)"; exit 1 }

& .venv\Scripts\python.exe server.py --configurar @args
exit $LASTEXITCODE

# Lanzador de la demo móvil de Escriba digital PAyV.
# Detecta la IP del portátil en la wifi, comprueba la red y arranca el servidor.

$ErrorActionPreference = "Stop"
$raiz = Split-Path -Parent $PSScriptRoot
Set-Location $raiz

Write-Host ""
Write-Host "=== Escriba digital PAyV - demo móvil ===" -ForegroundColor Cyan

# 1. Entorno virtual y clave
if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Host "No se encuentra el entorno virtual (.venv)." -ForegroundColor Red
    Read-Host "Pulsa Intro para salir"; exit 1
}
if (-not (Test-Path ".\.env")) {
    Write-Host "Falta el archivo .env con GROQ_API_KEY." -ForegroundColor Red
    Read-Host "Pulsa Intro para salir"; exit 1
}

# 2. Red wifi: IP y tipo de red
$wifi = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object { $_.InterfaceAlias -like "Wi*Fi*" -and $_.IPAddress -notlike "169.254.*" } |
    Select-Object -First 1
if (-not $wifi) {
    Write-Host "El portátil no está conectado a ninguna wifi." -ForegroundColor Red
    Read-Host "Pulsa Intro para salir"; exit 1
}
$ip = $wifi.IPAddress
$perfil = Get-NetConnectionProfile -InterfaceAlias $wifi.InterfaceAlias -ErrorAction SilentlyContinue

Write-Host ""
Write-Host ("Red wifi: {0}" -f $perfil.Name)
if ($perfil.NetworkCategory -ne "Private") {
    Write-Host "AVISO: Windows trata esta red como PÚBLICA y bloqueará al móvil." -ForegroundColor Yellow
    Write-Host "Ábrela como privada (PowerShell como administrador):" -ForegroundColor Yellow
    Write-Host ("  Set-NetConnectionProfile -Name ""{0}"" -NetworkCategory Private" -f $perfil.Name) -ForegroundColor Yellow
}

$url = "http://${ip}:8000"
Write-Host ""
Write-Host "Abre en Chrome del móvil (misma wifi):" -ForegroundColor Green
Write-Host "   $url" -ForegroundColor Green
Write-Host ""
Write-Host "Si el micrófono sale en rojo, añade esta dirección en el móvil en:"
Write-Host "   chrome://flags/#unsafely-treat-insecure-origin-as-secure"
Write-Host "   (varias direcciones separadas por comas) y pulsa Relaunch."
Write-Host ""
Write-Host "Para detener el servidor: Ctrl + C" -ForegroundColor DarkGray
Write-Host ""

# 3. Servidor accesible desde la red local
& ".\.venv\Scripts\python.exe" -m uvicorn api.main:app --host 0.0.0.0 --port 8000

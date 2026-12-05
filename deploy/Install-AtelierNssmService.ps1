<#
.SYNOPSIS
    Instala y configura el servicio nativo NSSM `TILO-Atelier-API` en EA_SERVER (Windows Server 2019).
.DESCRIPTION
    - Inicializa la bóveda local `C:\TILO\Vaults\Atelier\` (sin sobrescribir datos vivos existentes).
    - Crea el entorno virtual Python 3.12 e instala dependencias de `requirements.txt`.
    - Registra el servicio NSSM escuchando en `127.0.0.1:8002` con modo SQLite WAL y reinicio automático.
#>
[CmdletBinding()]
param(
    [string]$RepoDir = (Split-Path -Parent $PSScriptRoot),
    [string]$PythonExe = "C:\Python312\python.exe",
    [string]$NssmExe = "C:\TILO\Tools\nssm\nssm.exe",
    [string]$VaultDir = "C:\TILO\Vaults\Atelier",
    [string]$ServiceName = "TILO-Atelier-API",
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8002
)

$ErrorActionPreference = "Stop"

$currentPrincipal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $currentPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Ejecute este script en una consola PowerShell como Administrador en EA_SERVER."
}

if (-not (Test-Path $PythonExe)) {
    $cmdPy = Get-Command python -ErrorAction SilentlyContinue
    if ($cmdPy) { $PythonExe = $cmdPy.Source } else { throw "No se encontró Python 3.12 en '$PythonExe'." }
}

if (-not (Test-Path $NssmExe)) {
    $cmdNssm = Get-Command nssm -ErrorAction SilentlyContinue
    if ($cmdNssm) { $NssmExe = $cmdNssm.Source } else { throw "No se encontró nssm.exe en '$NssmExe' ni en el PATH." }
}

Write-Host "[1/5] Preparando bóveda SSOT en $VaultDir..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $VaultDir | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $VaultDir "logs") | Out-Null

$vaultSsot = Join-Path $VaultDir "pantry_live_state.json"
$seedSsot = Join-Path $RepoDir "pantry_live_state.json"
if ((-not (Test-Path $vaultSsot)) -and (Test-Path $seedSsot)) {
    Copy-Item -Path $seedSsot -Destination $vaultSsot -Force
    Write-Host "  -> Semilla inicial copiada a $vaultSsot"
}

Get-ChildItem -Path $RepoDir -Filter "semana_*_master.json" -File | ForEach-Object {
    $destMaster = Join-Path $VaultDir $_.Name
    if (-not (Test-Path $destMaster)) {
        Copy-Item -Path $_.FullName -Destination $destMaster -Force
    }
}

$envFile = Join-Path $RepoDir ".env"
$envExample = Join-Path $RepoDir ".env.example"
if ((-not (Test-Path $envFile)) -and (Test-Path $envExample)) {
    Copy-Item -Path $envExample -Destination $envFile -Force
    Write-Host "  -> Archivo .env inicializado desde .env.example (revise GEMINI_API_KEY / PUBLIC_ORIGIN si aplica)."
}

Write-Host "[2/5] Configurando entorno virtual Python 3.12 en $RepoDir\.venv..." -ForegroundColor Cyan
$venvDir = Join-Path $RepoDir ".venv"
$venvPython = Join-Path $venvDir "Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
    & $PythonExe -m venv $venvDir
}
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install --no-cache-dir -r (Join-Path $RepoDir "requirements.txt")

Write-Host "[3/5] Registrando servicio nativo NSSM '$ServiceName' ($BindHost`:$Port)..." -ForegroundColor Cyan
$existingSvc = Get-Service -Name $ServiceName -ErrorAction SilentlyContinue
if ($existingSvc) {
    & $NssmExe stop $ServiceName confirm | Out-Null
} else {
    & $NssmExe install $ServiceName $venvPython
}

$appParams = "-m uvicorn app.main:app --host $BindHost --port $Port --workers 1 --proxy-headers --forwarded-allow-ips=127.0.0.1"
& $NssmExe set $ServiceName Application $venvPython
& $NssmExe set $ServiceName AppParameters $appParams
& $NssmExe set $ServiceName AppDirectory $RepoDir
& $NssmExe set $ServiceName DisplayName "T.I.L.O. Atelier Gastronómico API (EA_SERVER)"
& $NssmExe set $ServiceName Description "Backend FastAPI + SQLite WAL Bóveda SSOT C:\TILO\Vaults\Atelier en 127.0.0.1:8002"
& $NssmExe set $ServiceName Start SERVICE_AUTO_START
& $NssmExe set $ServiceName AppStdout (Join-Path $VaultDir "logs\nssm_stdout.log")
& $NssmExe set $ServiceName AppStderr (Join-Path $VaultDir "logs\nssm_stderr.log")
& $NssmExe set $ServiceName AppRotateFiles 1
& $NssmExe set $ServiceName AppRotateOnline 1
& $NssmExe set $ServiceName AppRotateBytes 10485760
& $NssmExe set $ServiceName AppExit Default Restart
& $NssmExe set $ServiceName AppRestartDelay 3000

Write-Host "[4/5] Iniciando servicio '$ServiceName'..." -ForegroundColor Cyan
& $NssmExe start $ServiceName
Start-Sleep -Seconds 3

Write-Host "[5/5] Verificando salud de Bóveda SQLite WAL en http://${BindHost}:${Port}/api/health..." -ForegroundColor Cyan
$health = Invoke-RestMethod -Uri "http://${BindHost}:${Port}/api/health" -Method Get -TimeoutSec 10
Write-Host ("  -> STATUS: {0} | WAL: {1} | SEQ: {2} | VAULT: {3}" -f $health.status, $health.journal_mode, $health.seq, $health.vault_dir) -ForegroundColor Green

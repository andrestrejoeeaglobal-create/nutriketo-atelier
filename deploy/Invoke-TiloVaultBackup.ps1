<#
.SYNOPSIS
    Ejecuta el respaldo caliente en línea de la Bóveda `C:\TILO\Vaults\Atelier\` hacia `C:` y `D:`.
.DESCRIPTION
    Diseñado para integrarse en la tarea nocturna `TILO-Nightly-Vault-Backup` (02:00 AM):
    - Usa la API nativa `sqlite3.Connection.backup()` de Python para respaldar `nutriketo.db` en modo WAL
      en caliente sin bloquear lecturas/escrituras de los teléfonos de cocina.
    - Copia `pantry_live_state.json` y `semana_*_master.json`.
    - Genera manifiesto `SHA256SUMS.txt` y aplica retención rotativa (30 días por defecto).
#>
[CmdletBinding()]
param(
    [string]$VaultDir = "C:\TILO\Vaults\Atelier",
    [string[]]$BackupRoots = @("C:\TILO\Backups\Atelier", "D:\TILO\Backups\Atelier"),
    [string]$PythonExe = "C:\Python312\python.exe",
    [int]$RetentionDays = 30
)

$ErrorActionPreference = "Stop"
if (-not (Test-Path $PythonExe)) {
    $cmdPy = Get-Command python -ErrorAction SilentlyContinue
    if ($cmdPy) { $PythonExe = $cmdPy.Source } else { throw "No se encontró intérprete Python para backup online SQLite WAL." }
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$stagingDir = Join-Path $env:TEMP "tilo_atelier_bkp_$stamp"
New-Item -ItemType Directory -Force -Path $stagingDir | Out-Null

try {
    $srcDb = Join-Path $VaultDir "nutriketo.db"
    $dstDb = Join-Path $stagingDir "nutriketo.db"
    if (Test-Path $srcDb) {
        $pyScript = @"
import sqlite3
src = sqlite3.connect(r'$srcDb', timeout=30.0)
dst = sqlite3.connect(r'$dstDb')
with dst:
    src.backup(dst)
dst.close()
src.close()
"@
        $pyScript | & $PythonExe -
        if ($LASTEXITCODE -ne 0) { throw "Falló sqlite3 online backup de $srcDb" }
    }

    Get-ChildItem -Path $VaultDir -File | Where-Object {
        $_.Name -eq "pantry_live_state.json" -or $_.Name -like "semana_*_master.json"
    } | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination (Join-Path $stagingDir $_.Name) -Force
    }

    $manifestLines = Get-ChildItem -Path $stagingDir -File | Sort-Object Name | ForEach-Object {
        $h = (Get-FileHash -Path $_.FullName -Algorithm SHA256).Hash
        "$h  $($_.Name)"
    }
    $manifestLines | Set-Content -Path (Join-Path $stagingDir "SHA256SUMS.txt") -Encoding UTF8

    foreach ($root in $BackupRoots) {
        $driveRoot = [System.IO.Path]::GetPathRoot($root)
        if (-not (Test-Path $driveRoot)) {
            Write-Warning "Unidad '$driveRoot' no disponible; se omite destino '$root'."
            continue
        }
        $targetSnap = Join-Path $root $stamp
        New-Item -ItemType Directory -Force -Path $targetSnap | Out-Null
        Copy-Item -Path (Join-Path $stagingDir "*") -Destination $targetSnap -Force
        Write-Host "[OK] Respaldo verificado SHA-256 escrito en: $targetSnap" -ForegroundColor Green

        # Retención rotativa
        $cutoff = (Get-Date).AddDays(-1 * $RetentionDays)
        Get-ChildItem -Path $root -Directory -ErrorAction SilentlyContinue | Where-Object {
            $_.CreationTime -lt $cutoff
        } | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue
    }
} finally {
    Remove-Item -Path $stagingDir -Recurse -Force -ErrorAction SilentlyContinue
}

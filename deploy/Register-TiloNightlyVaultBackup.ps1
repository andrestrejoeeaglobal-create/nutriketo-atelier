<#
.SYNOPSIS
    Registra o integra el respaldo de Atelier en la tarea programada `TILO-Nightly-Vault-Backup` (02:00 AM).
#>
[CmdletBinding()]
param(
    [string]$TaskName = "TILO-Nightly-Vault-Backup",
    [string]$BackupScript = (Join-Path $PSScriptRoot "Invoke-TiloVaultBackup.ps1")
)

$ErrorActionPreference = "Stop"
$actionArgs = "-NoProfile -ExecutionPolicy Bypass -File `"$BackupScript`""
$newAction = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $actionArgs

$existingTask = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existingTask) {
    $currentActions = @($existingTask.Actions)
    $alreadyRegistered = $currentActions | Where-Object { $_.Arguments -like "*Invoke-TiloVaultBackup.ps1*" }
    if (-not $alreadyRegistered) {
        $updatedActions = $currentActions + $newAction
        Set-ScheduledTask -TaskName $TaskName -Action $updatedActions | Out-Null
        Write-Host "[OK] Acción de respaldo de Atelier anexada a la tarea existente '$TaskName' (02:00 AM)." -ForegroundColor Green
    } else {
        Write-Host "[OK] La tarea '$TaskName' ya incluye Invoke-TiloVaultBackup.ps1." -ForegroundColor Cyan
    }
} else {
    $trigger = New-ScheduledTaskTrigger -Daily -At "02:00AM"
    $principal = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\SYSTEM" -LogonType ServiceAccount -RunLevel Highest
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $TaskName -Action $newAction -Trigger $trigger -Principal $principal -Settings $settings | Out-Null
    Write-Host "[OK] Tarea programada '$TaskName' creada para ejecutarse diariamente a las 02:00 AM en C: y D:." -ForegroundColor Green
}

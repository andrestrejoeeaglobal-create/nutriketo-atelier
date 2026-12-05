<#
.SYNOPSIS
    Configura el Application Pool `AlwaysRunning` y el Sitio IIS con Reverse Proxy hacia `:8402` en EA_SERVER.
#>
[CmdletBinding()]
param(
    [string]$SiteName = "TILO-Atelier",
    [string]$AppPoolName = "TILO-Atelier-Pool",
    [string]$HostHeader = "atelier.equipoenaccion.mx",
    [string]$SitePhysicalPath = "C:\TILO\Sites\AtelierProxy",
    [string]$WebConfigSource = (Join-Path $PSScriptRoot "iis\web.config")
)

$ErrorActionPreference = "Stop"
Import-Module WebAdministration

New-Item -ItemType Directory -Force -Path $SitePhysicalPath | Out-Null
Copy-Item -Path $WebConfigSource -Destination (Join-Path $SitePhysicalPath "web.config") -Force

if (-not (Test-Path "IIS:\AppPools\$AppPoolName")) {
    New-WebAppPool -Name $AppPoolName | Out-Null
}
Set-ItemProperty "IIS:\AppPools\$AppPoolName" -Name "managedRuntimeVersion" -Value ""
Set-ItemProperty "IIS:\AppPools\$AppPoolName" -Name "startMode" -Value "AlwaysRunning"
Set-ItemProperty "IIS:\AppPools\$AppPoolName" -Name "processModel.idleTimeout" -Value ([TimeSpan]::FromMinutes(0))
Set-ItemProperty "IIS:\AppPools\$AppPoolName" -Name "recycling.periodicRestart.time" -Value ([TimeSpan]::FromMinutes(0))

if (-not (Test-Path "IIS:\Sites\$SiteName")) {
    New-Website -Name $SiteName -Port 80 -HostHeader $HostHeader -PhysicalPath $SitePhysicalPath -ApplicationPool $AppPoolName | Out-Null
} else {
    Set-ItemProperty "IIS:\Sites\$SiteName" -Name "applicationPool" -Value $AppPoolName
    Set-ItemProperty "IIS:\Sites\$SiteName" -Name "physicalPath" -Value $SitePhysicalPath
}
Set-ItemProperty "IIS:\Sites\$SiteName" -Name "applicationDefaults.preloadEnabled" -Value $true

Restart-WebAppPool -Name $AppPoolName
Start-Website -Name $SiteName
Write-Host "[OK] Sitio IIS '$SiteName' ($HostHeader) configurado en modo AlwaysRunning -> 127.0.0.1:8402 -> 127.0.0.1:8002." -ForegroundColor Green

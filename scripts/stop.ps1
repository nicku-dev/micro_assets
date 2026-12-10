# Microstock Engine — Stop Local API & Dashboard (Windows)
# Stops only the PIDs recorded by scripts/start.ps1 in data/logs/*.pid.

$ErrorActionPreference = "SilentlyContinue"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectRoot "data\logs"

foreach ($name in @("api", "dashboard")) {
    $pidFile = Join-Path $LogDir "$name.pid"
    if (Test-Path $pidFile) {
        $procId = (Get-Content $pidFile | Select-Object -First 1).Trim()
        if ($procId -match "^\d+$") {
            Write-Host "Stopping $name (PID $procId)..." -ForegroundColor Yellow
            Stop-Process -Id ([int]$procId) -Force -ErrorAction SilentlyContinue
        }
        Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
    } else {
        Write-Host "No running $name PID file found." -ForegroundColor DarkGray
    }
}

Write-Host "Microstock Engine stopped." -ForegroundColor Green


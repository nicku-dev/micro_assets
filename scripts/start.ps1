# Microstock Engine — Start Local API & Dashboard (Windows)
# Starts FastAPI (127.0.0.1:8000) and Next.js (localhost:3000) inside project directory.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectRoot "data\logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$UvicornExe = Join-Path $ProjectRoot ".venv\Scripts\uvicorn.exe"
if (-not (Test-Path $UvicornExe)) {
    Write-Error "Virtual environment not found. Run .\scripts\setup.ps1 first."
    exit 1
}

Write-Host "Starting Microstock Engine API (http://127.0.0.1:8000)..." -ForegroundColor Cyan
$env:PYTHONPATH = $ProjectRoot
$ApiProc = Start-Process -FilePath $UvicornExe `
    -ArgumentList "app.main:app", "--app-dir", "apps/api", "--host", "127.0.0.1", "--port", "8000" `
    -WorkingDirectory $ProjectRoot `
    -RedirectStandardOutput (Join-Path $LogDir "api_stdout.log") `
    -RedirectStandardError (Join-Path $LogDir "api_stderr.log") `
    -PassThru -WindowStyle Hidden

$ApiProc.Id | Set-Content (Join-Path $LogDir "api.pid")

Write-Host "Starting Microstock Engine Dashboard (http://localhost:3000)..." -ForegroundColor Cyan
$env:NEXT_PUBLIC_API_BASE_URL = "http://127.0.0.1:8000"
$DashProc = Start-Process -FilePath "npm.cmd" `
    -ArgumentList "run", "dev" `
    -WorkingDirectory (Join-Path $ProjectRoot "apps\dashboard") `
    -RedirectStandardOutput (Join-Path $LogDir "dashboard_stdout.log") `
    -RedirectStandardError (Join-Path $LogDir "dashboard_stderr.log") `
    -PassThru -WindowStyle Hidden

$DashProc.Id | Set-Content (Join-Path $LogDir "dashboard.pid")

Write-Host ""
Write-Host "Microstock Engine started!" -ForegroundColor Green
Write-Host "  Dashboard : http://localhost:3000"
Write-Host "  API Health: http://127.0.0.1:8000/api/health"
Write-Host "  API Docs  : http://127.0.0.1:8000/docs"
Write-Host "  Stop with : .\scripts\stop.ps1"


# Microstock Engine — Local Windows Setup Script
# Runs strictly inside the project directory without Administrator privileges or Docker.

$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

Write-Host "=== Microstock Engine Local Setup ===" -ForegroundColor Cyan
Write-Host "Project directory: $ProjectRoot"

# 1. Inspect required tools
foreach ($tool in @("python", "node", "npm")) {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) {
        Write-Error "Required tool '$tool' not found on PATH. Please install it first."
        exit 1
    }
}
foreach ($mediaTool in @("ffmpeg", "ffprobe")) {
    if (-not (Get-Command $mediaTool -ErrorAction SilentlyContinue)) {
        Write-Warning "Optional/QC tool '$mediaTool' not found on PATH. Technical QC and preview generation require FFmpeg/FFprobe."
    }
}

# 2. Copy .env.example if .env does not exist
if (-not (Test-Path "$ProjectRoot\.env")) {
    Copy-Item "$ProjectRoot\.env.example" "$ProjectRoot\.env"
    Write-Host "Created .env from .env.example" -ForegroundColor Green
}

# 3. Create Python virtual environment and install backend dependencies
if (-not (Test-Path "$ProjectRoot\.venv\Scripts\python.exe")) {
    Write-Host "Creating local .venv..." -ForegroundColor Yellow
    python -m venv "$ProjectRoot\.venv"
}

Write-Host "Installing Python backend dependencies..." -ForegroundColor Yellow
& "$ProjectRoot\.venv\Scripts\python.exe" -m pip install --upgrade pip
& "$ProjectRoot\.venv\Scripts\python.exe" -m pip install -e ".[dev]"

# 4. Run Alembic database migrations
Write-Host "Applying SQLite Alembic migrations..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\apps\api"
& "$ProjectRoot\.venv\Scripts\alembic.exe" upgrade head
Pop-Location

# 5. Install Next.js dashboard dependencies
Write-Host "Installing Next.js dashboard dependencies..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\apps\dashboard"
npm install
Pop-Location

# 6. Install Remotion engine dependencies
Write-Host "Installing Remotion engine dependencies..." -ForegroundColor Yellow
Push-Location "$ProjectRoot\engines\remotion"
npm install
Pop-Location

Write-Host ""
Write-Host "Setup complete! Start Microstock Engine with: .\scripts\start.ps1" -ForegroundColor Green


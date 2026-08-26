$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
$productionEnvPath = Join-Path $projectRoot "production-env.ps1"

if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw "Python virtual environment was not found: $pythonPath"
}

if (Test-Path -LiteralPath $productionEnvPath) {
    . $productionEnvPath
}

if (-not $env:SECRET_KEY) {
    throw "SECRET_KEY is required. Configure production-env.ps1 or a system environment variable."
}

if (-not $env:DATABASE_URL) {
    throw "DATABASE_URL is required for scheduled production backups."
}

$env:APP_ENV = "production"
$env:SESSION_COOKIE_SECURE = "1"
$env:FLASK_DEBUG = "0"

Push-Location $projectRoot

try {
    & $pythonPath -m flask --app app backup create --retain-days 30

    if ($LASTEXITCODE -ne 0) {
        throw "Database backup failed."
    }
}
finally {
    Pop-Location
}

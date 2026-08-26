$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$waitressPath = Join-Path $projectRoot ".venv\Scripts\waitress-serve.exe"
$productionEnvPath = Join-Path $projectRoot "production-env.ps1"

if (-not (Test-Path -LiteralPath $waitressPath)) {
    throw "Waitress was not found. Run: pip install -r requirements.txt"
}

if (Test-Path -LiteralPath $productionEnvPath) {
    . $productionEnvPath
}

if (-not $env:SECRET_KEY) {
    throw "SECRET_KEY is required. Configure production-env.ps1 or a system environment variable."
}

if (-not $env:DATABASE_URL) {
    throw "DATABASE_URL is required for production."
}

$env:APP_ENV = "production"
$env:SESSION_COOKIE_SECURE = "1"
$env:FLASK_DEBUG = "0"
$env:APP_TIMEZONE = "Asia/Tokyo"

Push-Location $projectRoot

try {
    & $waitressPath `
        --host=127.0.0.1 `
        --port=8000 `
        --threads=4 `
        app:app
}
finally {
    Pop-Location
}

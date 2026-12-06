# Package RetailMind AI for Linux deployment.
# Usage: powershell -ExecutionPolicy Bypass -File deploy\package.ps1
# Excludes .venv, data, node_modules and real .env files.

$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$dist = Join-Path $root 'frontend\dist\index.html'
if (-not (Test-Path $dist)) {
    throw 'frontend/dist not found. Run: cd frontend; npm run build'
}

$stamp = Get-Date -Format 'yyyyMMdd-HHmm'
$out = Join-Path $root "retailmind-deploy-$stamp.tar.gz"

$excludes = @(
    '--exclude=backend/.venv',
    '--exclude=backend/data',
    '--exclude=backend/.env',
    '--exclude=*/__pycache__',
    '--exclude=*.pyc',
    '--exclude=deploy/.env'
)

Write-Host '==> Packing backend, frontend/dist and deploy ...'
& tar -czf $out @excludes backend frontend/dist deploy

if ($LASTEXITCODE -ne 0) {
    throw 'tar failed. Make sure tar.exe is available.'
}

$size = [math]::Round((Get-Item $out).Length / 1MB, 2)
Write-Host ''
Write-Host "Done: $out ($size MB)"
Write-Host 'Upload:'
Write-Host "  scp $out root@SERVER_IP:/opt/"
Write-Host 'Extract on server:'
Write-Host '  mkdir -p /opt/retailmind'
Write-Host "  tar -xzf /opt/retailmind-deploy-$stamp.tar.gz -C /opt/retailmind"

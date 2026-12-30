# Automatically ensures the GapFinder Python FastAPI backend is running on 0.0.0.0:8000.
$ErrorActionPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$url = "http://127.0.0.1:8000/api/status"
$lanUrl = "http://192.168.1.7:8000/api/status"

try {
    $null = Invoke-WebRequest -Uri $url -TimeoutSec 2 -UseBasicParsing
    $null = Invoke-WebRequest -Uri $lanUrl -TimeoutSec 2 -UseBasicParsing
    Write-Host "Backend API already running on http://0.0.0.0:8000"
    exit 0
} catch {}

# If an older localhost-only server is stuck on port 8000, replace it cleanly.
Get-NetTCPConnection -LocalPort 8000 -State Listen | ForEach-Object {
    Stop-Process -Id $_.OwningProcess -Force
}

$logDir = Join-Path $root "cache"
if (-not (Test-Path $logDir)) { New-Item -ItemType Directory -Path $logDir | Out-Null }
$outLog = Join-Path $logDir "backend.out.log"
$errLog = Join-Path $logDir "backend.err.log"

$py = Join-Path $root ".venv\Scripts\python.exe"
$api = Join-Path $root "api.py"
Start-Process -FilePath $py -ArgumentList "`"$api`"" -WorkingDirectory $root -RedirectStandardOutput $outLog -RedirectStandardError $errLog -WindowStyle Hidden | Out-Null

for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Milliseconds 400
    try {
        $null = Invoke-WebRequest -Uri $url -TimeoutSec 2 -UseBasicParsing
        Write-Host "Backend API started on http://0.0.0.0:8000 (logs: cache\backend.out.log)"
        exit 0
    } catch {}
}

Write-Host "Error: Backend API did not start. Check cache\backend.err.log"
exit 1

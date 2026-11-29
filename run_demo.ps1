# Starts the backend (port 8000) and the demo screen (port 8001). Ollama must be running.
# The tokens below are for this local demo only.
#
#   .\run_demo.ps1          uses a fresh demo database each time
Set-Location $PSScriptRoot
$py = ".\.venv\Scripts\python.exe"

$env:CUSTOMER_API_TOKENS = '{"9876543210":"demo-token-1","9123456780":"demo-token-2","9000011111":"demo-token-3"}'
$env:REVIEWER_API_TOKEN = "demo-reviewer"

# A throwaway database, so a demo never depends on (or changes) your own data.
$env:DISPUTE_DB = Join-Path $env:TEMP "dispute_demo.db"
Remove-Item $env:DISPUTE_DB -ErrorAction SilentlyContinue
Push-Location backend
& "..\.venv\Scripts\python.exe" -B seed_data.py | Out-Null
Pop-Location

$backend = Start-Process $py -ArgumentList "-B", "-m", "uvicorn", "backend.main:app", "--port", "8000" -PassThru -NoNewWindow
try {
    Write-Host "Open http://127.0.0.1:8001  (press Ctrl+C to stop)"
    & $py -B -m uvicorn ui.app:app --port 8001
}
finally {
    Stop-Process -Id $backend.Id -Force -ErrorAction SilentlyContinue
}

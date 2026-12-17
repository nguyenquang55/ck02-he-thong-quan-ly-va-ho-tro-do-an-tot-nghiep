# Khoi dong dong bo Ollama (o D:) va may chu FastAPI CK02 (PowerShell 5.1)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$OllamaExe = "D:\Ollama\app\ollama.exe"
$OllamaModels = "D:\Ollama\models"

$ollamaUp = $false
try {
    $resp = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2
    if ($resp.StatusCode -eq 200) { $ollamaUp = $true }
} catch {
    $ollamaUp = $false
}

if (-not $ollamaUp -and (Test-Path $OllamaExe)) {
    Write-Host "[CK02] Dang khoi chay Ollama tu $OllamaExe (models: $OllamaModels)..." -ForegroundColor Cyan
    $env:OLLAMA_MODELS = $OllamaModels
    Start-Process -FilePath $OllamaExe -ArgumentList "serve" -WindowStyle Hidden
    for ($i = 0; $i -lt 20; $i++) {
        Start-Sleep -Milliseconds 500
        try {
            $r = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 1
            if ($r.StatusCode -eq 200) { $ollamaUp = $true; break }
        } catch {}
    }
}

if ($ollamaUp) {
    Write-Host "[CK02] Ollama san sang tai http://127.0.0.1:11434" -ForegroundColor Green
} else {
    Write-Host "[CK02] Ollama chua chay; he thong se van hanh an toan o che do offline." -ForegroundColor Yellow
}

$PyExe = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $PyExe)) { $PyExe = "python" }

Write-Host "[CK02] Khoi chay may chu web tai http://127.0.0.1:8000" -ForegroundColor Cyan
& $PyExe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --env-file .env

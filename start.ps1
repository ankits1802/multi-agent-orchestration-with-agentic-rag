# ============================================================
#  Multi-Agent Sales Intelligence Platform — PowerShell Startup
#  Launches both backend (FastAPI) and frontend (Next.js)
# ============================================================

$Host.UI.RawUI.WindowTitle = "Sales Intelligence Platform"

Write-Host ""
Write-Host "  ============================================================" -ForegroundColor Cyan
Write-Host "   Multi-Agent Sales Intelligence Platform" -ForegroundColor White
Write-Host "   Starting backend and frontend servers..." -ForegroundColor Gray
Write-Host "  ============================================================" -ForegroundColor Cyan
Write-Host ""

$Root = $PSScriptRoot
$BackendDir = Join-Path $Root "backend"
$FrontendDir = Join-Path $Root "frontend"
$VenvDir = Join-Path $Root ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

# --- Determine Python executable ---
if (Test-Path $VenvPython) {
    $Python = $VenvPython
    Write-Host "  [OK] Virtual environment: $VenvDir" -ForegroundColor Green
} else {
    $Python = "python"
    Write-Host "  [--] No venv found, using system Python" -ForegroundColor Yellow
}

# --- Generate sample data if missing ---
$SampleCSV = Join-Path $BackendDir "data\sample_sales.csv"
if (-not (Test-Path $SampleCSV)) {
    Write-Host "  [..] Generating sample sales data..." -ForegroundColor Yellow
    & $Python (Join-Path $BackendDir "data\generate_sample_data.py")
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  [OK] Sample data generated" -ForegroundColor Green
    } else {
        Write-Host "  [!!] Failed to generate sample data" -ForegroundColor Red
    }
} else {
    Write-Host "  [OK] Sample data already exists" -ForegroundColor Green
}

# --- Install frontend dependencies if needed ---
$NodeModules = Join-Path $FrontendDir "node_modules"
if (-not (Test-Path $NodeModules)) {
    Write-Host "  [..] Installing frontend dependencies..." -ForegroundColor Yellow
    Push-Location $FrontendDir
    npm install
    Pop-Location
    Write-Host "  [OK] Frontend dependencies installed" -ForegroundColor Green
} else {
    Write-Host "  [OK] Frontend dependencies already installed" -ForegroundColor Green
}

Write-Host ""
Write-Host "  Starting servers..." -ForegroundColor White
Write-Host "  -----------------------------------------------------------" -ForegroundColor DarkGray
Write-Host "   Backend:  http://localhost:8081  (FastAPI + Agents)" -ForegroundColor Cyan
Write-Host "   Frontend: http://localhost:3000  (Next.js UI)" -ForegroundColor Cyan
Write-Host "  -----------------------------------------------------------" -ForegroundColor DarkGray
Write-Host ""

# --- Start backend in background ---
$BackendJob = Start-Process -FilePath $Python -ArgumentList "main.py" -WorkingDirectory $BackendDir -PassThru -WindowStyle Normal
Write-Host "  [OK] Backend started (PID: $($BackendJob.Id))" -ForegroundColor Green

Start-Sleep -Seconds 3

# --- Start frontend in background ---
$FrontendJob = Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory $FrontendDir -PassThru -WindowStyle Normal
Write-Host "  [OK] Frontend started (PID: $($FrontendJob.Id))" -ForegroundColor Green

Start-Sleep -Seconds 4

# --- Open browser ---
Start-Process "http://localhost:3000"
Write-Host "  [OK] Browser opened at http://localhost:3000" -ForegroundColor Green

Write-Host ""
Write-Host "  Platform is running. Press Enter to stop both servers." -ForegroundColor Yellow
Read-Host

# --- Cleanup ---
Write-Host "  Stopping servers..." -ForegroundColor Yellow
try { Stop-Process -Id $BackendJob.Id -Force -ErrorAction SilentlyContinue } catch {}
try { Stop-Process -Id $FrontendJob.Id -Force -ErrorAction SilentlyContinue } catch {}
Write-Host "  [OK] Servers stopped." -ForegroundColor Green

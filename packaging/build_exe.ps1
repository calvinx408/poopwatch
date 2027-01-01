# Builds dist\PoopWatch\PoopWatch.exe: the dashboard, the camera watcher, and
# the window, in one folder. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
#
# Copy the whole dist\PoopWatch folder to move it. The exe keeps its data in
# %LOCALAPPDATA%\PoopWatch, or in the folder named by POOPWATCH_HOME.

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    throw "No .venv found. Run: .venv\Scripts\pip install -r requirements.txt -r requirements-desktop.txt"
}

Write-Host "Building the dashboard..."
Push-Location (Join-Path $root "web")
try {
    if (-not (Test-Path "node_modules")) { npm install; if ($LASTEXITCODE -ne 0) { throw "npm install failed" } }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "npm run build failed" }
} finally {
    Pop-Location
}

Write-Host "Packaging PoopWatch.exe (this takes several minutes)..."
& $py -m PyInstaller --noconfirm --clean --windowed --onedir --name PoopWatch `
    --distpath (Join-Path $root "dist") `
    --workpath (Join-Path $root "build") `
    --specpath (Join-Path $root "build") `
    --paths $root `
    --add-data ((Join-Path $root "web\dist") + ";web\dist") `
    --collect-submodules uvicorn `
    --collect-data ultralytics `
    --hidden-import keyring.backends.Windows `
    (Join-Path $root "packaging\poopwatch_desktop.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

Write-Host ""
Write-Host "Done: " (Join-Path $root "dist\PoopWatch\PoopWatch.exe")

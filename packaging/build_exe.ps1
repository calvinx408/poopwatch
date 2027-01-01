# Builds dist\PoopWatch.exe: the dashboard, the camera watcher, and the window,
# in one file. Run from anywhere:
#   powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1
#
# The exe keeps its data in %LOCALAPPDATA%\PoopWatch, or in the folder named
# by POOPWATCH_HOME.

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

Write-Host "Making the icon..."
$ico = Join-Path $root "build\poopwatch.ico"
& $py (Join-Path $root "packaging\make_icon.py") $ico
if ($LASTEXITCODE -ne 0) { throw "icon generation failed" }

Write-Host "Packaging PoopWatch.exe (this takes several minutes)..."
# Folder from the earlier one-folder build, if it is still there.
Remove-Item -LiteralPath (Join-Path $root "dist\PoopWatch") -Recurse -Force -ErrorAction SilentlyContinue
& $py -m PyInstaller --noconfirm --clean --windowed --onefile --name PoopWatch --icon $ico `
    --distpath (Join-Path $root "dist") `
    --workpath (Join-Path $root "build") `
    --specpath (Join-Path $root "build") `
    --paths $root `
    --add-data ((Join-Path $root "web\dist") + ";web\dist") `
    --collect-submodules uvicorn `
    --collect-data ultralytics `
    --collect-all torchvision `
    --hidden-import keyring.backends.Windows `
    --hidden-import pystray._win32 `
    (Join-Path $root "packaging\poopwatch_desktop.py")
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed" }

Write-Host ""
Write-Host "Done: " (Join-Path $root "dist\PoopWatch.exe")

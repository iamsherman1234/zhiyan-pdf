$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$AppName = "ZhiyanPDF-Windows-x64"

Write-Host "==> [1/4] Preparing isolated build virtual environment..."
if (-not (Test-Path ".venv-build")) {
    python -m venv .venv-build
}
.\.venv-build\Scripts\python.exe -m pip install --upgrade pip -q
.\.venv-build\Scripts\pip.exe install -r requirements-desktop.txt -q

Write-Host "==> [2/4] Generating application icons..."
.\.venv-build\Scripts\python.exe scripts\generate_icons.py

Write-Host "==> [3/4] Building single-file EXE with PyInstaller..."
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist\$AppName.exe") { Remove-Item -Force "dist\$AppName.exe" }

.\.venv-build\Scripts\pyinstaller.exe `
    --onefile `
    --windowed `
    --noconfirm `
    --clean `
    --name "$AppName" `
    --icon "assets\icon.ico" `
    --add-data "static;static" `
    --collect-all webview `
    desktop_app.py

Write-Host "==> [4/4] Running frozen binary smoke test..."
$proc = Start-Process -FilePath ".\dist\$AppName.exe" -ArgumentList "--smoke-test" -Wait -PassThru -NoNewWindow
if ($proc.ExitCode -ne 0) {
    throw "Smoke test failed with exit code: $($proc.ExitCode)"
}

Write-Host "Build complete: dist\$AppName.exe"
Get-Item "dist\$AppName.exe" | Select-Object Name, Length

# Builds QuickOCR for Windows.
#
#   .\packaging\windows\build.ps1
#
# Result:
#   dist\QuickOCR\QuickOCR.exe        (runnable program directory)
#   dist\QuickOCR-1.0.0-Setup.exe     (installer, if Inno Setup is present)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

Write-Host "==> Generating icons"
& $python packaging\make_icons.py

Write-Host "==> PyInstaller"
# A running instance keeps the files in the dist folder locked.
Get-Process QuickOCR -ErrorAction SilentlyContinue | Stop-Process -Force
Remove-Item -Recurse -Force dist, build -ErrorAction SilentlyContinue
& $python -m PyInstaller packaging\quickocr.spec --noconfirm --distpath dist --workpath build

$size = [math]::Round((Get-ChildItem dist\QuickOCR -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "==> Program directory: dist\QuickOCR ($size MB)"

$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $candidate = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (Test-Path $candidate) { $iscc = $candidate }
}

if ($iscc) {
    Write-Host "==> Building installer"
    & $iscc packaging\windows\installer.iss
    Write-Host "==> Installer: dist\QuickOCR-1.0.0-Setup.exe"
} else {
    Write-Host "==> Inno Setup not found - installer skipped."
    Write-Host "    Install it from https://jrsoftware.org/isdl.php and run again."
}

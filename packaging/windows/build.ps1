# Baut QuickOCR fuer Windows.
#
#   .\packaging\windows\build.ps1
#
# Ergebnis:
#   dist\QuickOCR\QuickOCR.exe        (lauffaehiges Programmverzeichnis)
#   dist\QuickOCR-1.0.0-Setup.exe     (Installer, falls Inno Setup vorhanden)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) { $python = "python" }

Write-Host "==> Icons erzeugen"
& $python packaging\make_icons.py

Write-Host "==> PyInstaller"
# Eine laufende Instanz haelt die Dateien im dist-Ordner offen.
Get-Process QuickOCR -ErrorAction SilentlyContinue | Stop-Process -Force
Remove-Item -Recurse -Force dist, build -ErrorAction SilentlyContinue
& $python -m PyInstaller packaging\quickocr.spec --noconfirm --distpath dist --workpath build

$size = [math]::Round((Get-ChildItem dist\QuickOCR -Recurse | Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "==> Programmverzeichnis: dist\QuickOCR ($size MB)"

$iscc = Get-Command iscc.exe -ErrorAction SilentlyContinue
if (-not $iscc) {
    $candidate = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
    if (Test-Path $candidate) { $iscc = $candidate }
}

if ($iscc) {
    Write-Host "==> Installer bauen"
    & $iscc packaging\windows\installer.iss
    Write-Host "==> Installer: dist\QuickOCR-1.0.0-Setup.exe"
} else {
    Write-Host "==> Inno Setup nicht gefunden - Installer uebersprungen."
    Write-Host "    https://jrsoftware.org/isdl.php installieren und erneut ausfuehren."
}

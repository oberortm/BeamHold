$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
python -m pip install '.[test]' pyinstaller
if ($LASTEXITCODE -ne 0) { throw 'Installation fehlgeschlagen' }
python -m PyInstaller --noconfirm --clean packaging/BeamHold.spec
if ($LASTEXITCODE -ne 0) { throw 'Build fehlgeschlagen' }
Write-Host 'Fertig: dist\BeamHold\BeamHold.exe (gesamten Ordner weitergeben)'

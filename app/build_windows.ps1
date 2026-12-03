# Build an offline Windows executable from the repository root or any directory.
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BuildRoot = Join-Path $ProjectRoot 'outputs/windows-build'
$BuildPython = Join-Path $BuildRoot 'venv/Scripts/python.exe'
$OutputRoot = Join-Path $ProjectRoot 'outputs/windows'

if ($env:OS -ne 'Windows_NT') {
    throw 'Build the Windows executable on Windows.'
}

if (-not (Test-Path -LiteralPath $BuildPython)) {
    uv venv --python 3.11 (Join-Path $BuildRoot 'venv')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

uv pip install --python $BuildPython 'pyinstaller==6.22.3'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $BuildPython -m PyInstaller --noconfirm --onefile --windowed --icon NONE --name ShallowImagine `
    --paths $ProjectRoot --distpath $OutputRoot --workpath (Join-Path $BuildRoot 'work') `
    --specpath $BuildRoot --exclude-module torch --exclude-module transformers `
    --exclude-module peft (Join-Path $PSScriptRoot 'desktop.py')
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Output (Join-Path $OutputRoot 'ShallowImagine.exe')

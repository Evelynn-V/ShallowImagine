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

uv pip install --python $BuildPython 'pyinstaller==6.22.3' 'PySide6-Essentials==6.10.2'
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# Keep unrelated tools on PATH from supplying incompatible Windows DLLs.
$OriginalPath = $env:PATH
try {
    $env:PATH = @(
        (Join-Path $env:SystemRoot 'System32'), $env:SystemRoot,
        (Split-Path -Parent $BuildPython), (Join-Path $BuildRoot 'venv/Lib/site-packages/PySide6')
    ) -join ';'
    & $BuildPython -m PyInstaller --noconfirm --onedir --contents-directory runtime --windowed --icon NONE --name ShallowImagine `
        --paths $ProjectRoot --distpath $OutputRoot --workpath (Join-Path $BuildRoot 'work') `
        --specpath $BuildRoot --exclude-module torch --exclude-module transformers `
        --exclude-module peft (Join-Path $PSScriptRoot 'desktop.py')
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
} finally {
    $env:PATH = $OriginalPath
}

$AppDirectory = Join-Path $OutputRoot 'ShallowImagine'
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'LICENSE') -Destination $AppDirectory
Copy-Item -LiteralPath (Join-Path $ProjectRoot 'docs/windows-runtime.md') -Destination $AppDirectory
Write-Output (Join-Path $AppDirectory 'ShallowImagine.exe')

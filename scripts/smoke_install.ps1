# Build the wheel and sdist, install the wheel into a clean venv and run scripts/wheel_smoke.py.
param([string] $Python = "3.12")

$ErrorActionPreference = "Stop"
function Invoke-Checked([scriptblock] $Command) {
    & $Command
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

$repo = Split-Path $PSScriptRoot
$work = Join-Path ([System.IO.Path]::GetTempPath()) "flaui-mcp-smoke-$([guid]::NewGuid().ToString('N'))"
New-Item -ItemType Directory -Force $work | Out-Null

Invoke-Checked { uv build --out-dir "$work\dist" $repo }
$wheel = (Get-ChildItem "$work\dist\*.whl" | Select-Object -First 1).FullName

$requirements = @($wheel)
# Until the wrapper is on PyPI, wheel metadata cannot say where to get it, so install the pinned commit.
$pyproject = Get-Content "$repo\pyproject.toml" -Raw
if ($pyproject -match 'flaui-uiautomation-wrapper = \{ git = "([^"]+)", rev = "([^"]+)" \}') {
    $requirements += "flaui-uiautomation-wrapper @ git+$($Matches[1])@$($Matches[2])"
}

Invoke-Checked { uv venv --python $Python "$work\venv" }
Invoke-Checked { uv pip install --python "$work\venv\Scripts\python.exe" @requirements }
Push-Location $work
try {
    Invoke-Checked { & "$work\venv\Scripts\python.exe" -I "$repo\scripts\wheel_smoke.py" }
} finally {
    Pop-Location
}

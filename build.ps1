param(
    [ValidateSet("onedir", "onefile")]
    [string]$Mode = "onefile",
    [switch]$OpenOutput
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "Virtual environment not found, running uv sync..."
    uv sync
}

& $Python -c "import PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Installing dev dependencies..."
    uv sync
}

if ($Mode -eq "onefile") {
    $Output = Join-Path $Root "dist\BrowserAgent.exe"
} else {
    $Output = Join-Path $Root "dist\BrowserAgent\BrowserAgent.exe"
}

# Release any running build of the selected mode is not handled here; close the
# app first if PyInstaller reports a locked file.
Write-Host "Building BrowserAgent [$Mode] with PyInstaller..."
$env:BROWSER_AGENT_BUILD_MODE = $Mode
try {
    & $Python -m PyInstaller (Join-Path $Root "browser-agent.spec") --noconfirm --clean
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller build failed with exit code $LASTEXITCODE"
    }
} finally {
    Remove-Item Env:\BROWSER_AGENT_BUILD_MODE -ErrorAction SilentlyContinue
}

if (-not (Test-Path $Output)) {
    throw "Build finished but $Output was not found."
}

if ($Mode -eq "onefile") {
    $SizeMb = [math]::Round((Get-Item $Output).Length / 1MB, 1)
    Write-Host "Build complete [$Mode]: $Output ($SizeMb MB)"
} else {
    $DirSize = (Get-ChildItem (Split-Path -Parent $Output) -Recurse -File | Measure-Object -Property Length -Sum).Sum
    $SizeMb = [math]::Round($DirSize / 1MB, 1)
    Write-Host "Build complete [$Mode]: $Output (folder $SizeMb MB)"
}

if ($OpenOutput) {
    Start-Process explorer.exe (Split-Path -Parent $Output)
}

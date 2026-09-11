<#
.SYNOPSIS
    Builds dist\DownloaderForReddit\DownloaderForReddit.exe with PyInstaller.

.DESCRIPTION
    Syncs the uv environment from uv.lock, optionally installs Chromium into the playwright
    package so it ships inside the build, then runs PyInstaller against build_windows.spec.

.PARAMETER NoChromium
    Don't bundle Chromium (~+400 MB). The exe then needs `playwright install chromium` run on
    the target machine, with a playwright version matching this build.

.PARAMETER Zip
    Also write dist\DownloaderForReddit_<version>.zip.

.EXAMPLE
    .\build_windows.ps1
    .\build_windows.ps1 -NoChromium -Zip
#>
[CmdletBinding()]
param(
    [switch]$NoChromium,
    [switch]$Zip
)

$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

function Invoke-Native {
    param([string]$Exe, [Parameter(ValueFromRemainingArguments)][string[]]$Arguments)
    Write-Host "> $Exe $Arguments" -ForegroundColor DarkGray
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Exe exited with code $LASTEXITCODE" }
}

function Find-Uv {
    $cmd = Get-Command uv -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $candidates = @(
        "$env:USERPROFILE\.local\bin\uv.exe",
        "$env:USERPROFILE\.cargo\bin\uv.exe"
    ) + (Get-ChildItem "$env:APPDATA\Python\Python*\Scripts\uv.exe" -ErrorAction SilentlyContinue).FullName
    foreach ($c in $candidates) { if ($c -and (Test-Path $c)) { return $c } }
    throw "uv not found. Install it: powershell -c `"irm https://astral.sh/uv/install.ps1 | iex`""
}

$uv = Find-Uv

Invoke-Native $uv sync --frozen --no-dev

if ($NoChromium) {
    Remove-Item Env:DFR_BUNDLE_CHROMIUM -ErrorAction SilentlyContinue
} else {
    # PLAYWRIGHT_BROWSERS_PATH=0 installs into the playwright package itself, where the spec
    # picks it up.
    $env:PLAYWRIGHT_BROWSERS_PATH = '0'
    try {
        Invoke-Native $uv run --no-sync python -m playwright install chromium --no-shell
    } finally {
        Remove-Item Env:PLAYWRIGHT_BROWSERS_PATH
    }
    $env:DFR_BUNDLE_CHROMIUM = '1'
}

try {
    Invoke-Native $uv run --no-dev --with pyinstaller pyinstaller --noconfirm --clean build_windows.spec
} finally {
    Remove-Item Env:DFR_BUNDLE_CHROMIUM -ErrorAction SilentlyContinue
}

$exe = Join-Path $PSScriptRoot 'dist\DownloaderForReddit\DownloaderForReddit.exe'
if (-not (Test-Path $exe)) { throw "Build finished but $exe is missing" }

if ($Zip) {
    $version = (Select-String -Path 'DownloaderForReddit\version.py' -Pattern '__version__ = "(.*?)"').Matches[0].Groups[1].Value
    $zipPath = Join-Path $PSScriptRoot "dist\DownloaderForReddit_$version.zip"
    Remove-Item $zipPath -ErrorAction SilentlyContinue
    Compress-Archive -Path 'dist\DownloaderForReddit\*' -DestinationPath $zipPath
    Write-Host "Zipped: $zipPath" -ForegroundColor Green
}

Write-Host "Built: $exe" -ForegroundColor Green

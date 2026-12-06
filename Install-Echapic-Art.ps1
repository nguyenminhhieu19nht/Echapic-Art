<#
.SYNOPSIS
    One-command installer/launcher for Echapic Art on Windows.

.DESCRIPTION
    Detects the GPU, VRAM, RAM and free disk, writes editor-config.json with a
    matching tier (saver/balanced/pro), optionally downloads the optional
    models, and offers to start ComfyUI. Safe to run more than once: it never
    deletes anything and keeps an existing auth token and settings.

.PARAMETER SkipModels
    Do not run scripts/fetch-models.ps1.

.PARAMETER Tier
    Force a tier instead of using the auto-detected one: saver, balanced or pro.

.PARAMETER AuthToken
    Force the editor auth token. Without it the token in editor-config.json is
    kept, and a new one is generated only when the file has none.

.PARAMETER NoStart
    Do not offer to start ComfyUI at the end.

.EXAMPLE
    .\Install-Echapic-Art.ps1

.EXAMPLE
    .\Install-Echapic-Art.ps1 -SkipModels -Tier balanced -NoStart
#>
[CmdletBinding()]
param(
    [switch]$SkipModels,
    [ValidateSet("saver", "balanced", "pro")]
    [string]$Tier = "",
    [string]$AuthToken = "",
    [switch]$NoStart,
    [switch]$Help
)

$ErrorActionPreference = "Stop"

if ($Help) {
    Get-Help $PSCommandPath -Detailed
    return
}

Set-Location $PSScriptRoot

$configPath = Join-Path $PSScriptRoot "editor-config.json"
$configExisted = Test-Path $configPath

function Write-Section([string]$Title) {
    Write-Host ""
    Write-Host ("== {0} " -f $Title) -ForegroundColor Cyan
}

Write-Host "Echapic Art installer" -ForegroundColor Green
Write-Host "Repository: $PSScriptRoot"

# ---------------------------------------------------------------------------
# Pick the Python interpreter: portable embed first, then PATH.
# ---------------------------------------------------------------------------
Write-Section "Python"
$python = Join-Path $PSScriptRoot "ComfyUI_windows_portable\python_embeded\python.exe"
if (Test-Path $python) {
    Write-Host "Using portable Python: $python"
} else {
    $python = (Get-Command python -ErrorAction SilentlyContinue).Source
    if (-not $python) { $python = (Get-Command py -ErrorAction SilentlyContinue).Source }
    if (-not $python) {
        throw "Python was not found. Install Python 3.10+ or run .\prepare-runtime.ps1 first."
    }
    Write-Host "Portable Python not found; using: $python"
}

# ---------------------------------------------------------------------------
# Detect hardware and write/merge editor-config.json in one Python call.
# The token travels through the environment, not the command line.
# ---------------------------------------------------------------------------
Write-Section "Hardware"
$launcher = Join-Path $PSScriptRoot "launcher.py"
if (-not (Test-Path $launcher)) { throw "launcher.py is missing from $PSScriptRoot." }

$pyArgs = @($launcher, "--detect", "--write-config")
if ($Tier) { $pyArgs += @("--tier", $Tier) }
if ($AuthToken) { $env:ECHAPIC_AUTH_TOKEN = $AuthToken }
try {
    $raw = (& $python @pyArgs 2>&1 | Out-String).Trim()
    $exitCode = $LASTEXITCODE
} finally {
    Remove-Item Env:ECHAPIC_AUTH_TOKEN -ErrorAction SilentlyContinue
}
if ($exitCode -ne 0) {
    Write-Host $raw
    throw "Hardware detection failed (exit $exitCode)."
}
try {
    $hw = $raw | ConvertFrom-Json
} catch {
    Write-Host $raw
    throw "Could not parse the hardware JSON from launcher.py."
}

$gpuName = if ($hw.gpu) { $hw.gpu.name } else { "Not detected" }
$vram = if ($hw.gpu) { "{0:g} GB" -f $hw.gpu.vram_gb } else { "unknown" }
$ram = if ($null -ne $hw.ram_gb) { "{0:g} GB" -f $hw.ram_gb } else { "unknown" }
$disk = if ($null -ne $hw.free_disk_gb) { "{0:g} GB free" -f $hw.free_disk_gb } else { "unknown" }
$comfy = if ($hw.comfyui.present) { "found" } else { "missing" }
$ollama = if ($hw.ollama.running) { "running" } elseif ($hw.ollama.installed) { "installed" } else { "not installed" }
$tierValue = $hw.tier
if ($hw.config.tier -and $hw.config.tier -ne $hw.tier) {
    $tierValue = "$($hw.tier) (config keeps $($hw.config.tier))"
}

@(
    [pscustomobject]@{ Item = "GPU"; Value = $gpuName }
    [pscustomobject]@{ Item = "VRAM"; Value = $vram }
    [pscustomobject]@{ Item = "RAM"; Value = $ram }
    [pscustomobject]@{ Item = "Disk"; Value = $disk }
    [pscustomobject]@{ Item = "ComfyUI"; Value = $comfy }
    [pscustomobject]@{ Item = "Ollama"; Value = $ollama }
    [pscustomobject]@{ Item = "Tier"; Value = $tierValue }
) | Format-Table -AutoSize | Out-String | Write-Host

$warnings = @($hw.warnings)
if ($Tier -and $Tier -ne $hw.tier) {
    $warnings += "Tier '$Tier' was forced; the detected hardware suggests '$($hw.tier)'."
}
if ($warnings.Count -gt 0) {
    foreach ($warning in $warnings) { Write-Warning $warning }
} else {
    Write-Host "No hardware warnings."
}

# ---------------------------------------------------------------------------
# editor-config.json
# ---------------------------------------------------------------------------
Write-Section "Config"
if ($configExisted) {
    Write-Host "Updated: $configPath (existing token and settings kept)"
} else {
    Write-Host "Created: $configPath"
}
Write-Host ("Tier: {0} | Resolution: {1} | Speed: {2}" -f $hw.config.tier, $hw.config.resolution, $hw.config.speed)
Write-Host ("Auth token: {0}" -f $hw.config.auth_token)
Write-Host "Keep this file private; it is listed in .gitignore."

# ---------------------------------------------------------------------------
# Optional model download
# ---------------------------------------------------------------------------
if ($SkipModels) {
    Write-Section "Models"
    Write-Host "Skipped (-SkipModels). You can run .\scripts\fetch-models.ps1 later."
} else {
    Write-Section "Models"
    $fetch = Join-Path $PSScriptRoot "scripts\fetch-models.ps1"
    if (-not (Test-Path $fetch)) {
        Write-Warning "scripts\fetch-models.ps1 not found; skipping model download."
    } else {
        & $fetch -Tier $hw.config.tier
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Some models did not download. Re-run .\scripts\fetch-models.ps1 to resume."
        }
    }
}

# ---------------------------------------------------------------------------
# Offer to start ComfyUI
# ---------------------------------------------------------------------------
$startBat = Join-Path $PSScriptRoot "Start-ComfyUI.bat"
if ($NoStart) {
    Write-Section "Start"
    Write-Host "Skipped (-NoStart). Run .\Start-ComfyUI.bat when ready."
} elseif (Test-Path $startBat) {
    Write-Section "Start"
    $answer = Read-Host "Start ComfyUI now? [Y/n]"
    if ($answer -eq "" -or $answer -match "^[Yy]") {
        Write-Host "Starting ComfyUI at http://127.0.0.1:8188/mobile ..."
        Start-Process -FilePath "cmd.exe" -ArgumentList "/c", "`"$startBat`"" -WorkingDirectory $PSScriptRoot
    } else {
        Write-Host "Not started. Run .\Start-ComfyUI.bat when ready."
    }
} else {
    Write-Warning "Start-ComfyUI.bat not found; skipping the start step."
}

Write-Host ""
Write-Host "Done." -ForegroundColor Green
# Echapic Art - optional model downloader (v1.0.3)
#
# Downloads the tools that are not part of the base install:
#   sam         SAM 3.1 tap-to-mask (UNETLoader -> models/diffusion_models)
#   birefnet    BiRefNet background removal (models/background_removal)
#   controlnet  Qwen Image Canny DiffSynth patch (models/model_patches)
#
# Usage:
#   .\scripts\fetch-models.ps1                 # all three
#   .\scripts\fetch-models.ps1 -Model sam
#   .\scripts\fetch-models.ps1 -Tier saver     # tier defaults (saver/balanced/pro)
#   .\scripts\fetch-models.ps1 -Model sam,birefnet -DryRun
#   .\scripts\fetch-models.ps1 -Root "D:\ComfyUI\models" -VerifyHash
#
# The script checks the expected byte size, resumes with a .part file when
# curl.exe is available, and never leaves a partial file at the final path.
# hashes are SHA-256 from the official Comfy-Org repositories.

[CmdletBinding()]
param(
    [ValidateSet("all", "sam", "birefnet", "controlnet")]
    [string[]]$Model = @("all"),
    # Tier defaults, used only when -Model is not passed explicitly.
    [ValidateSet("saver", "balanced", "pro")]
    [string]$Tier = "",
    # Point this at the runtime's ComfyUI folder, not the repo root.
    [string]$Root = "",
    [switch]$DryRun,
    [switch]$Force,
    [switch]$VerifyHash
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
if (-not $Root) {
    $Root = Join-Path $repoRoot "ComfyUI_windows_portable\ComfyUI"
}
if (-not (Test-Path (Join-Path $Root "models"))) {
    throw "ComfyUI folder not found: $Root. Run prepare-runtime.ps1 first, or pass -Root."
}

# Tier defaults keep the 2.26 GB ControlNet (disabled on ComfyUI 0.45.0) for
# pro machines only. An explicit -Model always wins.
$TierModels = @{
    saver    = @("sam", "birefnet")
    balanced = @("sam", "birefnet")
    pro      = @("all")
}
if ($Tier -and -not $PSBoundParameters.ContainsKey("Model")) {
    $Model = $TierModels[$Tier]
}

$Models = @(
    [pscustomobject]@{
        Key   = "sam"
        Name  = "SAM 3.1 multiplex fp16"
        Url   = "https://huggingface.co/Comfy-Org/sam3.1/resolve/main/checkpoints/sam3.1_multiplex_fp16.safetensors"
        Dir   = "diffusion_models"
        File  = "sam3.1_multiplex_fp16.safetensors"
        Bytes = 1745546848
        Sha   = "9ba99c92703c2e8b4f47de2d34a539bb8e18923049e238b780d70dbe6368eb03"
        Note  = "The editor loads this with UNETLoader from models/diffusion_models."
    },
    [pscustomobject]@{
        Key   = "birefnet"
        Name  = "BiRefNet background removal"
        Url   = "https://huggingface.co/Comfy-Org/BiRefNet/resolve/main/background_removal/birefnet.safetensors"
        Dir   = "background_removal"
        File  = "birefnet.safetensors"
        Bytes = 444473596
        Sha   = "9ab37426bf4de0567af6b5d21b16151357149139362e6e8992021b8ce356a154"
        Note  = "Used by POST /mobile/background-cutout."
    },
    [pscustomobject]@{
        Key   = "controlnet"
        Name  = "Qwen Image Canny DiffSynth ControlNet"
        Url   = "https://huggingface.co/Comfy-Org/Qwen-Image-DiffSynth-ControlNets/resolve/main/split_files/model_patches/qwen_image_canny_diffsynth_controlnet.safetensors"
        Dir   = "model_patches"
        File  = "qwen_image_canny_diffsynth_controlnet.safetensors"
        Bytes = 2266838080
        Sha   = "16f54f5c3c84cb213eba98d304e7486816a39b2891715c662024f40192093429"
        Note  = "Installed but disabled until ComfyUI fixes the Wan21 5D/4D bug."
    }
)

function Select-Models {
    if ($Model -contains "all") { return $Models }
    return $Models | Where-Object { $Model -contains $_.Key }
}

function Format-Size([long]$Bytes) {
    if ($Bytes -ge 1GB) { return ("{0:N2} GB" -f ($Bytes / 1GB)) }
    if ($Bytes -ge 1MB) { return ("{0:N0} MB" -f ($Bytes / 1MB)) }
    return ("{0} B" -f $Bytes)
}

function Get-Curl {
    $cmd = Get-Command curl.exe -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    return $null
}

$curl = Get-Curl
if (-not $curl -and -not $DryRun) {
    Write-Warning "curl.exe was not found; falling back to Invoke-WebRequest (no resume)."
}

$selected = @(Select-Models)
$plannedBytes = 0L
foreach ($item in $selected) { $plannedBytes += $item.Bytes }
Write-Host ""
Write-Host ("Planned download size: {0} for {1} item(s)." -f (Format-Size $plannedBytes), $selected.Count)

$failed = @()
$results = @()
$neededBytes = 0L
foreach ($item in $selected) {
    $dir = Join-Path $Root (Join-Path "models" $item.Dir)
    $dest = Join-Path $dir $item.File
    $part = "$dest.part"
    Write-Host ""
    Write-Host "== $($item.Name)"
    Write-Host "   $($item.Url)"
    Write-Host "   -> $dest"
    Write-Host "   expected $(Format-Size $item.Bytes) ($($item.Bytes) bytes)"
    if ($item.Note) { Write-Host "   note: $($item.Note)" }

    $status = "pending"
    $download = $true
    if (Test-Path $dest) {
        $actual = (Get-Item $dest).Length
        if ($actual -eq $item.Bytes) {
            if ($VerifyHash) {
                Write-Host "   checking SHA-256 ..." -NoNewline
                $hash = (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLower()
                if ($hash -eq $item.Sha) {
                    Write-Host " OK"
                    $status = "present (verified)"
                    $download = $false
                } else {
                    Write-Host " MISMATCH"
                    if (-not $Force) {
                        $failed += $item.Name
                        $status = "hash mismatch"
                        $download = $false
                    }
                }
            } else {
                Write-Host "   already present with the expected size (use -VerifyHash to check the digest)."
                $status = "present"
                $download = $false
            }
        } elseif (-not $Force) {
            Write-Warning "   size mismatch: found $actual bytes, expected $($item.Bytes). Re-run with -Force to replace."
            $failed += $item.Name
            $status = "size mismatch"
            $download = $false
        }
    }

    if ($download) { $neededBytes += $item.Bytes }
    if ($download -and $DryRun) {
        Write-Host "   dry run: would download."
        $status = "dry run"
        $download = $false
    }

    if ($download) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
        try {
            if ($curl) {
                & $curl --fail --location --retry 3 --retry-delay 2 --continue-at - --output $part $item.Url
                if ($LASTEXITCODE -ne 0) { throw "curl exited with $LASTEXITCODE" }
            } else {
                Invoke-WebRequest -Uri $item.Url -OutFile $part -UseBasicParsing
            }
            $actual = (Get-Item $part).Length
            if ($actual -ne $item.Bytes) {
                throw "size mismatch after download: $actual bytes, expected $($item.Bytes). The .part file is kept for resume."
            }
            if ($VerifyHash) {
                $hash = (Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash.ToLower()
                if ($hash -ne $item.Sha) { throw "SHA-256 mismatch: $hash" }
            }
            Move-Item -LiteralPath $part -Destination $dest -Force
            Write-Host "   done: $(Format-Size $actual)"
            $status = "downloaded"
        } catch {
            Write-Warning "   failed: $($_.Exception.Message)"
            $failed += $item.Name
            $status = "failed"
        }
    }

    $results += [pscustomobject]@{
        Name   = $item.Name
        Size   = Format-Size $item.Bytes
        Status = $status
    }
}

Write-Host ""
Write-Host ("Download needed: {0}." -f (Format-Size $neededBytes))
Write-Host "Summary"
$results | Format-Table -AutoSize | Out-String | Write-Host
if ($failed.Count) {
    Write-Warning "Some models failed: $($failed -join ', ')"
    exit 1
}
Write-Host "All selected models are in place."
Write-Host "Restart ComfyUI if it was already running, then check /mobile/config -> tools."

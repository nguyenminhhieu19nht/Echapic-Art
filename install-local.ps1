param([switch]$WithBaseModel)
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
New-Item -ItemType Directory -Force downloads,logs,workflows | Out-Null
Start-Transcript -Path logs/install.log -Append
function Fetch($url,$dest,$size,$sha) {
    if (!(Test-Path $dest) -or (Get-Item $dest).Length -ne $size) {
        & curl.exe -L --fail --retry 8 --retry-delay 3 -C - -o $dest $url
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $dest" }
    }
    if ((Get-Item $dest).Length -ne $size) { throw "Size mismatch: $dest" }
    if ($sha) {
        $actual = (Get-FileHash -LiteralPath $dest -Algorithm SHA256).Hash.ToLower()
        if ($actual -ne $sha.ToLower()) { throw "SHA256 mismatch: $dest" }
    }
    Write-Output "VERIFIED $dest"
}
$release=Invoke-RestMethod 'https://api.github.com/repos/Comfy-Org/ComfyUI/releases/tags/v0.45.0'
$asset=$release.assets | Where-Object name -EQ 'ComfyUI_windows_portable_nvidia_cu126.7z'
$release | ConvertTo-Json -Depth 12 | Set-Content downloads/release.json
Fetch $asset.browser_download_url "downloads/$($asset.name)" $asset.size ($asset.digest -replace '^sha256:','')
Invoke-WebRequest 'https://raw.githubusercontent.com/Comfy-Org/workflow_templates/main/templates/image_qwen_image_2_1_turbo_image_edit.json' -OutFile workflows/Qwen-2.1-Turbo-official.json
$files=Invoke-RestMethod 'https://huggingface.co/api/models/Comfy-Org/Qwen-Image-2.1/tree/main?recursive=true'
$files | ConvertTo-Json -Depth 10 | Set-Content downloads/model-metadata.json
$models = @('diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors','text_encoders/qwen3vl_8b_int8_convrot.safetensors','vae/qwen_image_2.1_vae_bf16.safetensors')
if ($WithBaseModel) { $models += 'diffusion_models/qwen_image_2.1_int8_convrot.safetensors' }
foreach ($p in $models) {
    $f=$files | Where-Object path -EQ $p
    if (!$f -or !$f.lfs.oid) { throw "Missing official metadata: $p" }
    $dest="ComfyUI_windows_portable/ComfyUI/models/$p"
    New-Item -ItemType Directory -Force (Split-Path $dest) | Out-Null
    Fetch "https://huggingface.co/Comfy-Org/Qwen-Image-2.1/resolve/main/$p" $dest $f.size $f.lfs.oid
}
Stop-Transcript

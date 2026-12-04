$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
if (!(Test-Path downloads/7zr.exe)) { throw 'downloads/7zr.exe is missing. Restore it from the repository.' }
if ((Get-FileHash downloads/7zr.exe -Algorithm SHA256).Hash.ToLower() -ne 'e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc') { throw '7zr hash mismatch' }
$archive = 'downloads/ComfyUI_windows_portable_nvidia_cu126.7z'
if (!(Test-Path $archive)) { throw 'ComfyUI archive is missing. Run .\install-local.ps1 first.' }
while ((Get-Item $archive).Length -lt 1962803660) { Start-Sleep -Seconds 10 }
& downloads/7zr.exe x $archive '-o.' -aos -bso1 -bsp0
if ($LASTEXITCODE -ne 0) { throw 'Extraction failed' }
& .\ComfyUI_windows_portable\python_embeded\python.exe -s -c "import torch; print('TORCH',torch.__version__,'CUDA',torch.version.cuda,'AVAILABLE',torch.cuda.is_available()); print(torch.cuda.get_device_name()); print(torch.ones(8,device='cuda')*2)"
if ($LASTEXITCODE -ne 0) { throw 'CUDA check failed' }

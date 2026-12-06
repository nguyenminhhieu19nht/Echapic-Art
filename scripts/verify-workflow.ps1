[CmdletBinding()]
param(
    [string]$Url = 'http://127.0.0.1:8188',
    [string]$Workflow,
    [switch]$Json,
    [switch]$FailFast,
    [switch]$NoServer
)

$ErrorActionPreference = 'Stop'
$repoRoot = Split-Path -Parent $PSScriptRoot
$compat = Join-Path $repoRoot 'custom_nodes\local_mobile_editor\test-comfy-compat.py'
$python = Join-Path $repoRoot 'ComfyUI_windows_portable\python_embeded\python.exe'
if (-not (Test-Path -LiteralPath $python)) { $python = 'python' }

if (-not (Test-Path -LiteralPath $compat)) {
    Write-Error "Compatibility script not found: $compat"
    exit 1
}

if ($NoServer) {
    Write-Verbose 'Skipping the server wait (-NoServer).'
} else {
    $uri = [uri]$Url
    $port = if ($uri.IsDefaultPort) { if ($uri.Scheme -eq 'https') { 443 } else { 80 } } else { $uri.Port }
    if (-not (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue)) {
        Write-Warning "Nothing is listening on port $port; waiting for ComfyUI."
    }

    $deadline = (Get-Date).AddSeconds(60)
    $ready = $false
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri "$($Url.TrimEnd('/'))/object_info" -UseBasicParsing -TimeoutSec 5 | Out-Null
            $ready = $true
            break
        } catch {
            Start-Sleep -Milliseconds 500
        }
    }
    if (-not $ready) { Write-Warning 'ComfyUI did not answer /object_info within 60 s.' }
}

$pythonArgs = @($compat, '--url', $Url)
if ($Workflow) { $pythonArgs += @('--workflow', $Workflow) }
if ($Json) { $pythonArgs += '--json' }
if ($FailFast) { $pythonArgs += '--fail-fast' }
if ($NoServer) { $pythonArgs += '--offline' }

& $python @pythonArgs
exit $LASTEXITCODE

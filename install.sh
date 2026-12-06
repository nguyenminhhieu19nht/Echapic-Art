#!/usr/bin/env bash
# Echapic Art - macOS/Linux helper (v1.0.3)
#
# NOT VERIFIED on macOS or Linux in this release. The tested path is
# Windows Portable + python_embeded. This script installs a minimal ComfyUI
# checkout, copies the custom nodes and prints the next steps.
#
# Usage:
#   ./install.sh
#   ./install.sh --dir ComfyUI
#   ./install.sh --skip-venv
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
COMFY_DIR="${ROOT}/ComfyUI"
SKIP_VENV=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --dir) COMFY_DIR="$2"; shift 2 ;;
    --skip-venv) SKIP_VENV=1; shift ;;
    -h|--help)
      sed -n '2,16p' "$0"
      exit 0
      ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

need() {
  command -v "$1" >/dev/null 2>&1 || { echo "Missing dependency: $1" >&2; exit 1; }
}

need git
need python3
need curl

echo "Echapic Art installer (macOS/Linux helper)"
echo "Repository: ${ROOT}"
echo "ComfyUI:    ${COMFY_DIR}"
echo

if [[ ! -d "${COMFY_DIR}/.git" ]]; then
  echo "Cloning ComfyUI..."
  git clone https://github.com/comfyanonymous/ComfyUI.git "${COMFY_DIR}"
else
  echo "ComfyUI already present."
fi

if [[ -f "${COMFY_DIR}/requirements.txt" ]]; then
  if [[ "${SKIP_VENV}" -eq 0 ]]; then
    if [[ ! -d "${COMFY_DIR}/venv" ]]; then
      echo "Creating a virtual environment..."
      python3 -m venv "${COMFY_DIR}/venv"
    fi
    # shellcheck disable=SC1091
    source "${COMFY_DIR}/venv/bin/activate"
    python -m pip install --upgrade pip
    python -m pip install -r "${COMFY_DIR}/requirements.txt"
    echo
    echo "PyTorch is not installed by this script. Install the build for your GPU, for example:"
    echo "  pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu126"
  else
    echo "Skipping the virtual environment as requested."
  fi
fi

echo "Copying custom nodes..."
mkdir -p "${COMFY_DIR}/custom_nodes"
cp -R "${ROOT}/custom_nodes/local_mobile_editor" "${COMFY_DIR}/custom_nodes/"
if [[ -d "${ROOT}/custom_nodes/local_clipboard" ]]; then
  cp -R "${ROOT}/custom_nodes/local_clipboard" "${COMFY_DIR}/custom_nodes/"
fi

echo "Creating model folders..."
mkdir -p "${COMFY_DIR}/models/diffusion_models" \
         "${COMFY_DIR}/models/text_encoders" \
         "${COMFY_DIR}/models/vae" \
         "${COMFY_DIR}/models/background_removal" \
         "${COMFY_DIR}/models/model_patches"

cat <<'EOF'

Next steps
----------
1. Install the Qwen Image 2.1 models (see docs/SETUP.md):
   - diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors
   - text_encoders/qwen3vl_8b_int8_convrot.safetensors
   - vae/qwen_image_2.1_vae_bf16.safetensors

2. Optional tools (SAM 3.1, BiRefNet, ControlNet):
   - Use scripts/fetch-models.ps1 on Windows with PowerShell.
   - On macOS/Linux, download from the URLs listed in docs/SETUP.md.
   - SAM 3.1 goes to models/diffusion_models for UNETLoader.
   - ControlNet stays disabled (controlnet_ready: false) on ComfyUI 0.45.0.

3. Start:
   python3 launcher.py --check
   python3 launcher.py

4. Remote access:
   Use Tailscale Serve only. Never Funnel, never --listen 0.0.0.0.
   ComfyUI has no login, so remote access is an RCE risk.

This script has not been verified on macOS or Linux in v1.0.3.
EOF
#!/usr/bin/env python3
"""Echapic Art cross-platform launcher (v1.0.3).

This helper is provided for macOS and Linux. The tested path for this release
is Windows Portable + python_embeded, so treat this script as a starting point.

Examples:
    python3 launcher.py --check
    python3 launcher.py
    python3 launcher.py --no-browser --port 8189
    python3 launcher.py --console
"""
from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WINDOWS_RUNTIME = ROOT / "ComfyUI_windows_portable" / "ComfyUI"
POSIX_RUNTIME = ROOT / "ComfyUI"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8188


def runtime_dir() -> Path | None:
    for candidate in (WINDOWS_RUNTIME, POSIX_RUNTIME):
        if (candidate / "main.py").is_file():
            return candidate
    return None


def python_for(runtime: Path) -> str:
    if platform.system() == "Windows":
        embedded = ROOT / "ComfyUI_windows_portable" / "python_embeded" / "python.exe"
        if embedded.is_file():
            return str(embedded)
    return sys.executable


def check(runtime: Path | None) -> int:
    print(f"Echapic Art launcher | {platform.system()} {platform.release()} | Python {platform.python_version()}")
    print(f"Repository: {ROOT}")
    if not runtime:
        print("Runtime: NOT FOUND")
        print("  Windows: run .\\prepare-runtime.ps1")
        print("  macOS/Linux: run ./install.sh, or place ComfyUI in ./ComfyUI")
        return 1
    print(f"Runtime: {runtime}")
    main_py = runtime / "main.py"
    print(f"main.py: {'OK' if main_py.is_file() else 'MISSING'}")
    custom = runtime / "custom_nodes" / "local_mobile_editor"
    print(f"custom node: {'OK' if custom.is_dir() else 'MISSING (copy custom_nodes/local_mobile_editor)'}")
    models = runtime / "models"
    for name, rel, size in (
        ("Qwen turbo", "diffusion_models/qwen_image_2.1_turbo_int8_convrot.safetensors", None),
        ("VAE", "vae/qwen_image_2.1_vae_bf16.safetensors", None),
        ("Text encoder", "text_encoders/qwen3vl_8b_int8_convrot.safetensors", None),
        ("SAM 3.1", "diffusion_models/sam3.1_multiplex_fp16.safetensors", None),
        ("BiRefNet", "background_removal/birefnet.safetensors", None),
        ("ControlNet", "model_patches/qwen_image_canny_diffsynth_controlnet.safetensors", None),
    ):
        path = models / rel
        state = "OK" if path.is_file() else "missing"
        print(f"  {name:14} {state}  ({rel})")
    print("ControlNet is installed but disabled while ComfyUI 0.45.0 has the Wan21 5D/4D bug.")
    print("Remote access: use Tailscale Serve only; never Funnel or port forwarding.")
    return 0


def wait_for_server(host: str, port: int, timeout: float = 90.0) -> bool:
    url = f"http://{host}:{port}/system_stats"
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(1.0)
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Launch Echapic Art / ComfyUI.")
    parser.add_argument("--check", action="store_true", help="print the environment and exit")
    parser.add_argument("--host", default=DEFAULT_HOST, help="listen address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="listen port (default 8188)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the editor")
    parser.add_argument("--console", action="store_true", help="keep the server in this terminal")
    parser.add_argument("--extra", nargs=argparse.REMAINDER, help="extra arguments for ComfyUI main.py")
    args = parser.parse_args(argv)

    runtime = runtime_dir()
    if args.check:
        return check(runtime)
    if not runtime:
        print("ComfyUI runtime not found. Run .\\prepare-runtime.ps1 (Windows) or ./install.sh (macOS/Linux).")
        return 1

    python = python_for(runtime)
    command = [python, "-s", str(runtime / "main.py"), "--listen", args.host, "--port", str(args.port)]
    if args.extra:
        command.extend(args.extra)
    print("Starting:", " ".join(command))
    print("Stop with Ctrl+C. The editor will be at http://%s:%d/mobile" % (args.host, args.port))

    process = subprocess.Popen(command, cwd=str(runtime))
    try:
        if not args.no_browser and wait_for_server(args.host, args.port):
            webbrowser.open(f"http://{args.host}:{args.port}/mobile")
        if not args.console:
            process.wait()
    except KeyboardInterrupt:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
    return process.returncode or 0


if __name__ == "__main__":
    raise SystemExit(main())

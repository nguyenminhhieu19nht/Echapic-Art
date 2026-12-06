#!/usr/bin/env python3
"""Echapic Art cross-platform launcher (v1.0.4-beta).

This helper is provided for macOS and Linux. The tested path for this release
is Windows Portable + python_embeded, so treat this script as a starting point.

Examples:
    python3 launcher.py --check
    python3 launcher.py --detect
    python3 launcher.py --write-config
    python3 launcher.py
    python3 launcher.py --no-browser --port 8189
    python3 launcher.py --console
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import platform
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WINDOWS_RUNTIME = ROOT / "ComfyUI_windows_portable" / "ComfyUI"
POSIX_RUNTIME = ROOT / "ComfyUI"
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8188
CONFIG_PATH = ROOT / "editor-config.json"
OLLAMA_URL = "http://127.0.0.1:11434/api/tags"

# tier -> (resolution, speed). The tier boundaries are intentionally generous:
# 16+ GB is "pro", 8+ GB is "balanced" and everything below is "saver".
TIER_PROFILES = {
    "saver": (512, "fast"),
    "balanced": (768, "balanced"),
    "pro": (1024, "balanced"),
}


# ---------------------------------------------------------------------------
# Hardware detection (also usable standalone: python launcher.py --detect)
# ---------------------------------------------------------------------------
def _run_quiet(command: list[str], timeout: float = 10.0) -> str | None:
    """Run a command and return stdout, or None when it is unavailable."""
    kwargs: dict = {}
    if platform.system() == "Windows":
        # Keep nvidia-smi from flashing a console window in the portable build.
        kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            **kwargs,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def detect_gpu() -> dict | None:
    """Return {name, vram_gb, source} for the first GPU, or None."""
    output = _run_quiet(
        ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"]
    )
    if output:
        first = output.splitlines()[0]
        parts = [part.strip() for part in first.split(",")]
        if len(parts) >= 2:
            try:
                mib = float(parts[1])
            except ValueError:
                mib = 0.0
            if mib > 0:
                return {
                    "name": parts[0],
                    "vram_gb": round(mib / 1024.0, 2),
                    "source": "nvidia-smi",
                }
    try:
        import torch  # noqa: F401  (optional; portable build usually has it)
    except Exception:
        return None
    try:
        if not torch.cuda.is_available():
            return None
        props = torch.cuda.get_device_properties(0)
        return {
            "name": props.name,
            "vram_gb": round(props.total_memory / (1024.0 ** 3), 2),
            "source": "torch.cuda",
        }
    except Exception:
        return None


def detect_ram_gb() -> float | None:
    """Total physical RAM in GB, or None when it cannot be read."""
    if platform.system() == "Windows":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        status = MEMORYSTATUSEX()
        status.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        try:
            if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return None
        except (AttributeError, OSError):
            return None
        return round(status.ullTotalPhys / (1024.0 ** 3), 1)
    try:
        page_size = os.sysconf("SC_PAGE_SIZE")
        pages = os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, ValueError, OSError):
        return None
    return round(page_size * pages / (1024.0 ** 3), 1)


def detect_disk_gb(path: Path = ROOT) -> float | None:
    try:
        return round(shutil.disk_usage(str(path)).free / (1024.0 ** 3), 1)
    except OSError:
        return None


def detect_ollama() -> dict:
    """Return {installed, running, models} for a local Ollama server."""
    installed = shutil.which("ollama") is not None
    models: list[str] = []
    running = False
    try:
        with urllib.request.urlopen(OLLAMA_URL, timeout=1.5) as response:
            if response.status == 200:
                payload = json.loads(response.read().decode("utf-8", "replace"))
                models = [item.get("name", "") for item in payload.get("models", []) if item]
                running = True
    except Exception:
        running = False
    return {"installed": installed, "running": running, "models": models}


def detect_comfyui() -> dict:
    runtime = runtime_dir()
    return {"present": runtime is not None, "path": str(runtime) if runtime else None}


def tier_for(vram_gb: float | None) -> str:
    if vram_gb is None:
        return "balanced"
    if vram_gb >= 16:
        return "pro"
    if vram_gb >= 8:
        return "balanced"
    return "saver"


def hardware_warnings(gpu: dict | None, ram_gb: float | None, disk_gb: float | None) -> list[str]:
    warnings: list[str] = []
    vram = (gpu or {}).get("vram_gb")
    if vram is not None and vram < 6:
        warnings.append(
            f"Only {vram:g} GB VRAM detected; expect 512 px edits and short queues (6 GB is the tested minimum)."
        )
    if disk_gb is not None and disk_gb < 30:
        warnings.append(f"Only {disk_gb:g} GB free disk; models and temp images need about 30 GB.")
    if ram_gb is not None and ram_gb < 12:
        warnings.append(f"Only {ram_gb:g} GB system RAM; 12 GB or more is recommended.")
    return warnings


def detect_hardware() -> dict:
    """Build the full hardware snapshot printed by --detect."""
    gpu = detect_gpu()
    ram_gb = detect_ram_gb()
    disk_gb = detect_disk_gb()
    tier = tier_for((gpu or {}).get("vram_gb"))
    snapshot = {
        "platform": f"{platform.system()} {platform.release()}",
        "python": platform.python_version(),
        "gpu": gpu,
        "ram_gb": ram_gb,
        "free_disk_gb": disk_gb,
        "comfyui": detect_comfyui(),
        "ollama": detect_ollama(),
        "tier": tier,
        "warnings": hardware_warnings(gpu, ram_gb, disk_gb),
    }
    return snapshot


def load_editor_config() -> dict:
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def runtime_auth_token() -> str | None:
    """Read the token the running server already uses, if it exists.

    The server generates ``data/auth-token.txt`` on first start. Reusing it keeps
    ``editor-config.json`` in sync so the documented token actually works.
    """
    for runtime in (WINDOWS_RUNTIME, POSIX_RUNTIME):
        token_file = runtime / "custom_nodes" / "local_mobile_editor" / "data" / "auth-token.txt"
        try:
            token = token_file.read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if token:
            return token
    return None


def build_editor_config(
    hardware: dict,
    tier: str | None = None,
    auth_token: str | None = None,
) -> dict:
    """Merge detected defaults into the existing config without clobbering it."""
    existing = load_editor_config()
    chosen_tier = tier or existing.get("tier") or hardware["tier"]
    if chosen_tier not in TIER_PROFILES:
        chosen_tier = hardware["tier"]
    default_resolution, default_speed = TIER_PROFILES[chosen_tier]

    # A tier override recomputes the profile; otherwise keep the user's choices.
    if tier and tier != existing.get("tier"):
        resolution = default_resolution
        speed = default_speed
    else:
        resolution = existing.get("resolution", default_resolution)
        speed = existing.get("speed", default_speed)

    config = dict(existing)
    config.update(
        {
            "version": "1.0.4-beta",
            "tier": chosen_tier,
            "resolution": resolution,
            "speed": speed,
            "auth_token": auth_token
            or os.environ.get("ECHAPIC_AUTH_TOKEN")
            or runtime_auth_token()
            or existing.get("auth_token")
            or secrets.token_urlsafe(18),
            "created": existing.get("created")
            or datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "hardware": hardware,
        }
    )
    return config


def write_editor_config(
    hardware: dict,
    tier: str | None = None,
    auth_token: str | None = None,
) -> dict:
    config = build_editor_config(hardware, tier=tier, auth_token=auth_token)
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(config, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    tmp.replace(CONFIG_PATH)
    return config


def print_detect() -> int:
    print(json.dumps(detect_hardware(), indent=2, ensure_ascii=False))
    return 0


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
    parser.add_argument("--detect", action="store_true", help="print a hardware snapshot as JSON and exit")
    parser.add_argument("--write-config", action="store_true", help="write/merge editor-config.json and exit")
    parser.add_argument("--tier", choices=sorted(TIER_PROFILES), help="override the auto-detected tier")
    parser.add_argument("--auth-token", help="override the editor auth token (default: keep or generate)")
    parser.add_argument("--host", default=DEFAULT_HOST, help="listen address (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="listen port (default 8188)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the editor")
    parser.add_argument("--console", action="store_true", help="keep the server in this terminal")
    parser.add_argument("--extra", nargs=argparse.REMAINDER, help="extra arguments for ComfyUI main.py")
    args = parser.parse_args(argv)

    if args.detect or args.write_config:
        hardware = detect_hardware()
        if args.write_config:
            config = write_editor_config(hardware, tier=args.tier, auth_token=args.auth_token)
            hardware = dict(hardware, config_path=str(CONFIG_PATH), config=config)
        print(json.dumps(hardware, indent=2, ensure_ascii=False))
        return 0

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

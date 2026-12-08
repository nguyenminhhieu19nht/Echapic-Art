"""Keep the local ComfyUI server available after a crash or a hang.

Two failure modes matter:

* The process died. The port is closed, so a plain restart is enough.
* The process is still there but no longer answers HTTP (GPU stall, blocked
  event loop). The port stays open, so a starter that only probes the port
  would refuse to run and the server would stay dead forever. After
  HANG_LIMIT consecutive failed probes the watchdog replaces it with
  ``open-comfyui.py --force-restart``.

The starter serialises itself with a named mutex and reuses the recorded PID,
so this loop can never spawn a second ComfyUI next to a booting one.
"""
import ctypes
import datetime
import json
import pathlib
import socket
import subprocess
import time
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parent
PYTHON = ROOT / "ComfyUI_windows_portable/python_embeded/python.exe"
STARTER = ROOT / "open-comfyui.py"
LOG = ROOT / "logs/watchdog.log"
URL = "http://127.0.0.1:8188/system_stats"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
INTERVAL = 15
HANG_LIMIT = 40  # 40 x 15 s = 10 minutes of an open port that never answers


def log(message):
    LOG.parent.mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with LOG.open("a", encoding="utf-8") as output:
        output.write(f"[{stamp}] {message}\n")


def ready():
    try:
        with OPENER.open(URL, timeout=3) as response:
            stats = json.load(response)
        return "comfyui_version" in stats.get("system", {})
    except (OSError, ValueError):
        return False


def port_open():
    """True when something accepts TCP on 8188, even if it never answers HTTP."""
    with socket.socket() as connection:
        connection.settimeout(1.5)
        return connection.connect_ex(("127.0.0.1", 8188)) == 0


def run_starter(*extra):
    with LOG.open("a", encoding="utf-8") as output:
        result = subprocess.run(
            [str(PYTHON), "-s", str(STARTER), "--check-only", *extra],
            cwd=ROOT,
            stdout=output,
            stderr=subprocess.STDOUT,
            timeout=300,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    return result.returncode


def main():
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, "Local\\QwenComfyUIWatchdog")
    if not mutex or kernel32.GetLastError() == 183:
        return

    log("Watchdog started.")
    failures = 0
    while True:
        if ready():
            if failures:
                log(f"ComfyUI answered again after {failures * INTERVAL}s.")
            failures = 0
        else:
            failures += 1
            if port_open():
                # Open port, silent HTTP: either still booting or hung.
                if failures >= HANG_LIMIT:
                    log(f"Port 8188 open but HTTP silent for {failures * INTERVAL}s; replacing the server.")
                    try:
                        code = run_starter("--force-restart")
                        log(f"Forced restart exited with code {code}.")
                    except Exception as error:
                        log(f"Forced restart failed: {error}")
                    failures = 0
                elif failures in (1, HANG_LIMIT // 2):
                    log(f"Port 8188 open but HTTP not answering ({failures * INTERVAL}s); "
                        f"waiting up to {HANG_LIMIT * INTERVAL}s before a forced restart.")
            else:
                log("ComfyUI unavailable; starting a replacement process.")
                try:
                    code = run_starter()
                    log(f"Starter exited with code {code}.")
                except Exception as error:
                    log(f"Starter failed: {error}")
                failures = 0
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()

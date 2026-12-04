"""Keep the local ComfyUI server available after a process crash."""
import ctypes
import datetime
import json
import pathlib
import subprocess
import time
import urllib.request


ROOT = pathlib.Path(__file__).resolve().parent
PYTHON = ROOT / "ComfyUI_windows_portable/python_embeded/python.exe"
STARTER = ROOT / "open-comfyui.py"
LOG = ROOT / "logs/watchdog.log"
URL = "http://127.0.0.1:8188/system_stats"
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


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


def main():
    kernel32 = ctypes.windll.kernel32
    mutex = kernel32.CreateMutexW(None, False, "Local\\QwenComfyUIWatchdog")
    if not mutex or kernel32.GetLastError() == 183:
        return

    log("Watchdog started.")
    while True:
        if not ready():
            log("ComfyUI unavailable; starting a replacement process.")
            try:
                with LOG.open("a", encoding="utf-8") as output:
                    result = subprocess.run(
                        [str(PYTHON), "-s", str(STARTER), "--check-only"],
                        cwd=ROOT,
                        stdout=output,
                        stderr=subprocess.STDOUT,
                        timeout=240,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                log(f"Starter exited with code {result.returncode}.")
            except Exception as error:
                log(f"Starter failed: {error}")
        time.sleep(15)


if __name__ == "__main__":
    main()

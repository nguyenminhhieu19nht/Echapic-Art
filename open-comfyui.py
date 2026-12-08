"""Start the installed local server if needed, then open Edge.

Single-instance rules
---------------------
ComfyUI needs 20-40 s before it binds port 8188. Two starters that both probe
the port inside that window used to spawn two servers; they then fought over
the GPU and the asset database until neither answered HTTP, while the port
looked "occupied" so no replacement could start either. The starter now:

* serialises itself with a named mutex, so only one start attempt runs at a
  time (the watchdog and a double-clicked Start-ComfyUI.bat cannot race),
* reuses the recorded PID while that process is still alive,
* treats a listening socket whose owner has exited as a leftover and waits for
  it instead of refusing to start,
* reports a hung server distinctly, so ``--force-restart`` can fix it.
"""
import ctypes
import datetime
import json
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
BASE = ROOT / 'ComfyUI_windows_portable'
URL = 'http://127.0.0.1:8188'
PID_FILE = ROOT / 'logs/server-detached.pid'
MUTEX_NAME = 'Local\\EchapicArtComfyUIStarter'
START_TIMEOUT = 240
STILL_ACTIVE = 259
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
KERNEL32 = ctypes.windll.kernel32

def ready():
    try:
        with OPENER.open(URL + '/system_stats', timeout=3) as response:
            stats = json.load(response)
        return 'comfyui_version' in stats.get('system', {})
    except (OSError, ValueError):
        return False

def port_open():
    """True when something accepts TCP on 8188, even if it never answers HTTP."""
    with socket.socket() as connection:
        connection.settimeout(1.5)
        return connection.connect_ex(('127.0.0.1', 8188)) == 0

def process_alive(pid):
    """True only for a live process; a zombie handle counts as dead."""
    if not pid or pid <= 0:
        return False
    handle = KERNEL32.OpenProcess(0x1000, False, int(pid))  # QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        if not KERNEL32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value == STILL_ACTIVE
    finally:
        KERNEL32.CloseHandle(handle)

def recorded_pid():
    try:
        return int(PID_FILE.read_text(encoding='utf-8').strip())
    except (OSError, ValueError):
        return None

def starter_lock(wait_seconds=5.0):
    """Named mutex so two starters never spawn two servers."""
    handle = KERNEL32.CreateMutexW(None, False, MUTEX_NAME)
    if not handle:
        return None
    if KERNEL32.WaitForSingleObject(handle, int(wait_seconds * 1000)) != 0:
        KERNEL32.CloseHandle(handle)
        return None
    return handle

def release_lock(handle):
    if not handle:
        return
    KERNEL32.ReleaseMutex(handle)
    KERNEL32.CloseHandle(handle)

def wait_ready(timeout, process=None):
    deadline = time.monotonic() + timeout
    while not ready():
        if process is not None and process.poll() is not None:
            raise RuntimeError('ComfyUI stopped during startup. See the latest logs/server-*.stderr.log.')
        if time.monotonic() >= deadline:
            return False
        time.sleep(2)
    return True

def launch():
    (ROOT / 'logs').mkdir(exist_ok=True)
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    args = [str(BASE / 'python_embeded/python.exe'), '-s', 'ComfyUI/main.py',
            '--windows-standalone-build', '--listen', '127.0.0.1', '--port', '8188',
            '--offline', '--fast-disk', '--cache-none', '--preview-method', 'none', '--disable-auto-launch']
    with (ROOT / f'logs/server-{stamp}.stdout.log').open('ab') as stdout, (ROOT / f'logs/server-{stamp}.stderr.log').open('ab') as stderr:
        process = subprocess.Popen(args, cwd=BASE, stdin=subprocess.DEVNULL,
                                   stdout=stdout, stderr=stderr,
                                   creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
    PID_FILE.write_text(str(process.pid))
    print('Starting ComfyUI locally. Please wait...', flush=True)
    return process

def comfyui_pids():
    """Every live ComfyUI server started from this folder (best effort)."""
    found = []
    try:
        import psutil
    except ImportError:
        pid = recorded_pid()
        return [pid] if process_alive(pid) else []
    for item in psutil.process_iter(['pid', 'cmdline']):
        try:
            cmdline = item.info.get('cmdline') or []
        except Exception:
            continue
        joined = ' '.join(cmdline)
        if 'ComfyUI/main.py' in joined and 'python' in (cmdline[0] if cmdline else '').lower():
            found.append(item.info['pid'])
    return found

def stop_servers(timeout=20.0):
    """Stop every ComfyUI server of this install and wait for the port to clear."""
    pids = comfyui_pids()
    for pid in pids:
        try:
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)],
                           capture_output=True, timeout=15,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        except (OSError, subprocess.SubprocessError):
            pass
    deadline = time.monotonic() + timeout
    while port_open() and time.monotonic() < deadline:
        time.sleep(0.5)
    return pids

def ensure_server():
    if ready():
        return
    lock = starter_lock()
    if lock is None:
        # Another starter is already bringing the server up; wait for it.
        if wait_ready(START_TIMEOUT):
            return
        raise RuntimeError('Another start attempt is still running. Wait, then retry.')
    try:
        if ready():
            return
        pid = recorded_pid()
        if process_alive(pid):
            # A server is already booting; never start a second one.
            if wait_ready(START_TIMEOUT):
                return
            raise RuntimeError(
                'ComfyUI process ' + str(pid) + ' is running but not answering HTTP. '
                'Run "Start-ComfyUI.bat --force-restart" (or open-comfyui.py --force-restart) to replace it.')
        if port_open():
            # Socket left behind by a process that already exited: wait it out.
            deadline = time.monotonic() + 30
            while port_open() and time.monotonic() < deadline:
                time.sleep(1)
            if port_open():
                raise RuntimeError(
                    'Port 8188 is held by a leftover socket but no ComfyUI process is alive. '
                    'Close the program holding it (or reboot) and retry; no extra server was started.')
        process = launch()
        if not wait_ready(START_TIMEOUT, process):
            raise RuntimeError('Still starting after ' + str(START_TIMEOUT) + ' seconds. Check the latest server log before retrying.')
    finally:
        release_lock(lock)

def restart_server():
    lock = starter_lock()
    if lock is None:
        raise RuntimeError('Another start attempt is running. Wait, then retry.')
    try:
        stopped = stop_servers()
        if stopped:
            print('Stopped ComfyUI process(es): ' + ', '.join(str(pid) for pid in stopped), flush=True)
        process = launch()
        if not wait_ready(START_TIMEOUT, process):
            raise RuntimeError('Still starting after ' + str(START_TIMEOUT) + ' seconds. Check the latest server log.')
    finally:
        release_lock(lock)

def main():
    if '--force-restart' in sys.argv:
        restart_server()
    else:
        ensure_server()
    print('ComfyUI ready: ' + URL, flush=True)
    if '--check-only' in sys.argv or '--force-restart' in sys.argv:
        return
    edge = pathlib.Path(r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe')
    if not edge.exists():
        edge = pathlib.Path(r'C:\Program Files\Microsoft\Edge\Application\msedge.exe')
    if not edge.exists():
        raise RuntimeError('Microsoft Edge was not found. Open ' + URL + ' manually.')
    subprocess.Popen([str(edge), URL + '/mobile'], creationflags=subprocess.CREATE_NO_WINDOW)
    print('Server continues in the background. Closing Edge does not stop it.')

if __name__ == '__main__':
    try:
        main()
    except Exception as error:
        print('ERROR:', error, file=sys.stderr)
        sys.exit(1)

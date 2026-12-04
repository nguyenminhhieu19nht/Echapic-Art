"""Start the installed local server if needed, then open Edge."""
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
OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

def ready():
    try:
        with OPENER.open(URL + '/system_stats', timeout=3) as response:
            stats = json.load(response)
        return 'comfyui_version' in stats.get('system', {})
    except (OSError, ValueError):
        return False

def main():
    process = None
    if not ready():
        with socket.socket() as connection:
            occupied = connection.connect_ex(('127.0.0.1', 8188)) == 0
        if occupied:
            raise RuntimeError('Port 8188 is occupied or ComfyUI is still starting. Wait, then retry. No extra server started.')
        (ROOT / 'logs').mkdir(exist_ok=True)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
        args = [str(BASE / 'python_embeded/python.exe'), '-s', 'ComfyUI/main.py',
                '--windows-standalone-build', '--listen', '127.0.0.1', '--port', '8188',
                '--offline', '--fast-disk', '--cache-none', '--preview-method', 'none', '--disable-auto-launch']
        with (ROOT / f'logs/server-{stamp}.stdout.log').open('ab') as stdout, (ROOT / f'logs/server-{stamp}.stderr.log').open('ab') as stderr:
            process = subprocess.Popen(args, cwd=BASE, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr,
                                       creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
        (ROOT / 'logs/server-detached.pid').write_text(str(process.pid))
        print('Starting ComfyUI locally. Please wait...', flush=True)
        deadline = time.monotonic() + 180
        while not ready():
            if process.poll() is not None:
                raise RuntimeError('ComfyUI stopped during startup. See the latest logs/server-*.stderr.log.')
            if time.monotonic() >= deadline:
                raise RuntimeError('Still starting after 180 seconds. Check the latest server log before retrying.')
            time.sleep(2)
    print('ComfyUI ready: ' + URL, flush=True)
    if '--check-only' in sys.argv:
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

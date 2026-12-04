"""Read-only remote setup diagnosis; never changes Tailscale settings."""
import json
import pathlib
import subprocess
import urllib.request

cli = pathlib.Path(r'C:\Program Files\Tailscale\tailscale.exe')
if not cli.exists():
    raise SystemExit('Tailscale is not installed.')
run = subprocess.run([str(cli), 'status', '--json'], capture_output=True, text=True)
if run.returncode:
    raise SystemExit('Cannot read Tailscale status; confirm the service is running.')
status = json.loads(run.stdout)
self_node = status.get('Self') or {}
peers = status.get('Peer') or {}
summary = {
    'state': status.get('BackendState'),
    'authenticated': status.get('BackendState') == 'Running',
    'device': self_node.get('HostName'),
    'dns_name': self_node.get('DNSName'),
    'peers': [{'device': n.get('HostName'), 'os': n.get('OS'), 'online': n.get('Online'),
               'same_owner': n.get('UserID') == self_node.get('UserID')} for n in peers.values()],
}
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
try:
    with opener.open('http://127.0.0.1:8188/system_stats', timeout=5) as response:
        local = json.load(response)
    summary['comfyui_ready'] = 'comfyui_version' in local.get('system', {})
except (OSError, ValueError):
    summary['comfyui_ready'] = False
print(json.dumps(summary, indent=2))
serve = subprocess.run([str(cli), 'serve', 'status'], capture_output=True, text=True)
print(serve.stdout or serve.stderr)

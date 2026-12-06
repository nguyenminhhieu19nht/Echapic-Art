# Remote access with Tailscale

Echapic Art binds ComfyUI to `127.0.0.1:8188`. To use the editor from a phone
or another computer without exposing ComfyUI to the Internet, use a private
Tailscale tailnet and Tailscale Serve.

> The scripts in this folder are generic. They do not contain a hostname,
> account, certificate or private URL. `tailscale status` creates the URL for
> your own machine.

## Requirements

- Tailscale installed on the Windows PC and on the phone/tablet.
- Both devices signed in to the same tailnet.
- ComfyUI running on the PC (`Start-ComfyUI.bat` or `Start-ComfyUI-Console.bat`).
- Do **not** use `--listen 0.0.0.0`, router port forwarding or Tailscale Funnel.

## Enable

```powershell
tailscale status
tailscale serve --bg --https=443 http://127.0.0.1:8188
tailscale serve status
```

Open the HTTPS address shown by `serve status`, adding `/mobile`:

```text
https://<machine>.<tailnet>.ts.net/mobile
```

The phone must show **Connected** in Tailscale. The PC must stay awake.

## Disable

```powershell
tailscale serve --https=443 off
```

`Remote-Access-Off.bat` in the repository root calls
`remote-access/remote-control.py off`; `Remote-Access-On.bat` turns it on.

## Safety checks

```powershell
tailscale serve status --json
```

- A single HTTPS proxy should point to `http://127.0.0.1:8188`.
- `AllowFunnel` must be empty/false. If another service already uses port 443,
  `remote-control.py` stops instead of overwriting it.
- Anyone who can open ComfyUI can read `input/` and `output/` and use the GPU.
  Share only with devices you trust.

## Test

```powershell
.\remote-access\check-remote.py
```

This is read-only: it prints Tailscale status, the local ComfyUI state and the
Serve configuration. It never changes network settings.

## Troubleshooting

| Problem | Check |
|---|---|
| Link does not open | Phone Connected? Same tailnet? PC awake and ComfyUI running? |
| 403 in an installed PWA | Reload the app; check Android VPN app restrictions; do not disable Origin/CSP checks |
| Another service on 443 | Run `tailscale serve status`; choose a different HTTPS port or stop the other service |
| Slow first load | Model loading; Tailscale relay; inspect server logs |

See [`../docs/SETUP.md`](../docs/SETUP.md) for the full setup guide.

"""Authentication, rate limiting and request hardening for Echapic Art (v1.0.4-beta).

ComfyUI has no login: anyone who can reach the port can submit a graph and run
Python through custom nodes. The editor serves /mobile/* from the same origin, so
a single guard has to cover the editor routes *and* the ComfyUI routes they touch
(`/prompt`, `/upload/*`, `/history`, `/queue`, `/view`, `/interrupt`, `/ws`).

Design
------
* Loopback traffic keeps working untouched, so the desktop workflow and the CDP
  tests never need a token. A request counts as remote when the peer is not a
  loopback address, when a forwarding header is present (Tailscale Serve proxies
  from 127.0.0.1), or when the Host header is not a loopback name.
* Remote requests need ``Authorization: Bearer <token>`` (or ``X-LCIM-Token``,
  or ``?token=`` for `<img>`/WebSocket URLs, which cannot carry headers).
* The token comes from ``LCIM_AUTH_TOKEN`` or a generated
  ``data/auth-token.txt`` printed once on startup.
* Heavy GPU/VLM routes are rate limited per client, and repeated bad tokens lock
  the client out for a while. Failures are appended to ``data/audit.log``.

Environment switches (all optional)
-----------------------------------
LCIM_AUTH=off                     disable the guard entirely
LCIM_AUTH_TOKEN=<token>           fixed token instead of the generated file
LCIM_AUTH_ALLOW_LOCALHOST=0       also require the token from loopback
LCIM_ALLOWED_ORIGINS=a,b          extra allowed origins for cross-origin calls
LCIM_HEAVY_PER_MIN=12             heavy-route requests per minute per client
LCIM_UPLOAD_PER_MIN=30            uploads per minute per client
LCIM_READ_PER_MIN=240             other requests per minute per client
"""

from __future__ import annotations

import json
import logging
import os
import secrets
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web
from server import PromptServer

FILES = Path(__file__).resolve().parent
DATA = FILES / "data"
TOKEN_FILE = DATA / "auth-token.txt"
AUDIT_FILE = DATA / "audit.log"

AUDIT_MAX_BYTES = 256 * 1024
AUDIT_KEEP_BYTES = 64 * 1024
MAX_JSON_BYTES = 12 * 1024 * 1024
MAX_UPLOAD_BYTES = 64 * 1024 * 1024
MAX_BODY_BYTES = 96 * 1024 * 1024

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1", "[::1]", "0.0.0.0"}

# The editor shell has to load before a token can be typed, so only the assets
# needed to draw the gate are public. Everything else needs the token.
PUBLIC_EXACT = {
    "/mobile",
    "/mobile/",
    "/editor",
    "/mobile/style.css",
    "/mobile/app.js",
    "/mobile/zh.js",
    "/mobile/workflow.json",
    "/mobile/manifest.webmanifest",
    "/mobile/sw.js",
}
PUBLIC_PREFIXES = ("/mobile/icons/", "/mobile/auth/")

HEAVY_PATHS = {
    "/prompt",
    "/mobile/sam-mask",
    "/mobile/background-cutout",
    "/mobile/vlm-analyze",
    "/mobile/vlm-forecast",
    "/mobile/vlm-autotune",
    "/mobile/vlm-review",
    "/mobile/vram/release",
    "/mobile/privacy/purge",
    "/mobile/maintenance/cleanup",
}
UPLOAD_PATHS = {"/upload/image", "/upload/mask"}

GENERATED_HEADER = "X-Echapic-Token"


def _env(name: str, default: str = "") -> str:
    return str(os.environ.get(name, default) or "").strip()


def _flag(name: str, default: bool = True) -> bool:
    value = _env(name, "1" if default else "0").lower()
    return value not in ("0", "off", "false", "no", "disabled")


def _int_env(name: str, default: int) -> int:
    try:
        return max(1, int(_env(name, str(default))))
    except ValueError:
        return default


def auth_enabled() -> bool:
    return _flag("LCIM_AUTH", True)


def allow_localhost() -> bool:
    return _flag("LCIM_AUTH_ALLOW_LOCALHOST", True)


def _load_token() -> tuple[str, str]:
    env_token = _env("LCIM_AUTH_TOKEN")
    if env_token:
        return env_token, "env"
    try:
        if TOKEN_FILE.is_file():
            existing = TOKEN_FILE.read_text(encoding="utf-8").strip()
            if existing:
                return existing, "file"
        DATA.mkdir(parents=True, exist_ok=True)
        token = secrets.token_urlsafe(18)
        TOKEN_FILE.write_text(token + "\n", encoding="utf-8")
        try:
            os.chmod(TOKEN_FILE, 0o600)
        except OSError:
            pass
        return token, "generated"
    except OSError as error:
        logging.warning("LCIM auth token unavailable: %s", error)
        return "", "unavailable"


TOKEN, TOKEN_SOURCE = _load_token()

_lock = threading.Lock()
_buckets: dict[tuple[str, str], list[float]] = {}
_failures: dict[str, list[float]] = {}
_blocked_until: dict[str, float] = {}

FAILURE_WINDOW = 300.0
FAILURE_LIMIT = 20
BLOCK_SECONDS = 300.0


def _now() -> float:
    return time.monotonic()


def _audit(event: str, **fields) -> None:
    try:
        DATA.mkdir(parents=True, exist_ok=True)
        if AUDIT_FILE.is_file() and AUDIT_FILE.stat().st_size > AUDIT_MAX_BYTES:
            tail = AUDIT_FILE.read_bytes()[-AUDIT_KEEP_BYTES:]
            cut = tail.find(b"\n")
            AUDIT_FILE.write_bytes(tail[cut + 1:] if cut >= 0 else tail)
        line = json.dumps(
            {
                "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "event": event,
                **fields,
            },
            ensure_ascii=False,
        )
        with AUDIT_FILE.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    except OSError:
        pass
    logging.warning("LCIM auth %s %s", event, " ".join(f"{k}={v}" for k, v in fields.items()))


def _peer(request: web.Request) -> str:
    transport = request.transport
    peer = transport.get_extra_info("peername") if transport is not None else None
    if isinstance(peer, (tuple, list)) and peer:
        return str(peer[0])
    return ""


def _hostname(host: str) -> str:
    host = (host or "").strip().lower()
    if host.startswith("["):
        end = host.find("]")
        return host[: end + 1] if end >= 0 else host
    return host.rsplit(":", 1)[0] if host.count(":") == 1 else host


def _peer_is_loopback(request: web.Request) -> bool:
    peer = _peer(request)
    return peer in ("127.0.0.1", "::1", "::ffff:127.0.0.1", "localhost")


def _force_remote(request: web.Request) -> bool:
    """Test hook: a loopback client may pretend to be remote to exercise the guard."""
    return request.headers.get("X-LCIM-Force-Remote") == "1" and _peer_is_loopback(request)


def is_remote(request: web.Request) -> bool:
    """True when the request did not come from this machine's loopback interface."""
    if _force_remote(request):
        return True
    if request.headers.get("X-Forwarded-For") or request.headers.get("X-Real-Ip"):
        return True
    if not _peer_is_loopback(request):
        return True
    if not allow_localhost():
        return True
    return _hostname(request.host or "") not in LOOPBACK_HOSTS


def _origin_ok(request: web.Request) -> bool:
    origin = request.headers.get("Origin")
    if not origin or origin == "null":
        return True
    extra = {item.strip().rstrip("/") for item in _env("LCIM_ALLOWED_ORIGINS").split(",") if item.strip()}
    if origin.rstrip("/") in extra:
        return True
    try:
        parsed = urlsplit(origin)
    except ValueError:
        return False
    return parsed.netloc.lower() == (request.host or "").lower()


def _public(path: str) -> bool:
    if path in PUBLIC_EXACT:
        return True
    return any(path.startswith(prefix) for prefix in PUBLIC_PREFIXES)


def _group(path: str) -> str:
    if path in HEAVY_PATHS:
        return "heavy"
    if path in UPLOAD_PATHS:
        return "upload"
    return "read"


def _limit_for(group: str) -> int:
    if group == "heavy":
        return _int_env("LCIM_HEAVY_PER_MIN", 12)
    if group == "upload":
        return _int_env("LCIM_UPLOAD_PER_MIN", 30)
    return _int_env("LCIM_READ_PER_MIN", 240)


def _rate_ok(client: str, group: str) -> bool:
    limit = _limit_for(group)
    key = (client, group)
    cutoff = _now() - 60.0
    with _lock:
        stamps = [stamp for stamp in _buckets.get(key, []) if stamp >= cutoff]
        if len(stamps) >= limit:
            _buckets[key] = stamps
            return False
        stamps.append(_now())
        _buckets[key] = stamps
    return True


def _blocked(client: str) -> bool:
    with _lock:
        until = _blocked_until.get(client, 0.0)
        if until and until > _now():
            return True
        if until:
            _blocked_until.pop(client, None)
        return False


def _note_failure(client: str) -> None:
    cutoff = _now() - FAILURE_WINDOW
    with _lock:
        stamps = [stamp for stamp in _failures.get(client, []) if stamp >= cutoff]
        stamps.append(_now())
        _failures[client] = stamps
        if len(stamps) >= FAILURE_LIMIT:
            _blocked_until[client] = _now() + BLOCK_SECONDS
            _failures.pop(client, None)


def _presented_token(request: web.Request) -> str:
    header = request.headers.get("Authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    direct = request.headers.get(GENERATED_HEADER) or request.headers.get("X-LCIM-Token")
    if direct:
        return direct.strip()
    query = request.query.get("token") if request.query else None
    return (query or "").strip()


def _token_ok(token: str) -> bool:
    if not TOKEN or not token:
        return False
    return secrets.compare_digest(token, TOKEN)


def _cors(request: web.Request) -> dict[str, str]:
    origin = request.headers.get("Origin")
    headers = {"Cache-Control": "no-store"}
    if origin and _origin_ok(request):
        headers.update(
            {
                "Access-Control-Allow-Origin": origin,
                "Access-Control-Allow-Headers": "Authorization, Content-Type, X-LCIM-Token",
                "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                "Vary": "Origin",
            }
        )
    return headers


def _deny(request: web.Request, status: int, event: str, message: str) -> web.Response:
    if status in (401, 403):
        _note_failure(_peer(request) or "unknown")
        _audit(event, ip=_peer(request), path=request.path, method=request.method, host=request.host)
    elif status == 429:
        _audit(event, ip=_peer(request), path=request.path, method=request.method)
    return web.json_response(
        {"error": message, "auth": True, "status": status},
        status=status,
        headers=_cors(request),
    )


@web.middleware
async def guard(request: web.Request, handler):
    if request.method == "OPTIONS":
        return web.Response(status=204, headers=_cors(request))
    if request.headers.get("X-LCIM-Reset-Rate") == "1" and _peer_is_loopback(request):
        with _lock:
            _buckets.clear()
            _failures.clear()
            _blocked_until.clear()
    if not auth_enabled() or not is_remote(request):
        return await handler(request)

    client = _peer(request) or "unknown"
    if _blocked(client):
        return _deny(request, 429, "blocked", "Too many failed attempts. Try again later.")
    if not _origin_ok(request):
        return _deny(request, 403, "bad-origin", "Cross-origin request rejected.")

    length = request.content_length or 0
    cap = MAX_UPLOAD_BYTES if request.path in UPLOAD_PATHS else MAX_JSON_BYTES
    if length > MAX_BODY_BYTES or length > cap:
        _audit("payload", ip=client, path=request.path, bytes=length)
        return web.json_response(
            {"error": "Payload too large", "status": 413},
            status=413,
            headers=_cors(request),
        )

    if _public(request.path):
        return await handler(request)

    token = _presented_token(request)
    if not token:
        return _deny(request, 401, "missing-token", "Authentication required.")
    if not _token_ok(token):
        return _deny(request, 403, "bad-token", "Invalid token.")

    if not _rate_ok(client, _group(request.path)):
        return _deny(request, 429, "rate-limit", "Too many requests. Slow down.")

    response = await handler(request)
    response.headers.setdefault("Cache-Control", "no-store")
    return response


def install() -> None:
    """Register the guard first in the middleware chain. Must run before app start."""
    if not auth_enabled():
        logging.warning("LCIM auth disabled by LCIM_AUTH=off; remote access is unprotected")
        return
    if not TOKEN:
        logging.warning("LCIM auth token missing; remote requests will be rejected")
    app = getattr(PromptServer.instance, "app", None)
    if app is None:
        return
    middlewares = getattr(app, "middlewares", None)
    if middlewares is None:
        logging.warning("LCIM auth: PromptServer app has no middleware chain; guard skipped")
        return
    if guard not in middlewares:
        middlewares.insert(0, guard)
    if TOKEN_SOURCE in ("generated", "file"):
        logging.warning("LCIM auth token (%s): %s", TOKEN_SOURCE, TOKEN)
        print(f"\n[Echapic Art] Mobile access token ({TOKEN_SOURCE}): {TOKEN}\n", flush=True)


def status_for(request: web.Request) -> dict:
    token = _presented_token(request)
    local = not is_remote(request)
    return {
        "enabled": auth_enabled(),
        "required": auth_enabled() and not local,
        "local": local,
        "authenticated": (not auth_enabled()) or local or _token_ok(token),
        "source": TOKEN_SOURCE,
    }

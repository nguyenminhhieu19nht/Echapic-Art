"""Batch controls for the Album Engine (v1.0.6).

The editor stages a separate edit per album image. These routes let the phone
cancel exactly one image, wipe the whole run, and download a finished album as
a single ZIP built on the laptop instead of inside the browser tab.

Routes
------
POST /mobile/batch-control   action "skip" (one prompt) or "hard_stop" (all)
POST /mobile/batch-album     register an album's image refs, return a token
GET  /mobile/batch-zip       stream the registered album as one .zip

The album registry is bounded and expires, so a phone that closes the tab does
not pin image refs on the server. The ZIP is written under ``temp/`` and always
deleted in ``finally``, even when the client disconnects mid-stream.
"""

from __future__ import annotations

import asyncio
import logging
import os
import secrets
import threading
import time
import zipfile
from collections import OrderedDict
from pathlib import Path

import folder_paths
from aiohttp import web
from server import PromptServer

NO_STORE = {"Cache-Control": "no-store"}
ALBUM_TTL = 1800.0
ALBUM_LIMIT = 64
ZIP_CHUNK = 256 * 1024


def _int_env(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, str(default))))
    except ValueError:
        return default


def zip_max_items() -> int:
    return _int_env("LCIM_ZIP_MAX_ITEMS", 60)


def zip_max_bytes() -> int:
    return _int_env("LCIM_ZIP_MAX_BYTES", 512 * 1024 * 1024)


# --------------------------------------------------------------------------- #
# VLM socket registry: hard stop closes the chat connection Ollama is holding
# --------------------------------------------------------------------------- #

_sockets_lock = threading.Lock()
_sockets: set = set()


def track_socket(response) -> None:
    with _sockets_lock:
        _sockets.add(response)


def drop_socket(response) -> None:
    with _sockets_lock:
        _sockets.discard(response)


def abort_sockets() -> int:
    with _sockets_lock:
        pending = list(_sockets)
        _sockets.clear()
    closed = 0
    for response in pending:
        try:
            response.close()
            closed += 1
        except Exception:
            pass
    return closed


# --------------------------------------------------------------------------- #
# album registry
# --------------------------------------------------------------------------- #

_albums: "OrderedDict[str, tuple[float, list[dict]]]" = OrderedDict()
_albums_lock = threading.Lock()


def _album_put(items: list[dict]) -> str:
    token = secrets.token_urlsafe(18)
    with _albums_lock:
        _albums[token] = (time.monotonic(), items)
        _albums.move_to_end(token)
        while len(_albums) > ALBUM_LIMIT:
            _albums.popitem(last=False)
    return token


def _album_get(token: str) -> list[dict] | None:
    with _albums_lock:
        entry = _albums.get(token)
        if entry is None:
            return None
        if time.monotonic() - entry[0] > ALBUM_TTL:
            _albums.pop(token, None)
            return None
        _albums.move_to_end(token)
        return entry[1]


def _album_prune() -> None:
    cutoff = time.monotonic() - ALBUM_TTL
    with _albums_lock:
        for token in [name for name, (stamp, _) in _albums.items() if stamp < cutoff]:
            _albums.pop(token, None)


def _ref(value) -> dict:
    from . import _image_ref
    return _image_ref(value, default_type="output")


def _path(ref: dict) -> Path:
    from . import _image_path
    return _image_path(ref)


# --------------------------------------------------------------------------- #
# queue helpers
# --------------------------------------------------------------------------- #

def _queue():
    return PromptServer.instance.prompt_queue


def _skip(prompt_id: str) -> dict:
    queue = _queue()
    interrupted = bool(prompt_id) and queue.interrupt_if_running(prompt_id)
    dequeued = False
    if prompt_id and not interrupted:
        dequeued = queue.delete_queue_item(lambda item: item[1] == prompt_id)
    return {"interrupted": interrupted, "dequeued": dequeued,
            "remaining": queue.get_tasks_remaining()}


def _hard_stop(names: list[str]) -> dict:
    import nodes
    queue = _queue()
    queue.wipe_queue()
    nodes.interrupt_processing()
    aborted = abort_sockets()
    try:
        from . import tools
        release = tools.release_vlm_vram()
        vlm_aborted = aborted + len(release.get("released") or [])
    except Exception as error:
        logging.warning("LCIM hard stop could not release the VLM: %s", type(error).__name__)
        vlm_aborted = aborted
    removed = None
    if names:
        try:
            from . import tools
            removed = tools.cleanup_temp(0, None, names)
        except Exception as error:
            logging.warning("LCIM hard stop cleanup failed: %s", type(error).__name__)
    return {"wiped": True, "interrupted": True, "vlm_aborted": vlm_aborted,
            "temp_removed": removed, "remaining": queue.get_tasks_remaining()}


# --------------------------------------------------------------------------- #
# ZIP
# --------------------------------------------------------------------------- #

def _build_zip(entries: list[tuple[Path, str]], target: Path) -> tuple[int, int]:
    count = 0
    total = 0
    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED, allowZip64=True) as archive:
        for path, name in entries:
            size = path.stat().st_size
            if total + size > zip_max_bytes():
                raise ValueError("album exceeds the configured ZIP size limit")
            archive.write(path, arcname=name)
            total += size
            count += 1
    return count, total


# --------------------------------------------------------------------------- #
# routes
# --------------------------------------------------------------------------- #

@PromptServer.instance.routes.post("/mobile/batch-control")
async def mobile_batch_control(request):
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    if not isinstance(body, dict):
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    action = str(body.get("action") or "")
    loop = asyncio.get_running_loop()
    try:
        if action == "skip":
            prompt_id = str(body.get("prompt_id") or "").strip()
            if not prompt_id:
                return web.json_response({"error": "missing prompt_id"}, status=400, headers=NO_STORE)
            return web.json_response(await loop.run_in_executor(None, _skip, prompt_id),
                                     headers=NO_STORE)
        if action == "hard_stop":
            names = [str(name) for name in (body.get("names") or []) if name][:4000]
            return web.json_response(await loop.run_in_executor(None, _hard_stop, names),
                                     headers=NO_STORE)
    except Exception as error:
        logging.warning("LCIM batch control failed: %s", type(error).__name__)
        return web.json_response({"error": str(error)}, status=500, headers=NO_STORE)
    return web.json_response({"error": "unknown action"}, status=400, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/batch-album")
async def mobile_batch_album(request):
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    raw = body.get("items") if isinstance(body, dict) else None
    if not isinstance(raw, list) or not raw:
        return web.json_response({"error": "missing items"}, status=400, headers=NO_STORE)
    if len(raw) > zip_max_items():
        return web.json_response({"error": "too many items", "limit": zip_max_items()},
                                 status=400, headers=NO_STORE)
    items = []
    try:
        for value in raw:
            ref = _ref(value)
            _path(ref)
            items.append(ref)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400, headers=NO_STORE)
    _album_prune()
    token = _album_put(items)
    return web.json_response({"token": token, "count": len(items)}, headers=NO_STORE)


@PromptServer.instance.routes.get("/mobile/batch-zip")
async def mobile_batch_zip(request):
    token = str(request.query.get("album") or "").strip()
    items = _album_get(token) if token else None
    if not items:
        return web.json_response({"error": "album not found"}, status=404, headers=NO_STORE)
    temp_dir = Path(folder_paths.get_temp_directory()).resolve()
    temp_dir.mkdir(parents=True, exist_ok=True)
    target = temp_dir / f"batch-album-{secrets.token_hex(8)}.zip"
    response = None
    try:
        entries = []
        for index, ref in enumerate(items[: zip_max_items()]):
            path = _path(ref)
            stem = Path(ref["filename"]).stem or f"image-{index + 1}"
            entries.append((path, f"echapic-{index + 1:02d}-{stem}{path.suffix}"))
        loop = asyncio.get_running_loop()
        count, total = await loop.run_in_executor(None, _build_zip, entries, target)
        response = web.StreamResponse(headers={
            "Content-Type": "application/zip",
            "Content-Disposition": f'attachment; filename="echapic-art-{count}.zip"',
            "Content-Length": str(target.stat().st_size),
            "Cache-Control": "no-store",
            "X-LCIM-Items": str(count),
            "X-LCIM-Bytes": str(total),
        })
        await response.prepare(request)
        with target.open("rb") as handle:
            while True:
                chunk = handle.read(ZIP_CHUNK)
                if not chunk:
                    break
                await response.write(chunk)
        await response.write_eof()
        return response
    except ValueError as error:
        if response is None:
            return web.json_response({"error": str(error)}, status=400, headers=NO_STORE)
        raise
    except Exception as error:
        logging.warning("LCIM batch zip failed: %s", type(error).__name__)
        if response is None:
            return web.json_response({"error": str(error)}, status=500, headers=NO_STORE)
        raise
    finally:
        try:
            target.unlink()
        except OSError:
            pass


def install() -> None:
    logging.info("LCIM batch controls ready (zip max %d items / %d bytes)",
                 zip_max_items(), zip_max_bytes())
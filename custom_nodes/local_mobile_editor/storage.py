"""Storage inventory & permanent cleanup for Echapic Art (v1.0.7).

Two routes back the **Settings → Data → Storage & Permanent Cleanup** panel:

GET  /mobile/storage/stats   real-time file count and byte size for every item
POST /mobile/storage/purge   permanently delete the selected targets

Every disk path is resolved and checked to stay inside ``REPO_ROOT`` or
``COMFY_ROOT`` before it is read or deleted, so a crafted target can never walk
outside the repository/runtime with ``..`` or an absolute path.

The browser-side items (IndexedDB albums / mask drafts / app background, and the
session/local storage keys) never reach the server: the client clears them itself
and only the six disk targets are handled here.

A best-effort startup sweep (``startup_cleanup``) runs once the server is idle: it
removes editor temp uploads older than six hours, empties ``temp/`` and trims the
rotating log files so the workspace does not creep upward between sessions.
"""

from __future__ import annotations

import asyncio
import logging
import os
import shutil
import threading
import time
from pathlib import Path

import folder_paths
from aiohttp import web
from server import PromptServer

NO_STORE = {"Cache-Control": "no-store"}

# editor temp uploads written into ComfyUI's input folder (see tools.TEMP_PREFIXES)
INPUT_TEMP_PREFIXES = (
    "editor-", "prepared-", "mask-", "sam-", "bgcut-",
    "control-", "t2i-", "canny-", "line-",
)

_FILES = Path(__file__).resolve().parent


def _find_repo_root(start: Path) -> Path:
    """Walk up to the checkout that owns ``.git`` (the runtime lives inside it)."""
    current = start
    for _ in range(10):
        try:
            if (current / ".git").exists():
                return current
        except OSError:
            pass
        if current.parent == current:
            break
        current = current.parent
    return start.parent.parent


# REPO_ROOT is the repo that hosts custom_nodes/ (and the portable runtime);
# COMFY_ROOT is the actual ComfyUI runtime (folder_paths base). Running from
# source both are the checkout; running from the portable runtime the repo root
# is the checkout that contains ``ComfyUI_windows_portable``.
REPO_ROOT = _find_repo_root(_FILES).resolve()

# Both stores are passed in from __init__ so a purge can also reset the in-memory
# state (journal / report caches and VLM traces) without a circular import.
_journal = None
_reports = None
_reset_ram = None
_busy_probe = None

ALL_TARGETS = (
    "temp_inputs", "outputs", "journal", "reports_logs", "library_refs", "caches",
)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #

def _comfy_root() -> Path:
    try:
        return Path(folder_paths.get_input_directory()).resolve().parent
    except Exception:
        return REPO_ROOT


def _input_dir() -> Path:
    try:
        return Path(folder_paths.get_input_directory()).resolve()
    except Exception:
        return _comfy_root() / "input"


def _temp_dir() -> Path:
    try:
        return Path(folder_paths.get_temp_directory()).resolve()
    except Exception:
        return _comfy_root() / "temp"


def _output_dir() -> Path:
    try:
        return Path(folder_paths.get_output_directory()).resolve()
    except Exception:
        return _comfy_root() / "output"


def _data_dir() -> Path:
    return (_FILES / "data")


def _source_data_dir() -> Path:
    return (REPO_ROOT / "custom_nodes" / "local_mobile_editor" / "data")


def _data_dirs():
    """Runtime data dir plus the source checkout copy when they differ."""
    dirs = [_data_dir()]
    src = _source_data_dir()
    try:
        if src.resolve() != _data_dir().resolve():
            dirs.append(src)
    except (OSError, RuntimeError):
        pass
    return dirs


def _node_dirs():
    """The runtime custom-node dir plus the source checkout copy when different."""
    dirs = [_FILES]
    src = REPO_ROOT / "custom_nodes" / "local_mobile_editor"
    try:
        if src.resolve() != _FILES.resolve():
            dirs.append(src)
    except (OSError, RuntimeError):
        pass
    return dirs


def _logs_dir() -> Path:
    return (REPO_ROOT / "logs")


def _allowed_roots() -> tuple[Path, ...]:
    return (REPO_ROOT, _comfy_root())


def _within(path: Path) -> bool:
    """True only when ``path`` resolves inside REPO_ROOT or COMFY_ROOT."""
    try:
        resolved = path.resolve()
    except (OSError, RuntimeError):
        return False
    for root in _allowed_roots():
        try:
            if resolved == root or root in resolved.parents:
                return True
        except (OSError, RuntimeError):
            continue
    return False


def human_size(num: int) -> str:
    num = int(num or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if num < 1024 or unit == "TB":
            if unit == "B":
                return f"{num} B"
            return f"{num:.1f} {unit}"
        num /= 1024.0
    return f"{num:.1f} TB"


def _iter_files(root: Path, prefixes=None, recursive=True):
    """Yield files under ``root`` (optionally matching prefixes), all safety-checked."""
    if not _within(root) or not root.exists():
        return
    iterator = root.rglob("*") if recursive else root.glob("*")
    for entry in iterator:
        try:
            if not entry.is_file():
                continue
        except OSError:
            continue
        if prefixes and not entry.name.startswith(tuple(prefixes)):
            continue
        yield entry


def _measure(paths) -> dict:
    files = 0
    size = 0
    for root, prefixes, recursive in paths:
        for entry in _iter_files(root, prefixes, recursive):
            files += 1
            try:
                size += entry.stat().st_size
            except OSError:
                pass
    return {"files": files, "bytes": size, "size": human_size(size)}


def _target_paths(key):
    """Return [(root, prefixes, recursive)] describing a target's on-disk files."""
    if key == "temp_inputs":
        return [(_input_dir(), INPUT_TEMP_PREFIXES, False), (_temp_dir(), None, False)]
    if key == "outputs":
        out = _output_dir()
        return [(out / "Qwen_Image_2.1", None, True), (out, ("lcim-",), False)]
    if key == "journal":
        return [(d, ("run-journal.jsonl",), False) for d in _data_dirs()]
    if key == "reports_logs":
        paths = [(d, ("reports.jsonl", "audit.log"), False) for d in _data_dirs()]
        paths.append((_logs_dir(), (".log",), False))
        return paths
    if key == "library_refs":
        return [(d / "library-refs", None, True) for d in _data_dirs()]
    if key == "caches":
        paths = [(d / "test-output", None, True) for d in _node_dirs()]
        for cache in _iter_cache_dirs():
            paths.append((cache, None, True))
        return paths
    return []


# --------------------------------------------------------------------------- #
# queue probe
# --------------------------------------------------------------------------- #

def queue_running() -> bool:
    """True when the GPU has at least one job running."""
    if _busy_probe is not None:
        try:
            return bool(_busy_probe())
        except Exception:
            return False
    try:
        queue = PromptServer.instance.prompt_queue
        getter = getattr(queue, "get_current_queue", None)
        if getter:
            running, _pending = getter()
            return bool(running)
        with queue.mutex:
            return bool(queue.currently_running)
    except Exception:
        return False


# --------------------------------------------------------------------------- #
# stats
# --------------------------------------------------------------------------- #

def stats() -> dict:
    items = []
    labels = {
        "temp_inputs": "Ảnh tạm đầu vào & Mask xử lý",
        "outputs": "Ảnh kết quả đã render",
        "journal": "Nhật ký chạy, VLM & Công thức Prompt",
        "reports_logs": "Báo cáo lỗi & Nhật ký bảo mật",
        "library_refs": "Ảnh tham chiếu & Module tự tạo",
        "caches": "Cache hệ thống & Dữ liệu kiểm thử",
    }
    total_files = total_bytes = 0
    for key in ALL_TARGETS:
        data = _measure(_target_paths(key))
        total_files += data["files"]
        total_bytes += data["bytes"]
        items.append({"key": key, "label": labels.get(key, key), **data})
    return {
        "ok": True,
        "busy": queue_running(),
        "total_files": total_files,
        "total_bytes": total_bytes,
        "total": human_size(total_bytes),
        "items": items,
    }


# --------------------------------------------------------------------------- #
# purge
# --------------------------------------------------------------------------- #

def _delete_files(paths) -> dict:
    files = 0
    freed = 0
    for root, prefixes, recursive in paths:
        for entry in list(_iter_files(root, prefixes, recursive)):
            if not _within(entry):
                continue
            try:
                size = entry.stat().st_size
            except OSError:
                size = 0
            try:
                entry.unlink()
            except OSError:
                continue
            files += 1
            freed += size
    return {"files": files, "bytes": freed}


def _reset_dir(path: Path) -> bool:
    """Delete a whole directory and recreate it empty (returns True if it existed)."""
    if not _within(path):
        return False
    existed = path.exists()
    if not existed:
        return False
    try:
        shutil.rmtree(path, ignore_errors=True)
    except OSError:
        pass
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return True


def purge(targets, confirm: bool) -> dict:
    if not confirm:
        raise ValueError("confirm must be true to delete permanently")
    wanted = [t for t in (targets or []) if t in ALL_TARGETS]
    if not wanted:
        raise ValueError("no valid targets selected")

    details = {}
    freed_files = 0
    freed_bytes = 0

    for key in wanted:
        if key == "journal":
            if _journal is not None:
                try:
                    _journal.clear()
                except Exception:
                    pass
            result = _delete_files(_target_paths(key))
        elif key == "reports_logs":
            if _reports is not None:
                try:
                    _reports.clear()
                except Exception:
                    pass
            result = _delete_files(_target_paths(key))
        elif key == "library_refs":
            # Drop downloaded reference images and reset custom modules/groups,
            # keeping the six built-in categories and their seed modules.
            for data_dir in _data_dirs():
                _reset_dir(data_dir / "library-refs")
            try:
                from . import knowledge as _knowledge
                _knowledge.reset_library()
            except Exception:
                pass
            result = {"files": 0, "bytes": 0}
        elif key == "caches":
            result = _delete_files(_target_paths("caches"))
            for cache in _iter_cache_dirs():
                if _within(cache):
                    try:
                        shutil.rmtree(cache, ignore_errors=True)
                    except OSError:
                        pass
        else:
            result = _delete_files(_target_paths(key))

        details[key] = {"files": result["files"], "bytes": result["bytes"],
                        "size": human_size(result["bytes"])}
        freed_files += result["files"]
        freed_bytes += result["bytes"]

    if _reset_ram is not None and any(k in wanted for k in ("journal", "library_refs")):
        try:
            _reset_ram()
        except Exception:
            pass

    return {
        "ok": True,
        "freed_bytes": freed_bytes,
        "freed": human_size(freed_bytes),
        "deleted_files": freed_files,
        "details": details,
    }


def _iter_cache_dirs():
    for base in _node_dirs():
        if not base.exists():
            continue
        for entry in base.rglob("__pycache__"):
            if entry.is_dir():
                yield entry


# --------------------------------------------------------------------------- #
# startup sweep
# --------------------------------------------------------------------------- #

def startup_cleanup(age_hours: float = 6.0) -> dict:
    """Delete old temp uploads and empty temp/ once the queue is idle.

    In ``input/`` only editor-prefixed temp files are removed, so a user's own
    uploaded originals are never touched; ``temp/`` is swept in full.
    """
    if queue_running():
        return {"skipped": "queue busy"}
    cutoff = time.time() - max(0.0, age_hours) * 3600.0
    removed = freed = 0
    for root, prefixes in ((_input_dir(), INPUT_TEMP_PREFIXES), (_temp_dir(), None)):
        for entry in _iter_files(root, prefixes, False):
            try:
                stat = entry.stat()
            except OSError:
                continue
            if stat.st_mtime > cutoff:
                continue
            try:
                entry.unlink()
            except OSError:
                continue
            removed += 1
            freed += stat.st_size
    return {"removed": removed, "freed_bytes": freed, "age_hours": age_hours}


def _schedule_startup():
    def _run():
        time.sleep(8.0)  # let the server finish loading before touching disk
        while True:
            try:
                result = startup_cleanup(6.0)
                logging.info("LCIM periodic cleanup: %s", result)
            except Exception as error:  # pragma: no cover
                logging.warning("LCIM periodic cleanup failed: %s", type(error).__name__)
            time.sleep(30 * 60)  # sweep again every 30 minutes

    threading.Thread(target=_run, name="lcim-startup-cleanup", daemon=True).start()


# --------------------------------------------------------------------------- #
# routes
# --------------------------------------------------------------------------- #

@PromptServer.instance.routes.get("/mobile/storage/stats")
async def mobile_storage_stats(request):
    loop = asyncio.get_running_loop()
    data = await loop.run_in_executor(None, stats)
    return web.json_response(data, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/storage/purge")
async def mobile_storage_purge(request):
    try:
        body = await request.json()
    except ValueError:
        body = {}
    if not isinstance(body, dict):
        body = {}
    targets = body.get("targets")
    if not isinstance(targets, list):
        targets = []
    confirm = body.get("confirm") is True
    loop = asyncio.get_running_loop()

    # The GPU must be idle: deleting output/input files mid-render corrupts a job.
    if await loop.run_in_executor(None, queue_running):
        return web.json_response(
            {"ok": False, "error": "GPU is busy. Stop the current job before purging.", "busy": True},
            status=409, headers=NO_STORE)
    try:
        result = await loop.run_in_executor(None, purge, targets, confirm)
    except ValueError as error:
        return web.json_response({"ok": False, "error": str(error)}, status=400, headers=NO_STORE)
    except Exception as error:  # pragma: no cover
        logging.warning("LCIM storage purge failed: %s", type(error).__name__)
        return web.json_response({"ok": False, "error": "purge failed"},
                                 status=500, headers=NO_STORE)
    return web.json_response(result, headers=NO_STORE)


def install(journal=None, reports=None, reset_ram=None) -> None:
    global _journal, _reports, _reset_ram
    _journal = journal
    _reports = reports
    _reset_ram = reset_ram
    _schedule_startup()
    logging.info("LCIM storage inventory ready (root=%s)", REPO_ROOT)

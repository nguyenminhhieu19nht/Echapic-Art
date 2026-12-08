"""Optional local vision tools for the Echapic Art editor (v1.0.3).

These helpers run small ComfyUI graphs through the same prompt queue as a normal
render, so they share model management and never hold a second copy of a model.
Everything is local: no request leaves the machine.

Routes
------
POST /mobile/sam-mask             point-prompt segmentation with SAM 3.1
POST /mobile/background-cutout    BiRefNet foreground mask (rembg equivalent)
POST /mobile/vram/release         unload Ollama models, free ComfyUI cache
POST /mobile/maintenance/cleanup  delete old editor temp files
GET  /mobile/hardware             VRAM tier + recommended defaults
GET  /mobile/tools                availability report

The module is imported from ``__init__.py`` after the PromptServer instance is
available. Import failures are logged and the routes are skipped.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

import folder_paths
from aiohttp import web
from server import PromptServer

try:  # ComfyUI internals change between releases; fail soft if they move.
    import execution
except Exception:  # pragma: no cover
    execution = None

SAM_MODEL = "sam3.1_multiplex_fp16.safetensors"
BG_MODEL = "birefnet.safetensors"
CONTROLNET_PATCH = "qwen_image_canny_diffsynth_controlnet.safetensors"

TEMP_PREFIXES = ("editor-", "prepared-", "mask-", "references-", "clipboard-",
                 "sam-", "bgcut-", "control-", "t2i-", "tool-")
_RECORD_HEADERS = {"Cache-Control": "no-store"}


# --------------------------------------------------------------------------- #
# availability
# --------------------------------------------------------------------------- #

def _available(folder: str, name: str) -> bool:
    try:
        return name in folder_paths.get_filename_list(folder)
    except Exception:
        return False


def availability() -> dict:
    return {
        "sam": _available("diffusion_models", SAM_MODEL),
        "background_removal": _available("background_removal", BG_MODEL),
        "controlnet_patch": _available("model_patches", CONTROLNET_PATCH),
        # ComfyUI 0.45.0 QwenImageDiffsynthControlnet normalizes 4D image latents
        # with Wan21's 5D mean/std, which broadcasts the batch to 16 and crashes.
        # Keep the file detection above, but do not inject the node until fixed.
        "controlnet_ready": False,
        "sam_model": SAM_MODEL,
        "background_model": BG_MODEL,
        "controlnet_model": CONTROLNET_PATCH,
    }


def _tier(total_gb: float | None) -> dict:
    if total_gb is None:
        return {"tier": "unknown", "label": "Unknown", "resolution": 768,
                "speed": "balanced", "free_vlm": True, "suggest": ""}
    if total_gb < 7:
        return {"tier": "saver", "label": "Saver (4-6 GB)", "resolution": 768,
                "speed": "fast", "free_vlm": True,
                "suggest": "Run sequentially: release the VLM before each render, 8-step Turbo, max 768 px."}
    if total_gb < 13:
        return {"tier": "standard", "label": "Standard (8-12 GB)", "resolution": 896,
                "speed": "balanced", "free_vlm": False,
                "suggest": "Balanced 12-step Turbo, 896 px, keep the VLM loaded for review."}
    return {"tier": "high", "label": "Performance (16 GB+)", "resolution": 1024,
            "speed": "balanced", "free_vlm": False,
            "suggest": "Keep both models warm, unlock 1024 px and Base 25 steps only for final images."}


def vram_snapshot() -> dict:
    total_gb = None
    free_gb = None
    name = ""
    try:
        import torch
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            total_gb = round(props.total_memory / (1024 ** 3), 2)
            name = props.name
            free, _total = torch.cuda.mem_get_info()
            free_gb = round(free / (1024 ** 3), 2)
    except Exception:
        pass
    info = _tier(total_gb)
    info.update({"vram_total_gb": total_gb, "vram_free_gb": free_gb, "device": name})
    return info


# --------------------------------------------------------------------------- #
# graph execution through the normal queue
# --------------------------------------------------------------------------- #

async def _run_graph(graph: dict, timeout: float = 240.0, client: str = "lcim-tools") -> dict:
    if execution is None:
        raise RuntimeError("ComfyUI execution module unavailable")
    server = PromptServer.instance
    prompt_id = str(uuid.uuid4())
    valid = await execution.validate_prompt(prompt_id, graph, None)
    if not valid[0]:
        raise ValueError(f"graph rejected: {valid[1]}")
    outputs = valid[2]
    server.prompt_queue.put((0, prompt_id, graph, {"client_id": client}, outputs, {}))
    loop = asyncio.get_running_loop()
    deadline = time.monotonic() + max(5.0, timeout)
    while time.monotonic() < deadline:
        await asyncio.sleep(0.6)
        history = await loop.run_in_executor(
            None, lambda: server.prompt_queue.get_history(prompt_id=prompt_id))
        job = history.get(prompt_id)
        if not job:
            continue
        status = (job.get("status") or {}).get("status_str")
        if status == "success":
            return job
        if status == "error":
            raise RuntimeError("sampling graph failed; check the ComfyUI log")
    raise TimeoutError("tool graph timed out")


def _first_image(job: dict) -> dict:
    for node in (job.get("outputs") or {}).values():
        for image in node.get("images") or []:
            if isinstance(image, dict) and image.get("filename"):
                return image
    raise RuntimeError("graph produced no image")


def _image_size(name: str) -> tuple[int, int]:
    from PIL import Image
    root = Path(folder_paths.get_input_directory()).resolve()
    target = (root / name).resolve()
    if root not in target.parents or not target.is_file():
        raise ValueError("image not found")
    with Image.open(target) as picture:
        return picture.size


def _save_mask(job: dict, prefix: str) -> dict:
    image = _first_image(job)
    return {"filename": image["filename"], "subfolder": image.get("subfolder", ""),
            "type": image.get("type", "output"), "kind": prefix}


# --------------------------------------------------------------------------- #
# routes
# --------------------------------------------------------------------------- #

@PromptServer.instance.routes.get("/mobile/tools")
async def mobile_tools(request):
    return web.json_response({"available": True, **availability(), "hardware": vram_snapshot()},
                             headers=_RECORD_HEADERS)


@PromptServer.instance.routes.get("/mobile/hardware")
async def mobile_hardware(request):
    return web.json_response(vram_snapshot(), headers=_RECORD_HEADERS)


@PromptServer.instance.routes.post("/mobile/sam-mask")
async def mobile_sam_mask(request):
    if not availability()["sam"]:
        return web.json_response({"available": False, "error": "SAM model is not installed",
                                  "model": SAM_MODEL}, status=503, headers=_RECORD_HEADERS)
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400)
    image = str(body.get("image") or "").strip()
    if not image:
        return web.json_response({"error": "missing image"}, status=400)
    points = body.get("points") if isinstance(body.get("points"), list) else []
    negative = body.get("negative") if isinstance(body.get("negative"), list) else []
    clean = [{"x": int(p["x"]), "y": int(p["y"])} for p in points
             if isinstance(p, dict) and "x" in p and "y" in p][:16]
    clean_negative = [{"x": int(p["x"]), "y": int(p["y"])} for p in negative
                      if isinstance(p, dict) and "x" in p and "y" in p][:16]
    if not clean and not clean_negative:
        return web.json_response({"error": "missing point prompt"}, status=400)
    try:
        _image_size(image)
        graph = {
            "1": {"class_type": "UNETLoader",
                  "inputs": {"unet_name": SAM_MODEL, "weight_dtype": "default"}},
            "2": {"class_type": "LoadImage", "inputs": {"image": image}},
            "3": {"class_type": "SAM3_Detect",
                  "inputs": {"model": ["1", 0], "image": ["2", 0], "threshold": 0.5,
                             "refine_iterations": 2, "individual_masks": False,
                             "positive_coords": json.dumps(clean),
                             "negative_coords": json.dumps(clean_negative)}},
            "4": {"class_type": "MaskToImage", "inputs": {"mask": ["3", 0]}},
            "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0],
                                                         "filename_prefix": "Qwen_Image_2.1/lcim-sam"}},
        }
        job = await _run_graph(graph, timeout=180.0)
        return web.json_response({"available": True, **_save_mask(job, "sam")},
                                 headers=_RECORD_HEADERS)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400, headers=_RECORD_HEADERS)
    except Exception as error:
        logging.warning("LCIM SAM failed: %s", type(error).__name__)
        return web.json_response({"available": False, "error": str(error)}, status=502,
                                 headers=_RECORD_HEADERS)


@PromptServer.instance.routes.post("/mobile/background-cutout")
async def mobile_background_cutout(request):
    if not availability()["background_removal"]:
        return web.json_response({"available": False, "error": "background removal model is not installed",
                                  "model": BG_MODEL}, status=503, headers=_RECORD_HEADERS)
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400)
    image = str(body.get("image") or "").strip()
    if not image:
        return web.json_response({"error": "missing image"}, status=400)
    try:
        _image_size(image)
        graph = {
            "1": {"class_type": "LoadBackgroundRemovalModel",
                  "inputs": {"bg_removal_name": BG_MODEL}},
            "2": {"class_type": "LoadImage", "inputs": {"image": image}},
            "3": {"class_type": "RemoveBackground",
                  "inputs": {"bg_removal_model": ["1", 0], "image": ["2", 0]}},
            "4": {"class_type": "MaskToImage", "inputs": {"mask": ["3", 0]}},
            "5": {"class_type": "SaveImage", "inputs": {"images": ["4", 0],
                                                         "filename_prefix": "Qwen_Image_2.1/lcim-bg"}},
        }
        job = await _run_graph(graph, timeout=120.0)
        return web.json_response({"available": True, **_save_mask(job, "background")},
                                 headers=_RECORD_HEADERS)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400, headers=_RECORD_HEADERS)
    except Exception as error:
        logging.warning("LCIM background removal failed: %s", type(error).__name__)
        return web.json_response({"available": False, "error": str(error)}, status=502,
                                 headers=_RECORD_HEADERS)


def _ollama_root() -> str:
    """Ollama's native API lives on the origin, not under /v1."""
    import os
    base = os.environ.get("LCIM_VLM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")
    parts = urlsplit(base)
    return f"{parts.scheme}://{parts.netloc}"


def _get_json(url: str, timeout: float = 6.0) -> dict:
    import urllib.request
    request = urllib.request.Request(url)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8", "replace")
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}


def _post_json(url: str, payload: dict, timeout: float = 15.0) -> dict:
    import urllib.request
    request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8", "replace")
    try:
        return json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}


def release_vlm_vram() -> dict:
    """Ask Ollama to unload every resident model, then empty the ComfyUI cache."""
    root = _ollama_root()
    released = []
    errors = []
    try:
        ps = _get_json(f"{root}/api/ps", timeout=6.0)
    except Exception as error:
        ps = {}
        errors.append(f"ollama ps: {type(error).__name__}")
    models = ps.get("models") if isinstance(ps, dict) else None
    for item in models or []:
        name = item.get("name") or item.get("model")
        if not name:
            continue
        try:
            _post_json(f"{root}/api/generate", {"model": name, "keep_alive": 0}, timeout=15.0)
            released.append(name)
        except Exception as error:
            errors.append(f"{name}: {type(error).__name__}")
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
    except Exception:
        pass
    return {"released": released, "errors": errors, "ok": not errors}


@PromptServer.instance.routes.post("/mobile/vram/release")
async def mobile_vram_release(request):
    body = {}
    try:
        body = await request.json()
    except ValueError:
        pass
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, release_vlm_vram)
    if body.get("unload_comfy"):
        try:
            from comfy import model_management
            await loop.run_in_executor(None, model_management.unload_all_models)
            await loop.run_in_executor(None, model_management.soft_empty_cache)
            result["unload_comfy"] = True
        except Exception as error:
            result["unload_comfy"] = False
            result["errors"].append(f"comfy: {type(error).__name__}")
    result["hardware"] = vram_snapshot()
    return web.json_response(result, headers=_RECORD_HEADERS)


def cleanup_temp(hours: float = 24.0, input_dir: str | None = None, names=None) -> dict:
    """Delete editor temp uploads older than ``hours``. Never touches user files.

    When ``names`` is given the caller names exactly what to delete (a finished
    image's prepared/mask files, or a hard stop's whole album) and the age rule
    is skipped: by then the job has settled or been interrupted, so nothing is
    still reading the file.
    """
    cutoff = time.time() - max(0.0, hours) * 3600.0
    removed, freed = 0, 0
    allow = {str(name) for name in (names or []) if name}
    root = Path(input_dir or folder_paths.get_input_directory()).resolve()
    for entry in root.iterdir():
        if not entry.is_file():
            continue
        if not entry.name.startswith(TEMP_PREFIXES):
            continue
        if allow and entry.name not in allow:
            continue
        try:
            stat = entry.stat()
        except OSError:
            continue
        if not allow and stat.st_mtime > cutoff:
            continue
        try:
            entry.unlink()
        except OSError:
            continue
        removed += 1
        freed += stat.st_size
    return {"removed": removed, "freed_bytes": freed, "hours": hours, "directory": str(root)}


@PromptServer.instance.routes.post("/mobile/maintenance/cleanup")
async def mobile_cleanup(request):
    try:
        body = await request.json()
    except ValueError:
        body = {}
    try:
        hours = max(0.0, float(body.get("hours", 24)))
    except (TypeError, ValueError):
        hours = 24.0
    names = body.get("names") if isinstance(body.get("names"), list) else None
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, cleanup_temp, hours, None, names)
    return web.json_response(result, headers=_RECORD_HEADERS)


def install() -> None:
    """Called from __init__ so a missing optional model never breaks startup."""
    logging.info("LCIM tools ready: %s", availability())

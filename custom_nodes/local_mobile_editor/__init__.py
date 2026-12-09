import base64
import copy
import hashlib
import io as _io
from datetime import datetime, timedelta, timezone
from functools import wraps
import json
import logging
import os
import re
import threading
import time
import urllib.request
import uuid
import asyncio
from collections import OrderedDict
from pathlib import Path
from urllib.parse import urlsplit

import folder_paths
import numpy as np
import torch
from aiohttp import web
from PIL import Image
from server import PromptServer

from comfy_api.latest import ComfyExtension, io

from . import security
from comfy_execution.utils import get_executing_context
from comfy_extras.nodes_qwen import TextEncodeQwenImage21

from .records import (REPORT_CATEGORIES, REPORT_STATUSES, SEVERITIES, int_env,
                      new_record, number, open_store, public_text, utc_now)


FILES = Path(__file__).resolve().parent
NODE_ID = "LcimSmartQwenImage21"
BASE_MODEL = "qwen_image_2.1_int8_convrot.safetensors"
_FALSE_VALUES = {"0", "false", "no", "off", "none"}
_PLACEHOLDER_ITEMS = {
    "specific details that must not change",
    "specific detail that must not change",
    "specific things that must not appear",
    "specific thing that must not appear",
    "details that must not change",
    "things that must not appear",
    "none",
    "n/a",
}
_failure_logged = False
_quality_warning_logged = False
_vlm_retry_after = 0.0
_TRACE_LIMIT = 32
_TRACE_TEXT_LIMIT = 8000
_traces = OrderedDict()
_traces_lock = threading.Lock()
_CONFIG_LIMIT = 64
_CONFIG_TTL = 900.0
_configs = OrderedDict()
_configs_lock = threading.Lock()
_ANALYST_LIMIT = 64
_ANALYST_TTL = 3600.0
_analysts = OrderedDict()
_analysts_lock = threading.Lock()


def _tensor_hash(image):
    """Stable fingerprint of the source image, used to reuse its scene analysis."""
    try:
        return hashlib.sha256(image.detach().cpu().numpy().tobytes()).hexdigest()[:32]
    except Exception:
        return ""


def _analyst_get(key):
    if not key:
        return None
    with _analysts_lock:
        entry = _analysts.get(key)
        if entry is None:
            return None
        if time.monotonic() - entry[0] > _ANALYST_TTL:
            _analysts.pop(key, None)
            return None
        _analysts.move_to_end(key)
        return entry[1]


def _analyst_put(key, value):
    if not key or not isinstance(value, dict):
        return
    with _analysts_lock:
        _analysts[key] = (time.monotonic(), value)
        _analysts.move_to_end(key)
        while len(_analysts) > _ANALYST_LIMIT:
            _analysts.popitem(last=False)

_JOURNAL = open_store("LCIM_JOURNAL", "run-journal.jsonl", 4 * 1024 * 1024, 800)
_REPORTS = open_store("LCIM_REPORTS", "reports.jsonl", 1536 * 1024, 400)
_RECORD_HEADERS = {"Cache-Control": "no-store"}


VLM_ANALYST_SYSTEM = """You are the visual analyst in a multi-agent image-editing pipeline.
Inspect the input image and the user's edit request. Return only a JSON object with this shape:
{
  "style": "2d" or "realistic",
  "scene": "a short factual description of what is visible",
  "target": "the exact object or region the user wants changed, with its location",
  "attributes": ["visible attributes of the target"],
  "preserve": ["nearby and unrelated details that must not change"],
  "ambiguities": ["anything in the request that is still uncertain"],
  "risk": "the main risk of over-editing or under-editing"
}
Classify the input image as "2d" for anime, manga, illustration, lineart or other flat/cel-shaded art, and as "realistic" for photographs and photorealistic renders.
Describe only what is visible. Use an empty array when no item applies. Never repeat the schema placeholders."""

VLM_SYSTEM = """You are the planner in a multi-agent image-editing pipeline.
Use the input image, the user's exact request and any analyst notes. Return only a JSON object with this shape:
{
  "style": "2d" or "realistic",
  "intent": "one sentence describing what the user wants",
  "visual_prompt": "an internal description of the desired result; not sent to the image model",
  "editing_plan": "the concrete, localized changes to make, with every actionable visual detail",
  "preserve": ["specific details that must not change"],
  "avoid": ["specific things that must not appear"],
  "denoise": 0.85
}
The request may be written in Vietnamese. Read it correctly, keep its exact meaning, and write every JSON string value in English.
"denoise" is the recommended edit strength from 0.25 to 1.0: lower keeps the original photo, higher repaints more.
Put all actionable detail into editing_plan. The plan must make the requested change clearly visible; never say the image should stay unchanged. Prefer the smallest change that fully satisfies the request.
Keep the user's exact intent. Do not invent edits that the user did not ask for.
Do not change the scene, the ambient lighting, the body size/shape or any accessory outside the user's request. Never brighten a dark low-key scene, never shift the skin tone, and never remove or recolour garments or stockings the user did not mention.
Use an empty array when no preserve or avoid item applies. Never repeat the schema placeholders."""

VLM_REVIEW_SYSTEM = """You are the critic in a multi-agent image-editing pipeline.
Compare the draft plan with the input image, the analyst notes and the user's exact request.
Fix overreach, wrong targets, missing preserve/avoid details, hallucinated objects, vague instructions and contradictions.
Return only the corrected JSON object with the same keys: style, intent, visual_prompt, editing_plan, preserve, avoid, denoise.
The user's request may be Vietnamese; keep its exact meaning and write every JSON string value in English.
Prefer the smallest change that satisfies the request. Keep the user's exact intent. The corrected plan must still make the requested change clearly visible; never turn it into "keep unchanged".
Use an empty array when no preserve or avoid item applies. Never repeat the schema placeholders."""

VLM_TRANSLATE_SYSTEM = """You translate image-editing requests into English.
Return only the English translation of the user's request. Keep every concrete detail, object, colour and constraint.
Do not add advice, explanations, quotes or a prefix."""

VLM_TRANSLATE_REVIEW_SYSTEM = """You translate image-editing review text into Vietnamese.
Translate every string value. Keep JSON keys, category IDs (like color_mismatch), severity IDs (low/medium/high) and numbers exactly as they are.
Do not add, remove or explain anything. Return only the same JSON object with Vietnamese values."""

VLM_FORECAST_SYSTEM = """You are the preflight forecast for an image-editing app.
The user has NOT run the edit yet. Look at the image, the request and the current settings, then predict what the edit will probably look like and what could go wrong.
Return only a JSON object with this shape:
{
  "prediction": "2 to 4 sentences describing the likely result; mention what stays and what changes",
  "changes": ["short, concrete expected changes"],
  "risks": ["short, concrete risks or reasons the edit may fail"],
  "confidence": 0.0
}
Rules:
- "confidence" is a number from 0 to 1, not a percentage string.
- Be honest about uncertainty. Do not claim to see a finished image.
- If the request is vague, likely to be ignored, or likely to damage the subject, say so in risks.
- If denoise is very low without a mask, warn that the result may stay almost identical.
- If the request and settings point to very different amounts of change, explain the conflict.
- Write prediction, changes and risks in the same language as the user's request (Vietnamese for Vietnamese).
- Never repeat the schema placeholders. Return JSON only."""

CRITIC_PRESETS = {
    "balanced": "",
    "anatomy": (
        " Critic preset: inspect anatomy, hands, limbs, faces, reflections, contact points and physical plausibility. "
        "Call out any impossible geometry, floating objects, duplicated parts or broken perspective."
    ),
    "lighting": (
        " Critic preset: optimize for cinematic lighting. Check the light direction, shadows, highlights, "
        "colour temperature, contrast and atmosphere, and keep them consistent with the source."
    ),
    "strict": (
        " Critic preset: stay 100% faithful to the user's exact words. Remove every invented detail, "
        "every extra object and every stylistic addition that the user did not ask for."
    ),
    "clean": (
        " Critic preset: focus on clean removal and edges. Look for leftovers, halos, smudges, seams, "
        "repeated texture and mismatched grain around the edited area."
    ),
}

_VIETNAMESE_RE = re.compile(
    r"[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]"
)

STYLE_2D = (
    "Target style: 2D illustration or anime. Keep the existing lineart, contour placement, "
    "character identity, pose, composition and flat color regions. Match the source's stroke "
    "weight, cel shading, texture and palette. Do not make the image photorealistic; do not "
    "add 3D rendering, photographic grain, or new linework."
)
STYLE_2D_LINEART = (
    " The last reference image is a lineart image. Use it only to keep line placement, "
    "silhouettes and contour shapes; do not render it as a literal overlay."
)
STYLE_REALISTIC = (
    "Target style: photorealistic. Preserve camera angle, perspective, geometry, lighting "
    "direction, shadows, materials and every unchanged subject. Match the original grain, "
    "depth of field and color balance. Do not add illustration, anime, cartoon or painterly styling."
)


def _setting(name, default):
    value = os.environ.get(name)
    return default if value is None or not value.strip() else value.strip()


def _enabled():
    return _setting("LCIM_VLM_ENABLED", "1").lower() not in _FALSE_VALUES


def _vlm_base_url():
    return _setting("LCIM_VLM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/")


def _vlm_timeout():
    try:
        return max(1.0, float(_setting("LCIM_VLM_TIMEOUT", "45")))
    except ValueError:
        return 45.0


def _image_side_limit():
    try:
        return max(256, int(_setting("LCIM_VLM_IMAGE_SIZE", "1024")))
    except ValueError:
        return 1024


def _thinking_enabled():
    return _setting("LCIM_VLM_THINKING", "1").lower() not in _FALSE_VALUES


def _translate_enabled():
    return _setting("LCIM_TRANSLATE", "1").lower() not in _FALSE_VALUES


def _lineart_enabled():
    return _setting("LCIM_2D_LINEART", "1").lower() not in _FALSE_VALUES


def _lineart_image_limit():
    try:
        return max(1, int(_setting("LCIM_2D_LINEART_MAX_IMAGES", "6")))
    except ValueError:
        return 6


def _lineart_resolution_limit():
    try:
        return max(0, int(_setting("LCIM_2D_LINEART_MAX_RESOLUTION", "1024")))
    except ValueError:
        return 1024


def _vlm_retry_seconds():
    try:
        return max(0.0, float(_setting("LCIM_VLM_RETRY_SECONDS", "60")))
    except ValueError:
        return 60.0


def _vlm_keep_alive():
    value = os.environ.get("LCIM_VLM_KEEP_ALIVE")
    if value is None:
        return "0s"
    value = value.strip()
    return "" if value.lower() in {"off", "false", "no"} else value


def _request_json(url, payload=None, timeout=10.0):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    api_key = _setting("LCIM_VLM_API_KEY", "")
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    request = urllib.request.Request(url, data=body, headers=headers)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=timeout) as response:
        # Registered while open so a hard stop can close the socket Ollama is
        # streaming over; without that the VLM call keeps the GPU busy.
        from . import batch as _batch
        _batch.track_socket(response)
        try:
            raw = response.read().decode("utf-8")
        finally:
            _batch.drop_socket(response)
        return json.loads(raw)


def _model_rank(name):
    lower = name.lower()
    if "qwen" in lower and "vl" in lower:
        return 0
    if "vl" in lower:
        return 1
    if any(word in lower for word in ("vision", "llava", "minicpm", "gemma3")):
        return 2
    if any(word in lower for word in ("embed", "bge", "nomic", "rerank")):
        return 99
    return 10


def _discover_model(base_url, timeout):
    parts = urlsplit(base_url)
    tags_url = f"{parts.scheme}://{parts.netloc}/api/tags"
    models_url = f"{base_url}/models"
    for url in (tags_url, models_url):
        try:
            data = _request_json(url, timeout=min(timeout, 5.0))
        except (OSError, ValueError, KeyError):
            continue
        if isinstance(data, dict) and isinstance(data.get("models"), list):
            names = [item.get("name") or item.get("model") for item in data["models"] if isinstance(item, dict)]
        elif isinstance(data, dict) and isinstance(data.get("data"), list):
            names = [item.get("id") for item in data["data"] if isinstance(item, dict)]
        else:
            names = []
        names = [name for name in names if isinstance(name, str) and name]
        if names:
            return sorted(names, key=_model_rank)[0]
    return ""


def _chat_url(base_url):
    if base_url.endswith("/chat/completions"):
        return base_url
    return f"{base_url}/chat/completions"


def _first_image(images):
    for name in sorted(images, key=_image_index):
        image = images[name]
        if image is not None:
            return image
    return None


def _image_index(name):
    try:
        return int(name.rsplit("_", 1)[-1])
    except (AttributeError, ValueError):
        return 999


def _image_array(image):
    frame = image[:1].detach().float().cpu().clamp(0, 1)[0].numpy()
    if frame.ndim == 2:
        frame = np.repeat(frame[:, :, None], 3, axis=2)
    if frame.shape[-1] == 1:
        frame = np.repeat(frame, 3, axis=2)
    if frame.shape[-1] == 4:
        alpha = frame[:, :, 3:4]
        frame = frame[:, :, :3] * alpha + (1.0 - alpha)
    return (frame[:, :, :3] * 255.0).round().astype(np.uint8)


def _image_data_url(image):
    picture = Image.fromarray(_image_array(image), mode="RGB")
    limit = _image_side_limit()
    if max(picture.size) > limit:
        picture.thumbnail((limit, limit), Image.Resampling.LANCZOS)
    buffer = _io.BytesIO()
    picture.save(buffer, format="JPEG", quality=88, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _lineart_image(image):
    gray = _image_array(image).astype(np.float32) @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = gray[:, 2:] - gray[:, :-2]
    gy[1:-1, :] = gray[2:, :] - gray[:-2, :]
    magnitude = np.sqrt(gx * gx + gy * gy)
    scale = max(float(np.percentile(magnitude, 95.0)), 1.0)
    lines = 1.0 - np.clip(magnitude / scale, 0.0, 1.0) ** 0.65
    rgb = np.repeat(lines[:, :, None], 3, axis=2)
    return torch.from_numpy(rgb.astype(np.float32)).unsqueeze(0)


def _clean_text(value, limit):
    if isinstance(value, list):
        value = " ".join(item for item in value if isinstance(item, str))
    if not isinstance(value, str):
        return ""
    value = " ".join(value.split())
    return value[:limit]


def _clean_list(value, limit=12):
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        text = _clean_text(item, 180)
        if not text or text.casefold().rstrip(".") in _PLACEHOLDER_ITEMS or text in result:
            continue
        result.append(text)
        if len(result) >= limit:
            break
    return result


def _style_name(value):
    text = str(value or "").strip().lower()
    if any(word in text for word in ("2d", "anime", "manga", "illustration", "lineart", "line art", "cartoon", "comic", "cel")):
        return "2d"
    return "realistic"


def _json_object(text):
    if not isinstance(text, str):
        return None
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _parse_plan(text):
    data = _json_object(text)
    if data is None:
        return None
    visual_prompt = _clean_text(data.get("visual_prompt"), 1800)
    editing_plan = _clean_text(data.get("editing_plan"), 900)
    if not visual_prompt and not editing_plan:
        return None
    return {
        "style": _style_name(data.get("style")),
        "intent": _clean_text(data.get("intent"), 400),
        "visual_prompt": visual_prompt,
        "editing_plan": editing_plan,
        "preserve": _clean_list(data.get("preserve")),
        "avoid": _clean_list(data.get("avoid")),
        "denoise": _clean_denoise(data.get("denoise")),
    }


def _clean_denoise(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return round(min(1.0, max(0.25, number)), 2) if number == number else None


def _parse_analyst(text):
    data = _json_object(text)
    if data is None:
        return None
    notes = {
        "style": _style_name(data.get("style")),
        "scene": _clean_text(data.get("scene"), 500),
        "target": _clean_text(data.get("target"), 300),
        "attributes": _clean_list(data.get("attributes"), 8),
        "preserve": _clean_list(data.get("preserve")),
        "ambiguities": _clean_list(data.get("ambiguities"), 6),
        "risk": _clean_text(data.get("risk"), 300),
    }
    return notes if notes["scene"] or notes["target"] else None


def _chat_message(base_url, model, system_prompt, user_text, image_url, timeout, keep_alive):
    urls = [image_url] if isinstance(image_url, str) else image_url
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": [
            {"type": "text", "text": user_text},
            *({"type": "image_url", "image_url": {"url": url}} for url in urls),
        ]},
    ]
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 1200,
        "stream": False,
    }
    if keep_alive:
        payload["keep_alive"] = keep_alive
    data = _request_json(_chat_url(base_url), payload, timeout=timeout)
    message = data["choices"][0]["message"]
    content = message.get("content")
    if isinstance(content, list):
        content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    reasoning = (message.get("reasoning_content") or message.get("reasoning")
                 or message.get("thinking") or "")
    if isinstance(reasoning, list):
        reasoning = " ".join(part.get("text", "") for part in reasoning if isinstance(part, dict))
    return {
        "content": content if isinstance(content, str) else "",
        "reasoning": reasoning if isinstance(reasoning, str) else "",
        "model": data.get("model") or model,
    }


def _request_plan(base_url, model, system_prompt, user_text, image_url, timeout, keep_alive):
    reply = _chat_message(base_url, model, system_prompt, user_text, image_url, timeout, keep_alive)
    return _parse_plan(reply["content"]), reply


def _request_analyst(base_url, model, user_text, image_url, timeout, keep_alive):
    reply = _chat_message(base_url, model, VLM_ANALYST_SYSTEM, user_text, image_url, timeout, keep_alive)
    return _parse_analyst(reply["content"]), reply


def _parse_forecast(text):
    data = _json_object(text)
    if data is None:
        prediction = _clean_text(text, 900)
        return {"prediction": prediction, "changes": [], "risks": [], "confidence": None}
    try:
        confidence = float(data.get("confidence"))
        confidence = round(min(1.0, max(0.0, confidence)), 2)
    except (TypeError, ValueError):
        confidence = None
    return {
        "prediction": _clean_text(data.get("prediction"), 900) or (_clean_list(data.get("changes"), 1) or [""])[0],
        "changes": _clean_list(data.get("changes"), 6),
        "risks": _clean_list(data.get("risks"), 6),
        "confidence": confidence,
    }


def _forecast_vlm(image, prompt, options, technical):
    base_url = _vlm_base_url()
    timeout = min(_vlm_timeout(), 30.0)
    model = _setting("LCIM_VLM_MODEL", "") or _discover_model(base_url, timeout)
    if not model:
        raise RuntimeError("no vision model configured or discovered")
    hint = _context_hint(options)
    technical_lines = []
    for label, key in (("Denoise", "denoise"), ("Speed", "speed"), ("Resolution", "resolution"),
                       ("Mask", "mask"), ("Outpaint", "outpaint"), ("Protect", "protect")):
        value = technical.get(key)
        if value is not None and value != "":
            technical_lines.append(f"- {label}: {value}")
    user_text = f"User edit request:\n{prompt}"
    if hint:
        user_text += f"\n\nEditing context:\n{hint}"
    if technical_lines:
        user_text += "\n\nCurrent settings:\n" + "\n".join(technical_lines)
    user_text += "\n\nWrite prediction, changes and risks in " + (
        "Vietnamese" if _needs_translation(prompt) else "English") + "."
    keep_alive = _setting("LCIM_FORECAST_KEEP_ALIVE", "30s")
    started = time.monotonic()
    reply = _chat_message(base_url, model, VLM_FORECAST_SYSTEM, user_text, _image_data_url(image),
                          timeout, keep_alive)
    result = _parse_forecast(reply["content"])
    result["model"] = reply.get("model") or model
    result["duration_ms"] = int((time.monotonic() - started) * 1000)
    return result


def _trace_text(value, limit):
    if not isinstance(value, str):
        return ""
    return value.strip()[:limit]


def _trace_prompt_id():
    context = get_executing_context()
    return context.prompt_id if context else ""


def _trace_store(trace):
    prompt_id = trace.get("prompt_id")
    if not prompt_id:
        return
    snapshot = copy.deepcopy(trace)
    for role in snapshot.get("roles", []):
        role.pop("started_at", None)
    with _traces_lock:
        _traces[prompt_id] = snapshot
        _traces.move_to_end(prompt_id)
        while len(_traces) > _TRACE_LIMIT:
            _traces.popitem(last=False)
    _journal_trace(snapshot)


def _trace_snapshot(prompt_id):
    with _traces_lock:
        trace = _traces.get(prompt_id)
        return copy.deepcopy(trace) if trace is not None else None


def _chat_text(base_url, model, system_prompt, user_text, timeout, keep_alive):
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_text},
        ],
        "temperature": 0.1,
        "max_tokens": 900,
        "stream": False,
    }
    if keep_alive:
        payload["keep_alive"] = keep_alive
    data = _request_json(_chat_url(base_url), payload, timeout=timeout)
    content = data["choices"][0]["message"].get("content")
    if isinstance(content, list):
        content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    return content if isinstance(content, str) else ""


def _needs_translation(text):
    return bool(_VIETNAMESE_RE.search(text or ""))


def _translate_request(base_url, model, prompt, timeout, keep_alive):
    translated = _chat_text(base_url, model, VLM_TRANSLATE_SYSTEM, prompt, timeout, keep_alive)
    return _clean_text(translated, 1800)


def _new_trace(prompt_id, request):
    return {
        "prompt_id": prompt_id,
        "status": "running",
        "request": request,
        "source_prompt": request,
        "prompt_used": request,
        "translated": False,
        "preset": "balanced",
        "model": "",
        "thinking": _thinking_enabled(),
        "started": time.time(),
        "duration_ms": 0,
        "style": "",
        "denoise": None,
        "lineart": False,
        "roles": [],
        "final_prompt": "",
        "error": "",
    }


def _role_start(trace, role, system_prompt, user_text):
    entry = {
        "role": role,
        "status": "running",
        "system": system_prompt,
        "input": _trace_text(user_text, _TRACE_TEXT_LIMIT),
        "output": "",
        "reasoning": "",
        "parsed": None,
        "ms": 0,
        "started_at": time.monotonic(),
    }
    trace["roles"].append(entry)
    _trace_store(trace)
    return entry


def _role_done(trace, entry, reply, parsed):
    entry["status"] = "done"
    entry["output"] = _trace_text(reply.get("content"), _TRACE_TEXT_LIMIT)
    entry["reasoning"] = _trace_text(reply.get("reasoning"), _TRACE_TEXT_LIMIT)
    entry["parsed"] = parsed
    entry["ms"] = max(0, int((time.monotonic() - entry.pop("started_at")) * 1000))
    _trace_store(trace)


def _role_fail(trace, entry, error):
    entry["status"] = "error"
    entry["error"] = _trace_text(str(error), 400)
    entry["ms"] = max(0, int((time.monotonic() - entry.pop("started_at")) * 1000))
    _trace_store(trace)


def _context_hint(options):
    mode = str(options.get("mode") or "").lower()
    hints = {
        "inpaint": ("The user painted a mask. Only the masked region may change; every pixel outside the mask must stay identical. "
                    "Study the pixels immediately around the mask boundary (skin/background material, light direction, shadows and grain) "
                    "and force the new drawing to continue them seamlessly across the seam."),
        "protect": "The user marked a protected region. That region must stay identical; edit only the rest of the image.",
        "outpaint": "The canvas was extended. Fill only the newly added border area, continue the existing scene, and match its light, perspective and grain.",
    }
    hint = hints.get(mode, "")
    if options.get("painted"):
        hint += (" The supplied image highlights the user's painted area in translucent red/orange. The strokes are approximate, "
                 "not a precise object mask: identify the real object, clothing, background or frame underneath the tinted area, "
                 "treat that object as the intended target, trim any pigment that slipped onto neighbouring objects, and fill up to "
                 "the natural boundary if the paint stopped short.")
    background = _clean_text(options.get("background"), 400)
    if background:
        hint += f" Replace the background with: {background}. Keep the subject, its edges and its lighting natural."
    if options.get("structure"):
        hint += " Keep the subject's pose, silhouette and layout locked to the source."
    if options.get("subject"):
        hint += " Preserve the subject's face, identity, product label, logo and fine details."
    if options.get("line_guide"):
        hint += (" Draw a structural line blueprint first: reason about the anatomy proportions, contour lines, garment seams "
                 "and object outlines before rendering, and keep those structural lines locked to the source reference.")
    if options.get("light_lock"):
        hint += (" This scene is low-key / dark. Preserve the dark low-key ambient lighting; do NOT brighten the scene or turn "
                 "a dark room into daylight. Keep the original exposure, shadows and colour temperature.")
    if options.get("skin_lock"):
        hint += (" Keep the exact original skin tone; no pink, yellow or tan shift. Match the CIELAB skin colour of the source.")
    if options.get("garment_lock"):
        hint += (" Preserve stockings, hosiery and all unmentioned garments and accessories intact; do not restyle, remove or "
                 "recolour any clothing the user did not ask to change.")
    return hint.strip()


def _rgb_to_lab(r, g, b):
    def lin(v):
        v = v / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    R, G, B = lin(r), lin(g), lin(b)
    x = (R * 0.4124 + G * 0.3576 + B * 0.1805) / 0.95047
    y = (R * 0.2126 + G * 0.7152 + B * 0.0722)
    z = (R * 0.0193 + G * 0.1192 + B * 0.9505) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)
    x, y, z = f(x), f(y), f(z)
    return [116 * y - 16, 500 * (x - y), 200 * (y - z)]


def _scene_analysis(image):
    """Mean luminance (Rec.709) and crude skin-tone (CIELAB) of the source image.

    Used to auto-lock a dark low-key scene and the original skin tone before the
    VLM plans the edit, so a local change cannot brighten the room or shift skin.
    """
    try:
        frame = _image_array(image).astype(np.float32)
    except Exception:
        return {"dark": False, "mean_luma": None, "skin": None}
    r, g, b = frame[:, :, 0], frame[:, :, 1], frame[:, :, 2]
    luma = 0.2126 * r + 0.7152 * g + 0.0722 * b
    mean = float(luma.mean()) / 255.0
    dark = mean < 0.28
    skin = None
    try:
        cb = 128 - 0.168736 * r - 0.331264 * g + 0.5 * b
        cr = 128 + 0.5 * r - 0.418688 * g - 0.081312 * b
        mask = ((r > 95) & (g > 40) & (b > 20) & (r > g) & (r > b)
                & (np.abs(r - g) > 15) & (cb > 77) & (cb < 127) & (cr > 133) & (cr < 173))
        total = frame.shape[0] * frame.shape[1]
        if int(mask.sum()) > max(64, total * 0.01):
            lab = _rgb_to_lab(float(r[mask].mean()), float(g[mask].mean()), float(b[mask].mean()))
            skin = [round(lab[0], 1), round(lab[1], 1), round(lab[2], 1)]
    except Exception:
        skin = None
    return {"dark": bool(dark), "mean_luma": round(mean, 3), "skin": skin}


def _ask_vlm(image, prompt, timeout, prompt_id, options=None):
    options = options or {}
    # Auto-lock a dark low-key scene and the exact skin tone unless the client
    # explicitly disables it. A local edit must not brighten the room or shift skin.
    scene = _scene_analysis(image)
    if scene.get("dark") and not (options.get("light_lock") is False):
        options["light_lock"] = True
    if scene.get("skin") and not (options.get("skin_lock") is False):
        options["skin_lock"] = True
    if options.get("garment_lock") is None and not (options.get("garment_lock") is False):
        options["garment_lock"] = True
    trace = _new_trace(prompt_id, prompt)
    trace["scene_analysis"] = scene
    preset = str(options.get("preset") or "balanced").lower()
    trace["preset"] = preset if preset in CRITIC_PRESETS else "balanced"
    trace["thinking"] = bool(options.get("thinking", _thinking_enabled()))
    started = time.monotonic()
    try:
        base_url = _vlm_base_url()
        model = _setting("LCIM_VLM_MODEL", "") or _discover_model(base_url, timeout)
        if not model:
            raise RuntimeError("no vision model configured or discovered")
        trace["model"] = model
        _trace_store(trace)
        image_url = _image_data_url(image)
        keep_alive = _vlm_keep_alive()
        thinking = trace["thinking"]
        working_keep_alive = "5m" if thinking and keep_alive == "0s" else keep_alive
        working_prompt = prompt
        if _translate_enabled() and _needs_translation(prompt):
            try:
                translated = _translate_request(base_url, model, prompt, timeout, working_keep_alive)
            except Exception as error:
                _role_fail(trace, _role_start(trace, "translator", VLM_TRANSLATE_SYSTEM, prompt), error)
            else:
                entry = _role_start(trace, "translator", VLM_TRANSLATE_SYSTEM, prompt)
                _role_done(trace, entry, {"content": translated, "reasoning": ""}, None)
                if translated:
                    working_prompt = translated
                    trace["translated"] = True
        trace["prompt_used"] = working_prompt
        _trace_store(trace)
        hint = _context_hint(options)
        analyst = None
        if thinking:
            # The analyst only reads the source image. Cache it by image hash so
            # editing a few words in the prompt does not re-run the image pass.
            analyst_key = _tensor_hash(image) + ":" + (hint or "")[:240]
            analyst = _analyst_get(analyst_key)
            if analyst is not None:
                entry = _role_start(trace, "analyst", VLM_ANALYST_SYSTEM, "cached scene analysis")
                _role_done(trace, entry, {"content": json.dumps(analyst, ensure_ascii=False),
                                          "reasoning": ""}, analyst)
                trace["analyst_cached"] = True
            else:
                analyst_text = f"User edit request:\n{working_prompt}"
                if hint:
                    analyst_text += f"\n\nEditing context:\n{hint}"
                entry = _role_start(trace, "analyst", VLM_ANALYST_SYSTEM, analyst_text)
                try:
                    analyst, reply = _request_analyst(base_url, model, analyst_text, image_url, timeout, working_keep_alive)
                except Exception as error:
                    _role_fail(trace, entry, error)
                else:
                    _role_done(trace, entry, reply, analyst)
                    _analyst_put(analyst_key, analyst)
        planner_text = f"User edit request:\n{working_prompt}"
        if hint:
            planner_text += f"\n\nEditing context:\n{hint}"
        if analyst:
            planner_text += "\n\nAnalyst notes:\n" + json.dumps(analyst, ensure_ascii=False)
        entry = _role_start(trace, "planner", VLM_SYSTEM, planner_text)
        try:
            plan, reply = _request_plan(base_url, model, VLM_SYSTEM, planner_text, image_url, timeout, working_keep_alive)
        except Exception as error:
            _role_fail(trace, entry, error)
            raise
        if plan is None:
            _role_fail(trace, entry, "VLM response was not a usable JSON plan")
            raise RuntimeError("VLM response was not a usable JSON plan")
        _role_done(trace, entry, reply, plan)
        if thinking:
            review_text = planner_text + "\n\nDraft plan:\n" + json.dumps(plan, ensure_ascii=False)
            review_system = VLM_REVIEW_SYSTEM + CRITIC_PRESETS.get(trace["preset"], "")
            entry = _role_start(trace, "critic", review_system, review_text)
            try:
                reviewed, reply = _request_plan(base_url, model, review_system, review_text, image_url, timeout, keep_alive)
            except Exception as error:
                _role_fail(trace, entry, error)
                reviewed = None
            else:
                if reviewed is None:
                    _role_fail(trace, entry, "VLM response was not a usable JSON plan")
                else:
                    _role_done(trace, entry, reply, reviewed)
            if reviewed is not None:
                plan = reviewed
        plan["analyst"] = analyst
        plan["source_prompt"] = prompt
        plan["prompt_used"] = working_prompt
        trace["style"] = plan["style"]
        trace["denoise"] = plan.get("denoise")
        trace["status"] = "done"
        trace["duration_ms"] = int((time.monotonic() - started) * 1000)
        _trace_store(trace)
        return plan, trace
    except Exception as error:
        trace["status"] = "error"
        trace["error"] = _trace_text(str(error), 400)
        trace["duration_ms"] = int((time.monotonic() - started) * 1000)
        _trace_store(trace)
        raise


def _module_rules(options):
    """Return (positive_rules, negative_rules) from the module library the user selected.

    Modules live in data/knowledge-library.json; unknown ids are ignored so a
    stale id never breaks a render.
    """
    ids = options.get("modules") if isinstance(options, dict) else None
    if not isinstance(ids, list) or not ids:
        return [], []
    positive, negative = [], []
    try:
        from . import knowledge
        for module in knowledge.modules_by_ids(ids):
            for rule in module.get("positive_rules") or []:
                if isinstance(rule, str) and rule and rule not in positive:
                    positive.append(rule)
            for rule in module.get("negative_rules") or []:
                if isinstance(rule, str) and rule and rule not in negative:
                    negative.append(rule)
    except Exception:
        return [], []
    return positive[:24], negative[:24]


def _compose_prompt(prompt, plan, lineart_added, options=None):
    options = options or {}
    analyst = plan.get("analyst") or {}
    sections = [f"Edit <image1>: {prompt.strip()}"]
    plan_text = plan["editing_plan"] or plan["visual_prompt"]
    if plan_text:
        sections.append(f"Apply: {plan_text}")
    if analyst.get("target"):
        sections.append(f"Target: {analyst['target']}")
    preserve = []
    for item in [*analyst.get("preserve", []), *plan.get("preserve", [])]:
        if item not in preserve:
            preserve.append(item)
    mode = str(options.get("mode") or "").lower()
    if mode == "inpaint":
        preserve.append("every pixel outside the painted mask")
    elif mode == "protect":
        preserve.append("every pixel inside the protected region")
    if options.get("painted"):
        if mode == "protect":
            sections.append("Treat the tinted region as protected: edit around it and stop at its natural object boundary.")
        else:
            sections.append("Treat the tinted region as the intended target: snap the edit to the natural object boundary, "
                            "trim paint that spilled onto neighbouring objects, fill missed edges, and never leave the brush outline as a hard seam.")
    if options.get("structure"):
        preserve.append("the subject's pose, silhouette, camera angle and layout")
    if options.get("subject"):
        preserve.append("the subject's face, identity, product label, logo and fine details")
    if options.get("light_lock"):
        preserve.append("the original dark low-key ambient lighting")
        sections.append("Preserve dark low-key ambient lighting: do NOT brighten the scene or turn a dark room into daylight.")
    if options.get("skin_lock"):
        preserve.append("the exact original skin tone")
        sections.append("Keep the exact original skin tone with no pink, yellow or tan shift.")
    if options.get("garment_lock"):
        preserve.append("stockings, hosiery and every unmentioned garment and accessory")
        sections.append("Preserve stockings/hosiery and all unmentioned garments intact.")
    if options.get("line_guide"):
        sections.append("Follow a structural line blueprint: keep anatomical proportions and contour lines, garment seams and object outlines locked to <image1>.")
    module_positive, module_negative = _module_rules(options)
    for rule in module_positive:
        sections.append(rule)
    if module_negative:
        sections.append("Do not introduce: " + "; ".join(module_negative) + ".")
    if preserve:
        sections.append("Preserve exactly: " + "; ".join(preserve) + ". Still apply the requested change clearly.")
    if options.get("color_lock", True):
        # The user did not ask for a colour or lighting change: keep the palette stable
        # so a local edit cannot drift the whole frame (VAE round-trip + global attention).
        sections.append("Preserve the exact original colour palette, white balance, saturation and "
                        "lighting tone of <image1>; blend the edited area into it without any global colour shift.")
    if plan.get("avoid"):
        sections.append("Do not introduce: " + "; ".join(plan["avoid"]) + ".")
    if plan["style"] == "2d":
        sections.append(STYLE_2D + (STYLE_2D_LINEART if lineart_added else ""))
    else:
        sections.append(STYLE_REALISTIC)
    sections.append("Keep every other detail consistent with <image1>, but the requested change above must be clearly visible.")
    sections.append("Do not return the source image unchanged.")
    return "\n\n".join(sections)


def _next_image_name(images):
    indexes = [index for index in (_image_index(name) for name in images) if index != 999]
    return f"image_{(max(indexes) + 1) if indexes else 1}"


def _can_add_lineart(images, resolution):
    present = sum(1 for image in images.values() if image is not None)
    limit = _lineart_resolution_limit()
    return present < _lineart_image_limit() and (limit == 0 or 0 < resolution <= limit)


def _log_failure(error):
    global _failure_logged
    if not _failure_logged:
        _failure_logged = True
        logging.warning("LCIM VLM unavailable; using the original prompt pipeline: %s", error)


def _base_available():
    return BASE_MODEL in folder_paths.get_filename_list("diffusion_models")


def _profile_requested(json_data):
    override = _setting("LCIM_EDIT_PROFILE", "auto").lower()
    if override in {"base", "quality", "high", "true", "1", "max"}:
        return "max"
    if override in {"turbo", "fast", "false", "0"}:
        return "fast"
    if override in {"balanced", "turbo12"}:
        return "balanced"
    extra = json_data.get("extra_data") if isinstance(json_data, dict) else None
    value = str(extra.get("lcim_profile") if isinstance(extra, dict) else "").lower()
    if value in {"base", "quality", "high", "true", "1", "max"}:
        return "max"
    if value in {"fast", "turbo", "false", "0"}:
        return "fast"
    return "balanced"


def _linked_node(graph, link):
    if not isinstance(link, list) or len(link) != 2:
        return None
    return graph.get(str(link[0]))


def _apply_quality_profile(graph, json_data):
    global _quality_warning_logged
    profile = _profile_requested(json_data)
    if profile == "fast":
        return
    if profile == "max" and not _base_available():
        if not _quality_warning_logged:
            _quality_warning_logged = True
            logging.warning("LCIM maximum profile requested, but %s is not installed; using the Turbo model.", BASE_MODEL)
        profile = "balanced"
    steps = 25 if profile == "max" else 12
    if profile == "max":
        for node in graph.values():
            if isinstance(node, dict) and node.get("class_type") == "UNETLoader":
                inputs = node.get("inputs")
                if isinstance(inputs, dict):
                    inputs["unet_name"] = BASE_MODEL
    for node in graph.values():
        if isinstance(node, dict) and node.get("class_type") == "KSampler":
            inputs = node.get("inputs")
            if isinstance(inputs, dict):
                inputs["steps"] = steps
    targets = []
    for node_id, node in graph.items():
        if not isinstance(node, dict) or node.get("class_type") != "SamplerCustomAdvanced":
            continue
        inputs = node.get("inputs") or {}
        guider = _linked_node(graph, inputs.get("guider"))
        if not isinstance(guider, dict) or guider.get("class_type") != "CFGGuider":
            continue
        guider_inputs = guider.get("inputs") or {}
        required = [guider_inputs.get("model"), guider_inputs.get("positive"), guider_inputs.get("negative"), inputs.get("latent_image")]
        if any(not isinstance(item, list) or len(item) != 2 for item in required):
            continue
        targets.append((node_id, inputs, guider_inputs))
    for node_id, sampler_inputs, guider_inputs in targets:
        noise = _linked_node(graph, sampler_inputs.get("noise"))
        seed = noise.get("inputs", {}).get("noise_seed", 0) if isinstance(noise, dict) else 0
        try:
            seed = int(seed)
        except (TypeError, ValueError):
            seed = 0
        graph[node_id] = {"class_type": "KSampler", "inputs": {
            "model": guider_inputs["model"],
            "positive": guider_inputs["positive"],
            "negative": guider_inputs["negative"],
            "latent_image": sampler_inputs["latent_image"],
            "seed": seed,
            "steps": steps,
            "cfg": 1.0,
            "sampler_name": "euler",
            "scheduler": "simple",
            "denoise": 1.0,
        }}


class LcimSmartQwenImage21(TextEncodeQwenImage21):
    @classmethod
    def define_schema(cls):
        base = TextEncodeQwenImage21.define_schema()
        return io.Schema(
            node_id=NODE_ID,
            display_name="Echapic Art — Text Encode Qwen Image 2.1 (VLM routed)",
            category="model/conditioning/qwen image",
            inputs=base.inputs,
            outputs=base.outputs,
            description=(
                "Adds an optional local VLM analysis before Qwen Image 2.1 editing. "
                "2D results keep the original lineart by adding a lineart reference; "
                "photorealistic results use the unchanged pipeline."
            ),
            search_aliases=["qwen image vlm", "2d lineart edit"],
        )

    @classmethod
    def execute(cls, clip, prompt, negative_prompt, vae=None, resolution=1024, images=None):
        global _vlm_retry_after
        images = dict(images or {})
        first = _first_image(images)
        prompt_id = _trace_prompt_id()
        config = _take_config(prompt_id)
        options = config.get("options") if config else None
        prebuilt = config.get("plan") if config else None
        if prebuilt is not None:
            if config.get("prompt"):
                prompt = config["prompt"]
            plan = prebuilt
            lineart_added = False
            if plan.get("style") == "2d" and first is not None and _lineart_enabled() and _can_add_lineart(images, resolution):
                images[_next_image_name(images)] = _lineart_image(first)
                lineart_added = True
            trace = _trace_snapshot(prompt_id) or _new_trace(prompt_id, prompt)
            prompt = _compose_prompt(plan.get("prompt_used") or prompt, plan, lineart_added, options)
            trace["final_prompt"] = prompt
            trace["lineart"] = lineart_added
            trace["status"] = "done"
            trace["denoise"] = plan.get("denoise")
            _trace_store(trace)
        elif _enabled() and first is not None and time.monotonic() >= _vlm_retry_after:
            try:
                plan, trace = _ask_vlm(first, prompt, _vlm_timeout(), prompt_id, options)
            except Exception as error:
                _vlm_retry_after = time.monotonic() + _vlm_retry_seconds()
                _log_failure(error)
            else:
                _vlm_retry_after = 0.0
                lineart_added = False
                if plan["style"] == "2d" and _lineart_enabled() and _can_add_lineart(images, resolution):
                    images[_next_image_name(images)] = _lineart_image(first)
                    lineart_added = True
                prompt = _compose_prompt(plan.get("prompt_used") or prompt, plan, lineart_added, options)
                trace["final_prompt"] = prompt
                trace["lineart"] = lineart_added
                trace["denoise"] = plan.get("denoise")
                _trace_store(trace)
        _journal_final_prompt(prompt_id, prompt)
        return super().execute(clip, prompt, negative_prompt, vae, resolution, images)


class LcimEmptyQwenLatent(io.ComfyNode):
    """Blank latent for Qwen Image 2.1 text-to-image at any aspect ratio.

    TextEncodeQwenImage21 derives its latent size from the first reference
    image, so a text-only edit needs this small node. Qwen 2.1 latents use 64
    channels at 1/16 scale.
    """

    @classmethod
    def define_schema(cls):
        return io.Schema(
            node_id="LcimEmptyQwenLatent",
            display_name="Empty Qwen Image Latent",
            category="latent",
            description="Blank latent for Qwen Image 2.1 text-to-image, any aspect ratio.",
            inputs=[
                io.Int.Input("width", default=768, min=64, max=16384, step=16),
                io.Int.Input("height", default=768, min=64, max=16384, step=16),
                io.Int.Input("batch_size", default=1, min=1, max=64),
            ],
            outputs=[io.Latent.Output(display_name="latent")],
        )

    @classmethod
    def execute(cls, width, height, batch_size=1) -> io.NodeOutput:
        import comfy.model_management
        latent = torch.zeros([max(1, batch_size), 64, max(1, height // 16), max(1, width // 16)],
                             device=comfy.model_management.intermediate_device())
        return io.NodeOutput({"samples": latent})


def _clean_options(value):
    if not isinstance(value, dict):
        return {}
    options = {}
    preset = str(value.get("preset") or "balanced").lower()
    options["preset"] = preset if preset in CRITIC_PRESETS else "balanced"
    for key in ("mode", "background"):
        text = _clean_text(value.get(key), 400)
        if text:
            options[key] = text
    for key in ("thinking", "structure", "subject", "translate", "painted",
                "color_lock", "no_prompt_log", "controlnet", "line_guide",
                "light_lock", "skin_lock", "garment_lock"):
        if isinstance(value.get(key), bool):
            options[key] = value[key]
    modules = value.get("modules")
    if isinstance(modules, list):
        cleaned = [m for m in (_clean_text(item, 60) for item in modules[:12]) if m]
        if cleaned:
            options["modules"] = cleaned
    try:
        strength = float(value.get("structure_strength"))
        options["structure_strength"] = max(0.05, min(1.5, strength))
    except (TypeError, ValueError):
        pass
    return options


def _store_config(prompt_id, config):
    if not prompt_id:
        return
    with _configs_lock:
        _configs[prompt_id] = (time.monotonic(), config)
        while len(_configs) > _CONFIG_LIMIT:
            _configs.popitem(last=False)


def _take_config(prompt_id):
    if not prompt_id:
        return None
    with _configs_lock:
        entry = _configs.pop(prompt_id, None)
    if entry is None:
        return None
    stored_at, config = entry
    return config if time.monotonic() - stored_at < _CONFIG_TTL else None


def _upgrade_prompt(json_data):
    if not isinstance(json_data, dict):
        return json_data
    graph = json_data.get("prompt")
    if not isinstance(graph, dict):
        return json_data
    extra = json_data.get("extra_data")
    extra = extra if isinstance(extra, dict) else {}
    options = _clean_options(extra.get("lcim") if isinstance(extra.get("lcim"), dict) else {})
    plan = extra.get("lcim_plan")
    plan = plan if isinstance(plan, dict) and (plan.get("editing_plan") or plan.get("visual_prompt")) else None
    trace_source = _clean_text(extra.get("lcim_trace_source"), 80)
    prompt_override = _clean_text(extra.get("lcim_prompt"), 2000)
    skip_vlm = extra.get("lcim_skip_vlm") is True
    if plan is not None:
        plan.pop("analyst", None)
        analyst = extra.get("lcim_analyst")
        if isinstance(analyst, dict):
            plan["analyst"] = analyst
    config = None
    if plan is not None or options:
        config = {"options": options, "plan": plan, "prompt": prompt_override, "trace_source": trace_source}
    prompt_id = _clean_text(json_data.get("prompt_id"), 80)
    if config is not None:
        _store_config(prompt_id, config)
    journal_meta = extra.get("lcim")
    journal_meta = journal_meta if isinstance(journal_meta, dict) else {}
    if _journal_enabled():
        for node in graph.values():
            if isinstance(node, dict) and node.get("class_type") in ("TextEncodeQwenImage21", NODE_ID):
                inputs = node.get("inputs")
                if isinstance(inputs, dict):
                    extra["_lcim_original_prompt"] = public_text(journal_meta.get("user_prompt") or inputs.get("prompt"), 4000)
                    json_data["extra_data"] = extra
                break
    if prompt_id and trace_source and trace_source != prompt_id:
        source = _trace_snapshot(trace_source)
        if source is not None:
            source["prompt_id"] = prompt_id
            with _traces_lock:
                _traces[prompt_id] = source
                _traces.move_to_end(prompt_id)
                while len(_traces) > _TRACE_LIMIT:
                    _traces.popitem(last=False)
    for node in graph.values():
        if not isinstance(node, dict) or node.get("class_type") not in ("TextEncodeQwenImage21", NODE_ID):
            continue
        inputs = node.get("inputs")
        if isinstance(inputs, dict) and prompt_override:
            inputs["prompt"] = prompt_override
        if skip_vlm:
            node["class_type"] = "TextEncodeQwenImage21"
            continue
        if _enabled() or plan is not None:
            if isinstance(inputs, dict) and any(
                key.startswith("images.image_") and value is not None for key, value in inputs.items()
            ):
                node["class_type"] = NODE_ID
    _apply_quality_profile(graph, json_data)
    return json_data


if getattr(PromptServer, "instance", None) is not None:
    PromptServer.instance.add_on_prompt_handler(_upgrade_prompt)


class LocalMobileEditorExtension(ComfyExtension):
    async def get_node_list(self):
        return [LcimSmartQwenImage21, LcimEmptyQwenLatent]


async def comfy_entrypoint():
    return LocalMobileEditorExtension()


@PromptServer.instance.routes.get("/mobile")
async def mobile_editor(request):
    return web.FileResponse(FILES / "index.html", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/editor")
async def desktop_editor(request):
    return web.FileResponse(FILES / "index.html", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/mobile/style.css")
async def mobile_style(request):
    return web.FileResponse(FILES / "style.css", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/mobile/app.js")
async def mobile_script(request):
    return web.FileResponse(FILES / "app.js", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/mobile/zh.js")
async def mobile_zh(request):
    return web.FileResponse(FILES / "zh.js", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/mobile/workflow.json")
async def mobile_workflow(request):
    return web.FileResponse(FILES / "workflow.json", headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.get("/mobile/vlm-trace")
async def mobile_vlm_trace(request):
    prompt_id = request.query.get("prompt_id", "")
    trace = _trace_snapshot(prompt_id) if prompt_id else None
    headers = {"Cache-Control": "no-store"}
    if trace is None:
        return web.json_response({"available": False, "prompt_id": prompt_id,
            "enabled": _enabled(), "thinking": _thinking_enabled()}, headers=headers)
    return web.json_response({"available": True, **trace}, headers=headers)


def _load_input_image(name):
    if not isinstance(name, str) or not name.strip():
        raise ValueError("missing image name")
    root = Path(folder_paths.get_input_directory()).resolve()
    target = (root / name).resolve()
    if root not in target.parents or not target.is_file():
        raise ValueError("image not found")
    picture = Image.open(target)
    picture = picture.convert("RGB")
    array = np.asarray(picture).astype(np.float32) / 255.0
    return torch.from_numpy(array).unsqueeze(0)


@PromptServer.instance.routes.post("/mobile/vlm-forecast")
async def mobile_vlm_forecast(request):
    if not _enabled():
        return web.json_response({"available": False, "error": "VLM is disabled on the server"}, status=503)
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400)
    prompt = _clean_text(body.get("prompt"), 2000)
    image_name = _clean_text(body.get("image"), 500)
    if not prompt:
        return web.json_response({"error": "missing prompt"}, status=400)
    options = _clean_options(body.get("options") if isinstance(body.get("options"), dict) else {})
    technical = body.get("technical") if isinstance(body.get("technical"), dict) else {}
    clean_technical = {}
    try:
        if technical.get("denoise") is not None:
            clean_technical["denoise"] = f"{max(0, min(100, int(technical['denoise'])))}%"
        if technical.get("resolution") is not None:
            clean_technical["resolution"] = f"{max(32, min(4096, int(technical['resolution'])))} px"
    except (TypeError, ValueError):
        pass
    speed = _clean_text(technical.get("speed"), 20).lower()
    if speed in {"fast", "balanced", "max"}:
        clean_technical["speed"] = {"fast": "Fast, 8 steps", "balanced": "Balanced, 12 steps",
                                    "max": "Maximum, base 25 steps"}[speed]
    for key in ("mask", "outpaint", "protect"):
        if isinstance(technical.get(key), bool):
            clean_technical[key] = "yes" if technical[key] else "no"
    loop = asyncio.get_running_loop()
    try:
        image = await loop.run_in_executor(None, _load_input_image, image_name)
        result = await loop.run_in_executor(
            None, lambda: _forecast_vlm(image, prompt, options, clean_technical))
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    except Exception as error:
        return web.json_response({"available": False, "error": str(error)}, status=502)
    return web.json_response({"available": True, **result}, headers={"Cache-Control": "no-store"})


@PromptServer.instance.routes.post("/mobile/vlm-analyze")
async def mobile_vlm_analyze(request):
    try:
        body = await request.json()
    except ValueError:
        return web.json_response({"error": "invalid JSON"}, status=400)
    prompt = _clean_text(body.get("prompt"), 2000)
    image_name = _clean_text(body.get("image"), 500)
    if not prompt:
        return web.json_response({"error": "missing prompt"}, status=400)
    options = _clean_options(body.get("options") if isinstance(body.get("options"), dict) else {})
    analysis_id = _clean_text(body.get("analysis_id"), 80) or str(uuid.uuid4())
    loop = asyncio.get_running_loop()
    try:
        def analyze():
            image = _load_input_image(image_name)
            _journal_analysis_open(analysis_id, image_name, prompt, options, body)
            return _ask_vlm(image, prompt, _vlm_timeout(), analysis_id, options)
        plan, trace = await loop.run_in_executor(None, analyze)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    except Exception as error:
        trace = _trace_snapshot(analysis_id) or {"prompt_id": analysis_id, "status": "error", "roles": []}
        return web.json_response({"available": False, "analysis_id": analysis_id,
            "error": str(error), "trace": trace}, status=502)
    lineart = plan.get("style") == "2d"
    final_prompt = _compose_prompt(plan.get("prompt_used") or prompt, plan, False, options)
    trace["final_prompt"] = final_prompt
    trace["lineart"] = lineart
    trace["denoise"] = plan.get("denoise")
    _trace_store(trace)
    return web.json_response({
        "available": True,
        "analysis_id": analysis_id,
        "plan": plan,
        "trace": trace,
        "final_prompt": final_prompt,
        "denoise": plan.get("denoise"),
        "prompt_used": plan.get("prompt_used") or prompt,
        "translated": bool(trace.get("translated")),
        "source_prompt": prompt,
    })


def _auth_status(request):
    try:
        return security.status_for(request)
    except Exception:
        return {"enabled": False, "required": False, "local": True, "authenticated": True}


@PromptServer.instance.routes.get("/mobile/auth/status")
async def mobile_auth_status(request):
    """Public probe used by the token gate before any other route is reachable."""
    return web.json_response(_auth_status(request), headers={"Cache-Control": "no-store"})


NO_STORE = {"Cache-Control": "no-store"}


async def _json_body(request):
    try:
        body = await request.json()
    except ValueError:
        return None
    return body if isinstance(body, dict) else None


def _security_payload(request):
    return {"auth": _auth_status(request), **security.config_state()}





@PromptServer.instance.routes.get("/mobile/security/token-info")
async def mobile_security_token_info(request):
    """Show the current token while the requesting client is not yet authenticated.

    Turning the token lock on while the password lock is already on must still
    work from a loopback/authenticated client, so only deny unauthenticated ones.
    """
    if security.auth_enabled() and not security.status_for(request)["authenticated"]:
        return web.json_response({"error": "Authentication is enabled", "auth_enabled": True},
                                 status=403, headers=NO_STORE)
    info = security.token_info()
    return web.json_response({**info, "auth_enabled": False}, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/security/auth")
async def mobile_security_auth(request):
    """Toggle token or password lock. The guard protects this route once a lock is on."""
    body = await _json_body(request)
    if body is None:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    config = security.read_config()
    if "token_enabled" in body:
        config["token_enabled"] = bool(body.get("token_enabled"))
    if "password_enabled" in body:
        enabled = bool(body.get("password_enabled"))
        if enabled and not config["passwords"]:
            return web.json_response({"error": "Add at least one password first."},
                                     status=400, headers=NO_STORE)
        config["password_enabled"] = enabled
    saved = security.write_config(config)
    return web.json_response({"ok": True, "token_enabled": saved["token_enabled"],
                              "password_enabled": saved["password_enabled"],
                              "password_count": len(saved["passwords"]),
                              "auth_enabled": security.auth_enabled()}, headers=NO_STORE)


@PromptServer.instance.routes.get("/mobile/security/passwords")
async def mobile_security_passwords(request):
    return web.json_response({"passwords": security.password_list(),
                              **security.config_state()}, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/security/passwords")
async def mobile_security_password_add(request):
    body = await _json_body(request)
    if body is None:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    try:
        entry = security.add_password(body.get("password"), body.get("name") or "")
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400, headers=NO_STORE)
    return web.json_response({"ok": True, "password": entry,
                              "passwords": security.password_list(),
                              **security.config_state()}, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/security/passwords/update")
async def mobile_security_password_update(request):
    body = await _json_body(request)
    if body is None:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    entry_id = _clean_text(body.get("id"), 64)
    if not entry_id:
        return web.json_response({"error": "missing id"}, status=400, headers=NO_STORE)
    password = body.get("password")
    name = body.get("name") if "name" in body else None
    try:
        entry = security.update_password(entry_id, password if password is not None else None,
                                         None if name is None else str(name))
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400, headers=NO_STORE)
    except KeyError:
        return web.json_response({"error": "password not found"}, status=404, headers=NO_STORE)
    return web.json_response({"ok": True, "password": entry,
                              "passwords": security.password_list(),
                              **security.config_state()}, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/security/passwords/delete")
async def mobile_security_password_delete(request):
    body = await _json_body(request)
    if body is None:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    entry_id = _clean_text(body.get("id"), 64)
    if not entry_id or not security.delete_password(entry_id):
        return web.json_response({"error": "password not found"}, status=404, headers=NO_STORE)
    return web.json_response({"ok": True, "passwords": security.password_list(),
                              **security.config_state()}, headers=NO_STORE)


@PromptServer.instance.routes.post("/mobile/security/unlock")
async def mobile_security_unlock(request):
    """Public password unlock. Returns a short-lived session token for sessionStorage."""
    client = security.client_id(request)
    if security.is_blocked(client):
        return web.json_response({"error": "Too many failed attempts. Try again later."},
                                 status=429, headers=NO_STORE)
    body = await _json_body(request)
    if body is None:
        return web.json_response({"error": "invalid JSON"}, status=400, headers=NO_STORE)
    password = str(body.get("password") or "")
    session = security.unlock_with_password(password)
    if not session:
        security.note_failure(client)
        security.audit("bad-password", ip=client, path=request.path)
        return web.json_response({"error": "That password is not valid."},
                                 status=403, headers=NO_STORE)
    return web.json_response({"ok": True, "session": session,
                              "expires_in": security.session_ttl()}, headers=NO_STORE)


@PromptServer.instance.routes.get("/mobile/security/recovery")
async def mobile_security_recovery(request):
    """Token and password names for the offline recovery card; guarded when locked."""
    state = security.config_state()
    return web.json_response({
        "token": security.TOKEN,
        "token_source": security.TOKEN_SOURCE,
        "token_file": str(security.TOKEN_FILE),
        "password_names": [entry["name"] for entry in security.password_list()],
        **state,
    }, headers=NO_STORE)


@PromptServer.instance.routes.get("/mobile/config")
async def mobile_config(request):
    headers = {"Cache-Control": "no-store"}
    controlnets = []
    try:
        controlnets = sorted(folder_paths.get_filename_list("controlnet"))
    except Exception:
        pass
    patches = []
    try:
        patches = sorted(folder_paths.get_filename_list("model_patches"))
    except Exception:
        pass
    tools_info = {}
    hardware = {}
    try:
        from . import tools as _tools
        tools_info = _tools.availability()
        hardware = _tools.vram_snapshot()
    except Exception:
        pass
    knowledge_info = {"enabled": True, "categories": [], "module_count": 0}
    try:
        from . import knowledge as _knowledge
        knowledge_info = _knowledge.summary()
    except Exception:
        pass
    return web.json_response({
        "version": "1.0.7",
        "batch": {
            "window": 2,
            "min_window": 1,
            "max_window": 16,
            "windows": [1, 2, 4, 8, 16],
            "default_mode": "album",
            "strategy": "sliding",
            "upload_ms": 2400,
            "heavy_ms": 5600,
            "thumbnail": 128,
            "page_size": 60,
            "reload_limit": 400,
            "zip_max_items": _batch_settings()["zip_max_items"],
            "zip_max_bytes": _batch_settings()["zip_max_bytes"],
        },
        "auth": _auth_status(request),
        **security.config_state(),
        "vlm_enabled": _enabled(),
        "vlm_thinking": _thinking_enabled(),
        "translate": _translate_enabled(),
        "presets": list(CRITIC_PRESETS.keys()),
        "base_model": _base_available(),
        "controlnet": controlnets,
        "model_patches": patches,
        "tools": tools_info,
        "hardware": hardware,
        "knowledge": knowledge_info,
        "web_harvester_default": False,
        "lineart": _lineart_enabled(),
        "vlm_timeout": _vlm_timeout(),
        "forecast": _enabled(),
        "forecast_timeout": min(_vlm_timeout(), 30.0),
        "mask": True,
        "journal": {**_JOURNAL.config(), "enabled": _journal_enabled()},
        "reports": _REPORTS.config(),
        "report_categories": REPORT_CATEGORIES,
        "report_promote_threshold": int_env("LCIM_REPORT_PROMOTE_THRESHOLD", 3),
    }, headers=headers)


@PromptServer.instance.routes.get("/mobile/sw.js")
async def mobile_service_worker(request):
    return web.FileResponse(FILES / "sw.js", headers={"Cache-Control": "no-store",
        "Service-Worker-Allowed": "/mobile"})


@PromptServer.instance.routes.get("/mobile/manifest.webmanifest")
async def mobile_manifest(request):
    response = web.FileResponse(FILES / "manifest.webmanifest", headers={"Cache-Control": "no-store"})
    response.content_type = "application/manifest+json"
    return response


@PromptServer.instance.routes.get("/mobile/icons/{name}")
async def mobile_icon(request):
    name = request.match_info["name"]
    if name not in {"icon-192.png", "icon-512.png", "icon-maskable-512.png"}:
        raise web.HTTPNotFound()
    return web.FileResponse(FILES / "icons" / name)


def _journal_enabled():
    return _setting("LCIM_JOURNAL_ENABLED", "1").lower() not in _FALSE_VALUES


def _batch_settings():
    try:
        from . import batch as _batch
        return {"zip_max_items": _batch.zip_max_items(),
                "zip_max_bytes": _batch.zip_max_bytes()}
    except Exception:
        return {"zip_max_items": 60, "zip_max_bytes": 512 * 1024 * 1024}


def _image_ref(value, default_type="input"):
    if isinstance(value, str):
        value = {"filename": value}
    if not isinstance(value, dict):
        raise ValueError("expected a local image filename or artifact object")
    filename = value.get("filename") or value.get("name")
    subfolder = value.get("subfolder", "")
    kind = value.get("type", default_type)
    if kind not in ("input", "output", "temp"):
        raise ValueError("invalid image type")
    for part, required in ((filename, True), (subfolder, False)):
        if (not isinstance(part, str) or len(part) > 512 or (required and not part.strip())
                or part.startswith(("/", "\\")) or ":" in part or "\x00" in part
                or ".." in part.replace("\\", "/").split("/") or public_text(part, 512) != part):
            raise ValueError("invalid local image reference")
    return {"filename": filename, "subfolder": subfolder, "type": kind}


def _image_path(ref):
    roots = {"input": folder_paths.get_input_directory, "output": folder_paths.get_output_directory,
             "temp": folder_paths.get_temp_directory}
    root = Path(roots[ref["type"]]()).resolve()
    target = (root / ref["subfolder"] / ref["filename"]).resolve()
    if root not in target.parents or not target.is_file():
        raise ValueError("image not found")
    return target


def _fingerprint(ref):
    try:
        path = _image_path(ref)
        with Image.open(path) as pic:
            width, height = pic.size
        with path.open("rb") as file:
            digest = hashlib.file_digest(file, "sha256").hexdigest()[:16]
        return {"sha256": digest, "width": width, "height": height}
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def _journal_safe(action):
    @wraps(action)
    def protected(*args, **kwargs):
        if not _journal_enabled():
            return None
        try:
            return action(*args, **kwargs)
        except Exception as error:
            logging.warning("LCIM journal %s failed: %s", action.__name__, type(error).__name__)
    return protected


def _stage(entry, stage, **fields):
    timeline = entry.setdefault("stages", [])
    event = {"stage": stage, "timestamp": utc_now(), **fields}
    if stage == "progressing" and timeline and timeline[-1]["stage"] == stage:
        if all(timeline[-1].get(key) == value for key, value in fields.items()):
            return
    if len(timeline) >= 80:
        # Prefer discarding intermediate progress over lifecycle markers.
        index = next((i for i, item in enumerate(timeline) if item["stage"] == "progressing"), 1)
        timeline.pop(index)
    timeline.append(event)


@_journal_safe
def _journal_analysis_open(analysis_id, image_name, prompt, options, body):
    if (_JOURNAL.get(analysis_id) or {}).get("kind") == "run":
        return
    entry = new_record("analysis", analysis_id, analysis_id)
    hidden = bool(options.get("no_prompt_log"))
    entry.update(status="running",
                 prompt="[hidden by privacy setting]" if hidden else public_text(prompt, 4000),
                 settings=_public_settings(options),
                 source_name=public_text(image_name, 512), image=_fingerprint(_image_ref(image_name)),
                 tab_id=public_text(body.get("tab_id"), 100), tab_name=public_text(body.get("tab_name"), 200),
                 stages=[], results=[])
    _JOURNAL.put(entry)


@_journal_safe
def _journal_trace(trace):
    # Never serialize a trace wholesale: it also carries raw model reasoning.
    def update(entry):
        if entry is None:
            entry = new_record("analysis", trace["prompt_id"], trace["prompt_id"])
            entry.update(status="running", prompt=public_text(trace.get("source_prompt"), 4000),
                         image=None, results=[], vlm={}, stages=[])
        vlm = entry.setdefault("vlm", {})
        if "status" not in vlm:
            _stage(entry, "vlm_analyze_start", model=public_text(trace.get("model"), 160))
        finished = trace.get("status") in ("done", "error")
        roles = []
        for role in trace.get("roles", []):
            parsed = role.get("parsed") or {}
            summary = {key: public_text(parsed[key], 900) for key in
                       ("scene", "target", "risk", "intent", "editing_plan") if key in parsed}
            for key in ("preserve", "avoid", "ambiguities"):
                if isinstance(parsed.get(key), list):
                    summary[key] = [public_text(item, 180) for item in parsed[key][:6]]
            roles.append({"role": role["role"], "status": role["status"], "duration_ms": role["ms"],
                          "summary": summary, "error": public_text(role.get("error"), 400)})
        if finished and vlm.get("status") not in ("done", "error"):
            _stage(entry, "vlm_analyze_finish", status=trace["status"], model=public_text(trace.get("model"), 160),
                   duration_ms=trace.get("duration_ms"), roles=[role["role"] for role in roles])
        vlm.update(status=trace.get("status"), model=public_text(trace.get("model"), 160), roles=roles,
                   duration_ms=trace.get("duration_ms"), error=public_text(trace.get("error"), 400))
        if entry["kind"] == "analysis":
            entry["status"] = trace["status"]
            entry["proposed_prompt"] = public_text(trace.get("final_prompt"), 8000)
        return entry
    return _JOURNAL.update(trace["prompt_id"], update)


@_journal_safe
def _journal_open(item):
    _, prompt_id, graph, extra, *_ = item
    original = extra.pop("_lcim_original_prompt", None)
    if original is None:
        return
    meta = extra.get("lcim")
    meta = meta if isinstance(meta, dict) else {}
    hidden = bool(meta.get("no_prompt_log"))
    node = next((node for node in graph.values() if isinstance(node, dict)
                 and node.get("class_type") in ("TextEncodeQwenImage21", NODE_ID)), {})
    inputs = node.get("inputs") or {}
    image_key = next(iter(sorted((key for key in inputs if key.startswith("images.image_")), key=_image_index)), "")
    source = _linked_node(graph, inputs.get(image_key)) or {}
    source_name = public_text((source.get("inputs") or {}).get("image"), 512)
    sampler = next((n.get("inputs") or {} for n in graph.values()
                    if isinstance(n, dict) and n.get("class_type") == "KSampler"), {})
    model = next(((n.get("inputs") or {}).get("unet_name") for n in graph.values()
                  if isinstance(n, dict) and n.get("class_type") == "UNETLoader"), "")
    mode = public_text(meta.get("mode"), 30)
    entry = new_record("run", prompt_id, prompt_id)
    entry.update(status="queued",
                 prompt="[hidden by privacy setting]" if hidden else original,
                 tab_id=public_text(meta.get("tab_id"), 100),
                 tab_name=public_text(meta.get("tab_name"), 200),
                 source_name=public_text(meta.get("source_name"), 200) or source_name,
                 image=None, results=[], final_prompt=None,
                 analysis_id=public_text(extra.get("lcim_trace_source"), 80),
                 settings={"profile": "max" if model == BASE_MODEL else ("balanced" if sampler.get("steps") == 12 else "fast"),
                           "requested_profile": _profile_requested({"extra_data": extra}),
                           "resolution": int(number(inputs.get("resolution"), 0, 65536, 0)),
                           "denoise": number(sampler.get("denoise"), 0, 1, 1),
                           "steps": int(number(sampler.get("steps"), 1, 10000, 8 if not sampler else 0)) or None,
                           "mask": any(isinstance(n, dict) and n.get("class_type") == "LoadImageMask" for n in graph.values()),
                           "mode": mode, "protect": mode == "protect", "outpaint": mode == "outpaint",
                           "structure": meta.get("structure") is True, "subject": meta.get("subject") is True,
                           "preset": public_text(meta.get("preset"), 40), "model": public_text(model, 200),
                           "skip_vlm": extra.get("lcim_skip_vlm") is True})
    if source_name:
        try:
            entry["image"] = _fingerprint(_image_ref(source_name))
        except ValueError:
            pass
    if entry["analysis_id"]:
        analysis = _JOURNAL.get(entry["analysis_id"])
        if analysis and analysis.get("kind") == "analysis":
            entry["vlm"] = analysis.get("vlm", {})
            entry["stages"] = analysis.get("stages", [])
    _stage(entry, "queued")
    if node["class_type"] != NODE_ID:
        entry["final_prompt"] = public_text(inputs.get("prompt"), 8000)
    _JOURNAL.put(entry)


@_journal_safe
def _journal_final_prompt(prompt_id, prompt):
    def update(entry):
        if entry and entry.get("prompt") != "[hidden by privacy setting]":
            entry["final_prompt"] = public_text(prompt, 8000)
        return entry
    _JOURNAL.update(prompt_id, update)


@_journal_safe
def _journal_execution(prompt_id, stage, **fields):
    def update(entry):
        if not entry or entry["kind"] != "run" or entry["status"] in ("completed", "error", "cancelled"):
            return None
        if stage == "execution_start":
            entry["status"] = "running"
            entry["execution_started"] = utc_now()
        elif stage in ("completed", "error", "cancelled"):
            entry["status"] = stage
            entry.update(fields)
            start = entry.get("execution_started")
            if start:
                fields["duration_ms"] = max(0, int((datetime.now(timezone.utc) - datetime.fromisoformat(start)).total_seconds() * 1000))
                entry["duration_ms"] = fields["duration_ms"]
        _stage(entry, stage, **{key: val for key, val in fields.items() if key != "results"})
        return entry
    return _JOURNAL.update(prompt_id, update)


@_journal_safe
def _journal_finish(item, history, status):
    prompt_id = item[1]
    if _JOURNAL.get(prompt_id) is None:
        return
    stage, error = "error", "Execution did not complete"
    if status and status.completed:
        stage, error = "completed", ""
    for event, data in status.messages if status else ():
        if event == "execution_interrupted":
            stage, error = "cancelled", "Execution interrupted"
        elif event == "execution_error":
            error = public_text(data.get("exception_message"), 500) or error
    artifacts = []
    for node, output in (history or {}).get("outputs", {}).items():
        for value in output.get("images", []):
            try:
                ref = _image_ref(value, "output")
                with Image.open(_image_path(ref)) as pic:
                    width, height = pic.size
            except (OSError, ValueError, Image.DecompressionBombError):
                continue
            artifacts.append({**ref, "width": width, "height": height, "output_node": public_text(node, 80)})
            if len(artifacts) >= 12:
                break
        if len(artifacts) >= 12:
            break
    _journal_execution(prompt_id, stage, results=artifacts, error=error)


def _install_journal_hooks(server):
    """Observe this instance's queue and progress; no browser or polling needed.

    Some executor lifecycle messages are not broadcast without a client_id.
    Queue get/task_done cover headless start, final status and cached artifacts.
    """
    queue = server.prompt_queue
    put, get, done = queue.put, queue.get, queue.task_done
    send = server.send_sync
    wipe, delete = queue.wipe_queue, queue.delete_queue_item

    @wraps(put)
    def put_logged(item):
        _journal_open(item)
        return put(item)

    @wraps(get)
    def get_logged(*args, **kwargs):
        result = get(*args, **kwargs)
        if result:
            _journal_execution(result[0][1], "execution_start")
        return result

    @wraps(done)
    def done_logged(item_id, history_result, status, *args, **kwargs):
        with queue.mutex:
            item = queue.currently_running.get(item_id)
        result = done(item_id, history_result, status, *args, **kwargs)
        if item:
            _journal_finish(item, history_result, status)
        return result

    @wraps(send)
    def send_logged(event, data, sid=None):
        result = send(event, data, sid)
        if isinstance(data, dict) and isinstance(data.get("prompt_id"), str):
            if event == "executing" and data.get("node") is not None:
                _journal_execution(data["prompt_id"], "executing", node=public_text(data["node"], 80))
            elif event == "execution_cached":
                _journal_execution(data["prompt_id"], "execution_cached")
        return result

    @wraps(wipe)
    def wipe_logged():
        with queue.mutex:
            removed = [item[1] for item in queue.queue]
            result = wipe()
        for pid in removed:
            _journal_execution(pid, "cancelled", error="Removed from queue")
        return result

    @wraps(delete)
    def delete_logged(predicate):
        removed = []
        def remember(item):
            match = predicate(item)
            if match:
                removed.append(item[1])
            return match
        result = delete(remember)
        if result and removed:
            _journal_execution(removed[0], "cancelled", error="Removed from queue")
        return result

    queue.put, queue.get, queue.task_done = put_logged, get_logged, done_logged
    queue.wipe_queue, queue.delete_queue_item = wipe_logged, delete_logged
    server.send_sync = send_logged


if _journal_enabled():
    _install_journal_hooks(PromptServer.instance)


def _record_response(data, status=200):
    return web.json_response(data, status=status, headers=_RECORD_HEADERS)


async def _small_json(request, cap=16384):
    if request.content_length is not None and request.content_length > cap:
        raise web.HTTPRequestEntityTooLarge(max_size=cap, actual_size=request.content_length)
    raw = bytearray()
    async for chunk in request.content.iter_chunked(4096):
        raw.extend(chunk)
        if len(raw) > cap:
            raise web.HTTPRequestEntityTooLarge(max_size=cap, actual_size=len(raw))
    try:
        body = json.loads(raw)
    except (ValueError, RecursionError):
        raise ValueError("invalid JSON") from None
    if not isinstance(body, dict):
        raise ValueError("expected a JSON object")
    return body


def _limit(request, default=50, key="limit", maximum=800):
    try:
        return max(1, min(maximum, int(request.query.get(key, default))))
    except ValueError:
        raise ValueError(f"{key} must be an integer") from None

@PromptServer.instance.routes.get("/mobile/journal")
async def mobile_journal(request):
    try:
        entries = await asyncio.to_thread(_JOURNAL.list, limit=_limit(request),
                                          prompt_id=request.query.get("prompt_id"), kind=request.query.get("kind"))
        return _record_response({"entries": entries, "enabled": _journal_enabled()})
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "journal unavailable"}, 503)


@PromptServer.instance.routes.get("/mobile/journal/entry/{id}")
async def mobile_journal_entry(request):
    try:
        entry = await asyncio.to_thread(_JOURNAL.get, request.match_info["id"])
    except OSError:
        return _record_response({"error": "journal unavailable"}, 503)
    return _record_response({"entry": entry} if entry else {"error": "entry not found"}, 200 if entry else 404)


@PromptServer.instance.routes.post("/mobile/journal/append")
async def mobile_journal_append(request):
    if not _journal_enabled():
        return _record_response({"error": "journal disabled"}, 503)
    try:
        body = await _small_json(request, 4096)
        kind = body.get("kind")
        if kind not in ("feedback", "report_link"):
            raise ValueError("kind must be feedback or report_link")
        entry = new_record(kind, body.get("prompt_id"))
        entry.update(report_id=public_text(body.get("report_id"), 80), note=public_text(body.get("note"), 1000),
                     tab_id=public_text(body.get("tab_id"), 100), tab_name=public_text(body.get("tab_name"), 200))
        if not entry["prompt_id"] or not (entry["report_id"] if kind == "report_link" else entry["note"]):
            raise ValueError("prompt_id and report_id (report_link) or note (feedback) required")
        await asyncio.to_thread(_JOURNAL.put, entry)
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "journal unavailable"}, 503)
    return _record_response({"entry": entry}, 201)


def _note(body):
    note = body.get("note", "")
    if not isinstance(note, str) or len(note) > 2000:
        raise ValueError("note must be a string of at most 2000 characters")
    return public_text(note, 2000)


def _public_settings(value):
    if not isinstance(value, dict):
        return {}
    clean = {}
    for key, val in list(value.items())[:24]:
        key = public_text(key, 64)
        if not key:
            continue
        if isinstance(val, str):
            clean[key] = public_text(val, 300)
        elif isinstance(val, bool):
            clean[key] = val
        elif type(val) in (int, float) and number(val, -1e9, 1e9) == val:
            clean[key] = val
    return clean


def _save_report(report):
    _REPORTS.put(report)
    _link_report(report)


@_journal_safe
def _link_report(report):
    entry = new_record("report_link", report["prompt_id"])
    entry.update(report_id=report["id"], categories=report["categories"], severity=report["severity"],
                 tab_id=report["tab_id"], tab_name=report["tab_name"])
    _JOURNAL.put(entry)


@PromptServer.instance.routes.post("/mobile/report")
async def mobile_report(request):
    try:
        body = await _small_json(request)
        categories = body.get("categories")
        if not isinstance(categories, list) or not categories or len(categories) > len(REPORT_CATEGORIES):
            raise ValueError("categories must be a nonempty list of taxonomy IDs")
        if any(not isinstance(category, str) or category not in REPORT_CATEGORIES for category in categories):
            raise ValueError("unknown report category")
        severity = body.get("severity", "medium")
        if not isinstance(severity, str) or severity not in SEVERITIES:
            raise ValueError("severity must be low, medium, high or critical")
        score = body.get("quality_score")
        if score is not None and number(score, 0, 100) != score:
            raise ValueError("quality_score must be between 0 and 100")
        report = new_record("report", body.get("prompt_id"))
        tab, job = body.get("tab"), body.get("job")
        tab = tab if isinstance(tab, dict) else {}
        job = job if isinstance(job, dict) else {}
        report.update(categories=list(dict.fromkeys(categories)), severity=severity, note=_note(body),
                      status="reported", quality_score=score, prompt=public_text(body.get("prompt"), 4000),
                      tab_id=public_text(body.get("tab_id", tab.get("id")), 100),
                      tab_name=public_text(body.get("tab_name", tab.get("name")), 200),
                      job_id=public_text(body.get("job_id", job.get("id")), 100),
                      model=public_text(body.get("model"), 200), settings=_public_settings(body.get("settings")))
        for key, default_type in (("source", "input"), ("result", "output")):
            ref = body.get(key) or body.get(key + "_image")
            report[key] = _image_ref(ref, default_type) if ref else None
        await asyncio.to_thread(_save_report, report)
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "reports unavailable"}, 503)
    return _record_response({"report": report}, 201)


@PromptServer.instance.routes.get("/mobile/reports")
async def mobile_reports(request):
    try:
        status = request.query.get("status")
        if status and status not in REPORT_STATUSES:
            raise ValueError("unknown report status")
        reports = await asyncio.to_thread(_REPORTS.list, limit=_limit(request), status=status)
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "reports unavailable"}, 503)
    return _record_response({"reports": reports, "categories": REPORT_CATEGORIES})


@PromptServer.instance.routes.post("/mobile/reports/{id}/status")
async def mobile_report_status(request):
    try:
        body = await _small_json(request, 16384)
        status, note = body.get("status"), _note(body)
        if not isinstance(status, str) or status not in REPORT_STATUSES:
            raise ValueError("unknown report status")
        def update(report):
            if report:
                report.update(status=status, status_note=note, updated_at=utc_now())
            return report
        report = await asyncio.to_thread(_REPORTS.update, request.match_info["id"], update)
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "reports unavailable"}, 503)
    return _record_response({"report": report} if report else {"error": "report not found"}, 200 if report else 404)


@PromptServer.instance.routes.get("/mobile/reports/summary")
async def mobile_reports_summary(request):
    """Repeated categories are suggestions for human review, not training actions."""
    try:
        days = _limit(request, 30, "days", 365)
        notes_limit = _limit(request, 10, "notes", maximum=50)
        reports = await asyncio.to_thread(_REPORTS.list)
    except ValueError as error:
        return _record_response({"error": str(error)}, 400)
    except OSError:
        return _record_response({"error": "reports unavailable"}, 503)
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat(timespec="milliseconds")
    reports = [report for report in reports if report["timestamp"] >= since]
    counts = {key: 0 for key in REPORT_CATEGORIES}
    eligible = counts.copy()
    notes = []
    for report in reports:
        for category in report["categories"]:
            counts[category] += 1
            if report["status"] != "rejected":
                eligible[category] += 1
        if report["note"] and len(notes) < notes_limit:
            notes.append({"report_id": report["id"], "prompt_id": report["prompt_id"],
                          "timestamp": report["timestamp"], "note": report["note"]})
    threshold = int_env("LCIM_REPORT_PROMOTE_THRESHOLD", 3)
    suggestions = [{"category": category, "count": count, "suggested_category": True}
                   for category, count in sorted(eligible.items(), key=lambda item: -item[1]) if count >= threshold]
    return _record_response({"days": days, "since": since, "total": len(reports), "counts": counts,
                             "categories": REPORT_CATEGORIES, "threshold": threshold,
                             "suggested_categories": suggestions, "recent_notes": notes,
                             "message": "Suggestions for human review only; no automatic training or tuning."})


VLM_POSTFLIGHT_SYSTEM = """You are a postflight quality critic for an image editor.
The first image is the SOURCE; the second is the RESULT the editor produced.
Judge only defects introduced by editing. Intentional stylization is allowed: if the source or result is 2D/anime/illustration, flat shading, simplified anatomy and stylized proportions are correct, not defects.
Ignore differences the user asked for. Flag: extra or missing limbs, clothing passing through the body, body warping or changed pose, identity or face drift, unintended background changes, seams or halos, blur, colour and lighting mismatches, broken text or logos.
Return only JSON:
{"verdict": "pass" or "warn" or "fail", "score": 0, "findings": [{"category": "", "severity": "low" or "medium" or "high", "region": "where in the image", "explanation": "short reason"}], "summary": "one or two sentences"}
Use these category IDs when they fit: %s. Otherwise use "other".
Score 100 means no introduced defect. Be conservative: only report what you can actually see.""" % ", ".join(REPORT_CATEGORIES)

VLM_POSTFLIGHT_SYSTEM_VI = """Bạn là người đánh giá chất lượng sau khi chỉnh sửa ảnh.
Ảnh thứ nhất là ẢNH GỐC; ảnh thứ hai là KẾT QUẢ bộ chỉnh sửa tạo ra.
Chỉ đánh giá các lỗi do việc chỉnh sửa tạo ra. Phong cách có chủ đích được phép: nếu ảnh gốc hoặc kết quả là 2D/anime/minh hoạ thì đổ bóng phẳng, giải phẫu đơn giản và tỉ lệ cách điệu là đúng, không phải lỗi.
Bỏ qua khác biệt mà người dùng yêu cầu. Nêu: thừa/thiếu tay chân, quần áo xuyên qua cơ thể, cơ thể biến dạng hoặc đổi tư thế, lệch danh tính/khuôn mặt, thay đổi nền ngoài ý muốn, đường ghép/quầng sáng, nhoè, lệch màu và ánh sáng, chữ hoặc logo hỏng.
Chỉ trả về JSON:
{"verdict": "pass" hoặc "warn" hoặc "fail", "score": 0, "findings": [{"category": "", "severity": "low" hoặc "medium" hoặc "high", "region": "vị trí trong ảnh", "explanation": "lý do ngắn"}], "summary": "một hoặc hai câu"}
Dùng các category ID sau khi phù hợp: %s. Nếu không, dùng "other".
Viết TẤT CẢ giá trị văn bản (region, explanation, summary) bằng tiếng Việt.
Score 100 nghĩa là không có lỗi mới. Hãy thận trọng: chỉ báo lỗi bạn thực sự thấy.""" % ", ".join(REPORT_CATEGORIES)

VLM_REVIEW_ROLES = {
    "anatomy": "Focus on anatomy, physics, hands, limbs, faces, contact points and clothing-body interaction.",
    "fidelity": "Focus on whether the requested edit happened and nothing unrelated changed, including background and identity.",
    "artifact": "Focus on seams, halos, blur, repeated texture, colour and lighting mismatch, and broken text or logos.",
}

VLM_REVIEW_ROLES_VI = {
    "anatomy": "Giải phẫu, vật lý, bàn tay, tứ chi, khuôn mặt, điểm tiếp xúc và tương tác quần áo với cơ thể",
    "fidelity": "Yêu cầu chỉnh sửa có được thực hiện không, và có thay đổi gì ngoài ý muốn không (nền, danh tính)",
    "artifact": "Đường ghép, quầng sáng, nhoè, hoa văn lặp, lệch màu/ánh sáng, chữ hoặc logo bị hỏng",
}

VLM_AUTOTUNE_SYSTEM = """You recommend settings for a Qwen Image 2.1 editor on a 6 GB RTX 3050.
The user gives an image and an edit request. Return only JSON:
{"denoise": 0.6, "resolution": 768, "speed": "fast" or "balanced", "structure": true, "subject": true, "maskRecommended": false, "preserveBackground": true, "backgroundPrompt": "", "preset": "balanced", "rationale": "2 short sentences", "confidence": 0.65}
Rules:
- denoise is 0.35-1.0. Use 0.35-0.5 for a small colour or texture change, 0.5-0.7 for a localized replacement, 0.7-0.9 for a large or structural change.
- resolution is one of 512, 640, 768, 896, 1024. Never exceed 1024 on 6 GB.
- speed: "fast" for simple edits, "balanced" otherwise. Use a mask for small localized edits; preserve the background unless replacement is requested. Only set backgroundPrompt when replacement is requested.
- structure is true when pose, silhouette or layout must stay; subject is true when face or logo identity must stay.
- Write rationale in Vietnamese when the request is Vietnamese, otherwise English.
- Return JSON only."""


def _parse_review(text):
    data = _json_object(text)
    if data is None:
        return None
    verdict = str(data.get("verdict", "")).lower()
    defaults = {"pass": 95, "warn": 65, "fail": 30}
    if verdict not in defaults:
        return None
    score = round(number(data.get("score"), 0, 100, defaults[verdict]))
    findings = []
    items = data.get("findings")
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        category = str(item.get("category") or "other")
        if category not in REPORT_CATEGORIES:
            category = "other"
        severity = str(item.get("severity") or "medium").lower()
        findings.append({"category": category, "severity": severity if severity in SEVERITIES else "medium",
                         "region": _clean_text(item.get("region"), 200),
                         "explanation": _clean_text(item.get("explanation"), 500)})
        if len(findings) >= 12:
            break
    if verdict == "pass" and any(item["severity"] in ("high", "critical") for item in findings):
        verdict = "warn"
    return {"verdict": verdict, "score": score, "findings": findings,
            "summary": _clean_text(data.get("summary"), 600)}


def _localize_review_vi(review, base_url, model, timeout, keep_alive):
    """Small vision models often keep review text in English even when asked.
    Translate the finished JSON in one text-only call and merge only the strings."""
    payload = {
        "summary": review.get("summary", ""),
        "roles": [{"summary": role.get("summary", ""),
                   "findings": [{"region": item.get("region", ""), "explanation": item.get("explanation", "")}
                                for item in role.get("findings", [])]}
                  for role in review.get("roles", [])],
        "issues": [{"region": item.get("region", ""), "explanation": item.get("explanation", "")}
                   for item in review.get("issues", [])],
    }
    try:
        reply = _chat_message(base_url, model, VLM_TRANSLATE_REVIEW_SYSTEM,
                              json.dumps(payload, ensure_ascii=False), [],
                              min(timeout, 45), keep_alive)
        data = _json_object(reply["content"])
    except Exception:
        return review
    if not isinstance(data, dict):
        return review

    def text(value, fallback):
        return _clean_text(value, 600) if isinstance(value, str) and value.strip() else fallback

    review["summary"] = text(data.get("summary"), review.get("summary", ""))
    translated_roles = data.get("roles") if isinstance(data.get("roles"), list) else []
    for index, role in enumerate(review.get("roles", [])):
        source = translated_roles[index] if index < len(translated_roles) else {}
        if not isinstance(source, dict):
            continue
        role["summary"] = text(source.get("summary"), role.get("summary", ""))
        source_findings = source.get("findings") if isinstance(source.get("findings"), list) else []
        for position, finding in enumerate(role.get("findings", [])):
            entry = source_findings[position] if position < len(source_findings) else {}
            if not isinstance(entry, dict):
                continue
            finding["region"] = text(entry.get("region"), finding.get("region", ""))
            finding["explanation"] = text(entry.get("explanation"), finding.get("explanation", ""))
    translated_issues = data.get("issues") if isinstance(data.get("issues"), list) else []
    for index, issue in enumerate(review.get("issues", [])):
        source = translated_issues[index] if index < len(translated_issues) else {}
        if not isinstance(source, dict):
            continue
        issue["region"] = text(source.get("region"), issue.get("region", ""))
        issue["explanation"] = text(source.get("explanation"), issue.get("explanation", ""))
    return review


def _review_vlm(source, result, prompt, options, technical, lang=None):
    base_url = _vlm_base_url()
    timeout = _vlm_timeout()
    model = _setting("LCIM_VLM_MODEL", "") or _discover_model(base_url, timeout)
    if not model:
        raise RuntimeError("no vision model configured or discovered")
    keep_alive = _setting("LCIM_REVIEW_KEEP_ALIVE", "30s")
    vietnamese = (lang == "vi") if lang in ("vi", "en") else _needs_translation(prompt)
    images = [_image_data_url(source), _image_data_url(result)]
    context = f"User edit request:\n{prompt}"
    hint = _context_hint(options)
    if hint:
        context += f"\n\nEditing context:\n{hint}"
    context += "\nWrite findings and summary in " + ("Vietnamese." if vietnamese else "English.")
    if technical:
        context += "\n\nSettings:\n" + "\n".join(f"- {key}: {value}" for key, value in technical.items())
    context += "\n\nNgôn ngữ đầu ra: tiếng Việt. Dịch cả region và explanation." if vietnamese else "\n\nOutput language: English."
    started = time.monotonic()
    roles = []
    issues = []
    review_system = VLM_POSTFLIGHT_SYSTEM_VI if vietnamese else VLM_POSTFLIGHT_SYSTEM
    for name, focus in VLM_REVIEW_ROLES.items():
        localized_focus = VLM_REVIEW_ROLES_VI[name] if vietnamese else focus
        entry = {"role": name, "title": localized_focus, "findings": [], "verdict": None, "score": None}
        try:
            reply = _chat_message(base_url, model, review_system, f"{context}\n\nYour focus: {localized_focus}",
                                  images, timeout, keep_alive)
            parsed = _parse_review(reply["content"])
        except Exception as error:
            entry.update(status="error", error=_clean_text(str(error), 300))
        else:
            if parsed is None:
                entry.update(status="error", error="unusable JSON")
            else:
                entry.update(status="done", **parsed)
                issues.extend(parsed["findings"])
        roles.append(entry)
    usable = [role for role in roles if role["verdict"]]
    if not usable:
        raise RuntimeError("no review role returned a usable verdict")
    verdicts = [role["verdict"] for role in usable]
    verdict = "fail" if "fail" in verdicts else ("warn" if "warn" in verdicts else "pass")
    scores = [role["score"] for role in usable if role["score"] is not None]
    score = round(sum(scores) / len(scores)) if scores else None
    summary = " ".join(dict.fromkeys(role["summary"] or (role["findings"][0]["explanation"]
                                         if role["findings"] else "") for role in usable)).strip()[:600]
    if len(usable) < len(roles) and verdict == "pass":
        verdict = "warn"  # A partial review cannot establish a clean pass.
    if not summary:
        if vietnamese:
            summary = "Không thấy lỗi mới rõ ràng." if verdict == "pass" else "Cần kiểm tra kết quả thủ công."
        else:
            summary = "No obvious new defects found." if verdict == "pass" else "Inspect the result manually."
    # Deduplicate by category and severity, keeping the most specific explanation.
    severity_rank = ["low", "medium", "high", "critical"]
    unique = []
    for issue in sorted(issues, key=lambda item: severity_rank.index(item["severity"]), reverse=True):
        key = (issue["category"], issue["region"])
        if key not in {(item["category"], item["region"]) for item in unique}:
            unique.append(issue)
    review = {"available": True, "verdict": verdict, "score": score, "roles": roles, "issues": unique[:12],
              "summary": summary, "confidence": round(len(usable) / len(roles), 2),
              "model": model, "duration_ms": int((time.monotonic() - started) * 1000)}
    if vietnamese and any(not _VIETNAMESE_RE.search(str(value))
                          for value in [review["summary"], *[role.get("summary", "") for role in roles]]):
        review = _localize_review_vi(review, base_url, model, timeout, keep_alive)
        review["duration_ms"] = int((time.monotonic() - started) * 1000)
    return review


@_journal_safe
def _journal_review(prompt_id, review):
    def update(entry):
        if not entry or entry.get("kind") != "run":
            return None
        entry["review"] = {key: review[key] for key in ("verdict", "score", "confidence", "duration_ms")}
        entry["review"]["summary"] = public_text(review["summary"], 600)
        entry["review"]["model"] = public_text(review["model"], 160)
        entry["review"]["issues"] = [{key: public_text(val, 500) for key, val in issue.items()}
                                     for issue in review["issues"][:8]]
        _stage(entry, "vlm_review_finish", verdict=review["verdict"], duration_ms=review["duration_ms"])
        return entry
    _JOURNAL.update(prompt_id, update)


def _load_ref(ref):
    with Image.open(_image_path(ref)) as picture:
        if picture.width * picture.height > 32_000_000:
            raise ValueError("image exceeds 32 megapixels")
        limit = min(768, _image_side_limit())
        picture.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        array = np.asarray(picture.convert("RGB")).astype(np.float32) / 255.0
    return torch.from_numpy(array).unsqueeze(0)


@PromptServer.instance.routes.post("/mobile/vlm-review")
async def mobile_vlm_review(request):
    if not _enabled():
        return web.json_response({"available": False, "error": "VLM is disabled on the server"}, status=503)
    try:
        body = await _small_json(request)
        prompt = _clean_text(body.get("prompt"), 2000)
        if not prompt:
            raise ValueError("missing prompt")
        source = _image_ref(body.get("source"), "input")
        result = _image_ref(body.get("result"), "output")
        technical = _public_settings(body.get("technical"))
        prompt_id = public_text(body.get("prompt_id"), 80)
        lang = _clean_text(body.get("lang"), 8).lower()
        options = _clean_options(body.get("options"))
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    try:
        review = await asyncio.to_thread(
            lambda: _review_vlm(_load_ref(source), _load_ref(result), prompt, options, technical, lang))
        if prompt_id:
            await asyncio.to_thread(_journal_review, prompt_id, review)
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    except Exception as error:
        return web.json_response({"available": False, "error": str(error)}, status=502)
    return web.json_response(review, headers=_RECORD_HEADERS)


def _parse_autotune(text, prompt):
    data = _json_object(text) or {}
    denoise = number(data.get("denoise"), 0.35, 1.0)
    resolution = number(data.get("resolution"), 512, 1024)
    speed = str(data.get("speed") or "").lower()
    if speed not in ("fast", "balanced"):
        speed = "balanced"
    preset = str(data.get("preset") or "balanced").lower()
    if preset not in CRITIC_PRESETS:
        preset = "balanced"
    rationale = _clean_text(data.get("rationale"), 600)
    if not rationale:
        rationale = ("Giữ thay đổi ở mức vừa phải để tránh lỗi trên GPU 6 GB." if _needs_translation(prompt)
                     else "Keep the edit moderate to avoid defects on a 6 GB GPU.")
    background = _clean_text(data.get("backgroundPrompt"), 400) if data.get("preserveBackground") is False else ""
    return {"denoise": round(denoise if denoise is not None else 0.6, 2),
            "resolution": min((512, 640, 768, 896, 1024), key=lambda size: abs(size - (resolution or 768))),
            "speed": speed, "structure": data.get("structure") is not False, "subject": data.get("subject") is not False,
            "maskRecommended": data.get("maskRecommended") is True,
            "preserveBackground": not bool(background), "backgroundPrompt": background,
            "preset": preset, "rationale": rationale,
            "confidence": number(data.get("confidence"), 0, 1, 0.5)}


@PromptServer.instance.routes.post("/mobile/vlm-autotune")
async def mobile_vlm_autotune(request):
    if not _enabled():
        return web.json_response({"available": False, "error": "VLM is disabled on the server"}, status=503)
    try:
        body = await _small_json(request)
        prompt = _clean_text(body.get("prompt"), 2000)
        image_name = _clean_text(body.get("image"), 500)
        if not prompt:
            raise ValueError("missing prompt")
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    loop = asyncio.get_running_loop()
    started = time.monotonic()
    try:
        image = await loop.run_in_executor(None, _load_input_image, image_name)
        base_url = _vlm_base_url()
        timeout = min(_vlm_timeout(), 30.0)
        model = _setting("LCIM_VLM_MODEL", "") or await asyncio.to_thread(_discover_model, base_url, timeout)
        if not model:
            raise RuntimeError("no vision model configured or discovered")
        user_text = f"User edit request:\n{prompt}"
        hint = _context_hint(_clean_options(body.get("options") if isinstance(body.get("options"), dict) else {}))
        if hint:
            user_text += f"\n\nEditing context:\n{hint}"
        reply = await loop.run_in_executor(
            None, lambda: _chat_message(base_url, model, VLM_AUTOTUNE_SYSTEM, user_text,
                                        _image_data_url(image), timeout, _setting("LCIM_FORECAST_KEEP_ALIVE", "30s")))
        settings = _parse_autotune(reply["content"], prompt)
        # Store an autotune trace so the reasoning view can show what VLM chose,
        # mapped to the analysis id (and later copied to the job prompt_id).
        trace_id = _clean_text(body.get("analysis_id"), 80) or str(uuid.uuid4())
        try:
            trace = _new_trace(trace_id, prompt)
            role_system = VLM_AUTOTUNE_SYSTEM
            entry = _role_start(trace, "autotune", role_system, user_text)
            _role_done(trace, entry, reply, settings)
            trace["status"] = "done"
            trace["duration_ms"] = int((time.monotonic() - started) * 1000)
            trace["final_prompt"] = _compose_prompt(prompt, {
                "editing_plan": settings.get("rationale") or "", "visual_prompt": "", "analyst": {},
                "preserve": [], "avoid": [], "style": "realistic", "denoise": settings.get("denoise")},
                False, _clean_options(body.get("options") if isinstance(body.get("options"), dict) else {}))
            _trace_store(trace)
            settings["analysis_id"] = trace_id
            settings["trace"] = trace
        except Exception:
            pass
    except ValueError as error:
        return web.json_response({"error": str(error)}, status=400)
    except Exception as error:
        return web.json_response({"available": False, "error": str(error)}, status=502)
    return web.json_response({"available": True, **settings, "model": reply.get("model") or model,
                              "duration_ms": int((time.monotonic() - started) * 1000)},
                             headers=_RECORD_HEADERS)


# --------------------------------------------------------------------------- #
# v1.0.3: prompt recipes and privacy purge
# --------------------------------------------------------------------------- #

@PromptServer.instance.routes.get("/mobile/recipes")
async def mobile_recipes(request):
    """One-tap presets derived from the highest-scoring runs in the local journal."""
    try:
        minimum = float(request.query.get("min_score", 80))
    except (TypeError, ValueError):
        minimum = 80.0
    try:
        limit = max(1, min(40, int(request.query.get("limit", 20))))
    except (TypeError, ValueError):
        limit = 20
    items = []
    seen = set()
    for entry in _JOURNAL.list(kind="run", limit=400):
        if entry.get("prompt") == "[hidden by privacy setting]":
            continue
        review = entry.get("review") or {}
        score = review.get("score")
        if not isinstance(score, (int, float)) or score < minimum:
            continue
        prompt = (_clean_text(entry.get("prompt"), 2000) or "").strip()
        if not prompt:
            continue
        stored = entry.get("settings") or {}
        denoise = stored.get("denoise")
        key = (prompt[:160], round(float(denoise), 3) if isinstance(denoise, (int, float)) else None,
               bool(stored.get("structure")))
        if key in seen:
            continue
        seen.add(key)
        items.append({
            "prompt": prompt,
            "denoise": max(20, min(100, round((float(denoise) if isinstance(denoise, (int, float)) else 0.7) * 100))),
            "structure": bool(stored.get("structure")),
            "subject": bool(stored.get("subject")),
            "resolution": stored.get("resolution"),
            "speed": stored.get("profile") or "balanced",
            "score": round(float(score)),
            "verdict": review.get("verdict"),
            "prompt_id": entry.get("prompt_id"),
            "timestamp": entry.get("timestamp"),
        })
        if len(items) >= limit:
            break
    return _record_response({"available": True, "recipes": items, "min_score": minimum})


@PromptServer.instance.routes.post("/mobile/privacy/purge")
async def mobile_privacy_purge(request):
    """Delete local history and editor temp files. The browser clears its own storage."""
    try:
        body = await _small_json(request)
    except ValueError:
        body = {}
    scope = str(body.get("scope") or "all")
    result = {"scope": scope}
    if scope in ("all", "journal"):
        _JOURNAL.clear()
        result["journal"] = True
    if scope in ("all", "reports"):
        _REPORTS.clear()
        result["reports"] = True
    if scope in ("all", "temp") or body.get("temp") is True:
        try:
            from . import tools as _tools
            loop = asyncio.get_running_loop()
            result["temp"] = await loop.run_in_executor(None, _tools.cleanup_temp, 0.0)
        except Exception as error:
            result["temp"] = {"error": type(error).__name__}
    return _record_response(result)


try:  # Optional tools must never break startup when a model is missing.
    from . import tools as _lcim_tools
    _lcim_tools.install()
except Exception as _tools_error:  # pragma: no cover
    logging.warning("LCIM optional tools unavailable: %s", _tools_error)

try:  # Album Engine: batch skip / hard stop / ZIP. Routes only, no models.
    from . import batch as _lcim_batch
    _lcim_batch.install()
except Exception as _batch_error:  # pragma: no cover
    logging.warning("LCIM batch controls unavailable: %s", _batch_error)

try:  # Prompt & knowledge module library + opt-in web reference harvester.
    from . import knowledge as _lcim_knowledge
    _lcim_knowledge.install()
except Exception as _knowledge_error:  # pragma: no cover
    logging.warning("LCIM knowledge library unavailable: %s", _knowledge_error)

try:  # Storage inventory & permanent cleanup (reuses the journal/report stores).
    from . import storage as _lcim_storage

    def _lcim_reset_ram():
        with _traces_lock:
            _traces.clear()

    _lcim_storage.install(journal=_JOURNAL, reports=_REPORTS, reset_ram=_lcim_reset_ram)
except Exception as _storage_error:  # pragma: no cover
    logging.warning("LCIM storage inventory unavailable: %s", _storage_error)

try:  # Auth guard goes first in the chain; must be registered before app start.
    security.install()
except Exception as _security_error:  # pragma: no cover
    logging.warning("LCIM auth guard unavailable: %s", _security_error)


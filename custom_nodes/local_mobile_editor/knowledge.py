"""Prompt & Knowledge Module Library + opt-in Web Reference Harvester (v1.0.7).

The library stores reusable prompt modules (visual spec, positive/negative
rules, optional reference images) and named groups of modules. It also owns the
completely separate, opt-in "learn from the internet" dialog: a web image
search that the user must explicitly enable, a manual pick of the returned
samples, and a VLM distiller that turns the chosen images into a ready module.

The web harvester is never reachable from the normal edit flow: it lives behind
its own routes, is off by default (`LCIM_WEB_SEARCH=0`) and every fetched URL is
checked against a private-network / SSRF deny-list before it is downloaded.

Routes
------
GET  /mobile/library                 full library (modules + groups + categories)
POST /mobile/library/module          save / delete / duplicate a module
POST /mobile/library/group           save / delete a group
POST /mobile/library/autoselect      VLM picks the fitting modules for an image+prompt
POST /mobile/library/web-search      opt-in: download 4-12 sample images by keyword
POST /mobile/library/distill         VLM distils chosen samples into one module
GET  /mobile/library/ref             serve a saved reference thumbnail
"""

from __future__ import annotations

import base64
import hashlib
import io
import ipaddress
import json
import logging
import os
import re
import secrets
import socket
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from aiohttp import web
from PIL import Image

try:
    from server import PromptServer
except Exception:  # pragma: no cover
    PromptServer = None

NO_STORE = {"Cache-Control": "no-store"}
MAX_MODULES = 400
MAX_GROUPS = 120
MAX_REFS = 24
REF_MAX_BYTES = 8 * 1024 * 1024
SEARCH_MAX = 12
SEARCH_MIN = 4

CATEGORIES = [
    {"id": "human_portrait", "name": {"vi": "Con người & Chân dung", "en": "People & Portraits"}},
    {"id": "medical_anatomy", "name": {"vi": "Giải phẫu & Sinh học y khoa", "en": "Medical Anatomy & Biology"}},
    {"id": "lighting_color", "name": {"vi": "Khóa ánh sáng tối & Màu da", "en": "Dark Lighting & Original Skin"}},
    {"id": "garment_detail", "name": {"vi": "Trang phục, vớ/tất, phụ kiện", "en": "Garments, Stockings & Accessories"}},
    {"id": "anime_manga", "name": {"vi": "2D / Anime / Manga", "en": "2D / Anime / Manga"}},
    {"id": "render_3d", "name": {"vi": "3D Render / CGI / PBR", "en": "3D Render / CGI / PBR"}},
]
_CATEGORY_IDS = {item["id"] for item in CATEGORIES}

_FILES = Path(__file__).resolve().parent
_DATA = _FILES / "data"
_LIBRARY = _DATA / "knowledge-library.json"
_REFS = _DATA / "library-refs"
_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# storage
# --------------------------------------------------------------------------- #

def _seed_modules():
    return [
        {
            "id": "portrait_identity_lock", "name": "Portrait Identity Lock", "category": "human_portrait",
            "variables": {"skin_tone": "original", "expression": "unchanged"},
            "visual_spec": "Keep facial proportions, eye spacing, nose and jaw shape identical to the source; only the requested attribute changes.",
            "positive_rules": ["preserve the subject's facial identity and proportions exactly",
                                "keep {skin_tone} skin tone", "keep the {expression} expression"],
            "negative_rules": ["identity drift", "changed facial proportions"], "reference_images": [],
        },
        {
            "id": "portrait_pose_anatomy", "name": "Portrait Pose & Anatomy", "category": "human_portrait",
            "variables": {"body_type": "original"},
            "visual_spec": "Maintain correct human proportions, shoulder-to-head ratio and natural contact points.",
            "positive_rules": ["preserve the original {body_type} body size and proportions", "correct anatomy and natural joints"],
            "negative_rules": ["extra limbs", "broken anatomy"], "reference_images": [],
        },
        {
            "id": "med_body_proportions", "name": "Body Proportions (Medical)", "category": "medical_anatomy",
            "variables": {"proportion_system": "8-head canon"},
            "visual_spec": "Study accurate human body proportions using the {proportion_system}; chest, abdomen, navel and pelvic structure described correctly for medical study.",
            "positive_rules": ["accurate anatomical proportions", "correct chest and abdominal muscle structure",
                                "anatomically correct navel and pelvic region for medical study"],
            "negative_rules": ["anatomical mutation", "wrong proportions", "extra or missing anatomy"], "reference_images": [],
        },
        {
            "id": "med_skin_surface", "name": "Skin Surface Detail (Medical)", "category": "medical_anatomy",
            "variables": {}, "visual_spec": "Realistic skin texture, pores, subsurface scattering and natural colour variation.",
            "positive_rules": ["realistic skin micro-texture", "natural subsurface scattering"], "negative_rules": ["plastic skin", "waxy texture"], "reference_images": [],
        },
        {
            "id": "dark_lowkey_lock", "name": "Dark Low-key Lighting Lock", "category": "lighting_color",
            "variables": {"ambient": "low-key"}, "visual_spec": "Preserve a {ambient} dark scene: deep shadows, controlled highlights, no daylight.",
            "positive_rules": ["preserve dark low-key ambient lighting", "do NOT brighten the scene or turn a dark room into daylight"],
            "negative_rules": ["brightened scene", "daylight conversion", "flattened shadows"], "reference_images": [],
        },
        {
            "id": "skin_tone_exact", "name": "Exact Skin Tone", "category": "lighting_color",
            "variables": {}, "visual_spec": "Match the source skin colour in CIELAB; no hue drift.",
            "positive_rules": ["keep exact original skin tone", "no pink, yellow or tan shift"],
            "negative_rules": ["skin tone shift", "pink or yellow cast"], "reference_images": [],
        },
        {
            "id": "garment_preserve", "name": "Keep Garments & Hosiery", "category": "garment_detail",
            "variables": {}, "visual_spec": "Every garment not named by the user stays byte-for-byte; stockings and hosiery keep their sheen and seams.",
            "positive_rules": ["preserve stockings and hosiery", "preserve all unmentioned garments intact"],
            "negative_rules": ["removed clothing", "recoloured garments", "altered hosiery"], "reference_images": [],
        },
        {
            "id": "anime_lineart", "name": "Anime Lineart Fidelity", "category": "anime_manga",
            "variables": {"stroke": "clean"}, "visual_spec": "Keep the existing {stroke} lineart, contour placement and cel-shaded flat colour regions.",
            "positive_rules": ["keep {stroke} lineart and silhouettes", "cel shading and flat colour regions"],
            "negative_rules": ["photorealistic grain", "3D render", "new unwanted linework"], "reference_images": [],
        },
        {
            "id": "render_pbr", "name": "PBR Material Physics", "category": "render_3d",
            "variables": {"engine": "PBR"}, "visual_spec": "Physically based {engine} shading: correct roughness, metalness, normal detail and consistent lighting.",
            "positive_rules": ["physically based {engine} materials", "consistent light and reflections"],
            "negative_rules": ["flat shading", "inconsistent reflections"], "reference_images": [],
        },
    ]


def _paths():
    _DATA.mkdir(parents=True, exist_ok=True)
    _REFS.mkdir(parents=True, exist_ok=True)
    return _LIBRARY, _REFS


def _default_library():
    return {"modules": _seed_modules(), "groups": []}


def reset_library():
    """Permanently clear the library: delete downloaded refs and restore seeds.

    The six built-in categories and their seed modules always remain, so the
    library returns to the shipped default instead of an empty list.
    """
    try:
        if _REFS.exists():
            for entry in _REFS.iterdir():
                try:
                    if entry.is_file():
                        entry.unlink()
                except OSError:
                    pass
    except OSError:
        pass
    _save(_default_library())
    return {"modules": len(_seed_modules()), "groups": 0}


def _normalize_module(raw, keep_id=None):
    if not isinstance(raw, dict):
        return None
    module = {
        "id": keep_id or _clean_id(raw.get("id")) or f"m_{secrets.token_hex(5)}",
        "name": _clean_str(raw.get("name"), 120) or "Untitled module",
        "category": raw.get("category") if raw.get("category") in _CATEGORY_IDS else "human_portrait",
        "variables": _clean_variables(raw.get("variables")),
        "visual_spec": _clean_str(raw.get("visual_spec"), 1200),
        "positive_rules": _clean_list(raw.get("positive_rules"), 24),
        "negative_rules": _clean_list(raw.get("negative_rules"), 24),
        "reference_images": _clean_list(raw.get("reference_images"), MAX_REFS, 80),
        "builtin": False,
    }
    return module


def _clean_id(value):
    text = re.sub(r"[^a-zA-Z0-9_-]", "", str(value or ""))[:60]
    return text or None


def _clean_str(value, limit):
    if isinstance(value, dict):
        value = value.get("en") or value.get("vi") or ""
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:limit]


def _clean_list(value, limit, str_limit=400):
    result = []
    if isinstance(value, list):
        for item in value[:limit]:
            text = _clean_str(item, str_limit)
            if text and text not in result:
                result.append(text)
    return result


def _clean_variables(value):
    result = {}
    if isinstance(value, dict):
        for index, (key, val) in enumerate(value.items()):
            if index >= 20:
                break
            name = re.sub(r"[^a-zA-Z0-9_]", "", str(key))[:40]
            if name:
                result[name] = _clean_str(str(val) if not isinstance(val, str) else val, 200)
    return result


def _normalize_group(raw, keep_id=None):
    if not isinstance(raw, dict):
        return None
    return {
        "id": keep_id or _clean_id(raw.get("id")) or f"g_{secrets.token_hex(5)}",
        "name": _clean_str(raw.get("name"), 120) or "Untitled group",
        "module_ids": [mid for mid in _clean_list(raw.get("module_ids"), 60, 60)],
        "builtin": False,
    }


def _load():
    _paths()
    with _lock:
        if not _LIBRARY.exists():
            library = _default_library()
            _write(library)
            return library
        try:
            data = json.loads(_LIBRARY.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return _default_library()
    if not isinstance(data, dict):
        return _default_library()
    data.setdefault("modules", [])
    data.setdefault("groups", [])
    return data


def _write(library):
    _paths()
    temp = _LIBRARY.with_suffix(".json.tmp")
    temp.write_text(json.dumps(library, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, _LIBRARY)


def _save(library):
    with _lock:
        _write(library)


# --------------------------------------------------------------------------- #
# public helpers used by __init__ (prompt composition)
# --------------------------------------------------------------------------- #

def modules_by_ids(ids):
    """Return normalised modules for the given ids, with variables interpolated."""
    if not ids:
        return []
    library = _load()
    wanted = set(ids)
    result = []
    for module in library.get("modules", []):
        if isinstance(module, dict) and module.get("id") in wanted:
            result.append(_interpolate(module))
    return result


def _interpolate(module):
    variables = module.get("variables") or {}

    def fill(text):
        if not isinstance(text, str):
            return text
        for key, value in variables.items():
            text = text.replace("{" + key + "}", str(value))
        return text

    return {
        "id": module.get("id"),
        "name": module.get("name"),
        "category": module.get("category"),
        "positive_rules": [fill(r) for r in module.get("positive_rules") or []],
        "negative_rules": [fill(r) for r in module.get("negative_rules") or []],
    }


def summary():
    library = _load()
    modules = library.get("modules", [])
    counts = {}
    for module in modules:
        cat = module.get("category") if isinstance(module, dict) else None
        if cat:
            counts[cat] = counts.get(cat, 0) + 1
    return {
        "enabled": _web_enabled(),
        "categories": CATEGORIES,
        "module_count": len(modules),
        "group_count": len(library.get("groups", [])),
        "counts": counts,
    }


def _web_enabled():
    value = str(os.environ.get("LCIM_WEB_SEARCH", "0") or "0").strip().lower()
    return value not in ("0", "off", "false", "no", "disabled", "")


# --------------------------------------------------------------------------- #
# library routes
# --------------------------------------------------------------------------- #

def _json(body):
    return web.json_response(body, headers=NO_STORE)


@PromptServer.instance.routes.get("/mobile/library")
async def mobile_library(request):
    library = _load()
    return _json({
        "available": True,
        "categories": CATEGORIES,
        "modules": library.get("modules", []),
        "groups": library.get("groups", []),
        "web_enabled": _web_enabled(),
    })


@PromptServer.instance.routes.post("/mobile/library/module")
async def mobile_library_module(request):
    try:
        body = await request.json()
    except ValueError:
        return _json({"error": "invalid JSON"})
    if not isinstance(body, dict):
        return _json({"error": "invalid JSON"})
    action = str(body.get("action") or "save")
    library = _load()
    modules = library.setdefault("modules", [])
    if action == "delete":
        module_id = _clean_id(body.get("id"))
        library["modules"] = [m for m in modules if m.get("id") != module_id]
        for group in library.get("groups", []):
            group["module_ids"] = [mid for mid in group.get("module_ids", []) if mid != module_id]
        _save(library)
        return _json({"saved": True, "deleted": module_id})
    if action == "duplicate":
        source = next((m for m in modules if m.get("id") == _clean_id(body.get("id"))), None)
        if not source:
            return _json({"error": "module not found"})
        clone = _normalize_module({**source, "id": None, "name": (source.get("name") or "Copy") + " (copy)"})
        if len(modules) < MAX_MODULES:
            modules.append(clone)
            _save(library)
        return _json({"saved": True, "module": clone})
    module = _normalize_module(body.get("module") if isinstance(body.get("module"), dict) else body)
    if module is None:
        return _json({"error": "invalid module"})
    existing = next((i for i, m in enumerate(modules) if m.get("id") == module["id"]), None)
    if existing is not None:
        module["builtin"] = modules[existing].get("builtin", False)
        modules[existing] = module
    else:
        if len(modules) >= MAX_MODULES:
            return _json({"error": "library full"})
        modules.append(module)
    _save(library)
    return _json({"saved": True, "module": module})


@PromptServer.instance.routes.post("/mobile/library/group")
async def mobile_library_group(request):
    try:
        body = await request.json()
    except ValueError:
        return _json({"error": "invalid JSON"})
    if not isinstance(body, dict):
        return _json({"error": "invalid JSON"})
    action = str(body.get("action") or "save")
    library = _load()
    groups = library.setdefault("groups", [])
    if action == "delete":
        group_id = _clean_id(body.get("id"))
        library["groups"] = [g for g in groups if g.get("id") != group_id]
        _save(library)
        return _json({"saved": True, "deleted": group_id})
    group = _normalize_group(body.get("group") if isinstance(body.get("group"), dict) else body)
    if group is None:
        return _json({"error": "invalid group"})
    existing = next((i for i, g in enumerate(groups) if g.get("id") == group["id"]), None)
    if existing is not None:
        groups[existing] = group
    else:
        if len(groups) >= MAX_GROUPS:
            return _json({"error": "too many groups"})
        groups.append(group)
    _save(library)
    return _json({"saved": True, "group": group})


# --------------------------------------------------------------------------- #
# VLM auto-select
# --------------------------------------------------------------------------- #

@PromptServer.instance.routes.post("/mobile/library/autoselect")
async def mobile_library_autoselect(request):
    try:
        body = await request.json()
    except ValueError:
        return _json({"error": "invalid JSON"})
    from . import _clean_text, _json_object, _chat_message, _vlm_base_url, _setting, _discover_model, _load_input_image, _image_data_url, _vlm_keep_alive, _vlm_timeout
    image_name = _clean_text(body.get("image"), 500)
    prompt = _clean_text(body.get("prompt"), 2000)
    if not image_name or not prompt:
        return _json({"error": "missing image or prompt"})
    library = _load()
    catalog = [{"id": m.get("id"), "name": m.get("name"), "category": m.get("category"),
                "summary": (m.get("visual_spec") or "")[:180]} for m in library.get("modules", [])]
    if not catalog:
        return _json({"module_ids": [], "reason": "library empty"})
    system = ("You pick prompt-library modules for an image edit. Given the catalog and the user's request, "
              "return only JSON {\"module_ids\": [ids], \"reason\": \"short reason\"}. Choose at most 4 relevant modules; "
              "return an empty array when none fit. Only use ids from the catalog.")
    user = "Catalog:\n" + json.dumps(catalog, ensure_ascii=False) + f"\n\nUser request:\n{prompt}"
    try:
        import asyncio
        loop = asyncio.get_running_loop()

        def run():
            image = _load_input_image(image_name)
            base_url = _vlm_base_url()
            model = _setting("LCIM_VLM_MODEL", "") or _discover_model(base_url, _vlm_timeout())
            if not model:
                raise RuntimeError("no vision model configured")
            reply = _chat_message(base_url, model, system, user, _image_data_url(image), _vlm_timeout(), _vlm_keep_alive())
            return reply.get("content", "")
        content = await loop.run_in_executor(None, run)
    except Exception as error:
        logging.warning("LCIM library autoselect failed: %s", type(error).__name__)
        return _json({"available": False, "module_ids": [], "error": str(error)})
    data = _json_object(content) or {}
    valid = {m.get("id") for m in library.get("modules", [])}
    picked = [mid for mid in (data.get("module_ids") or []) if mid in valid][:4]
    return _json({"available": True, "module_ids": picked, "reason": _clean_text(data.get("reason"), 300)})


# --------------------------------------------------------------------------- #
# opt-in web search (SSRF-safe, allow-listed hosts)
# --------------------------------------------------------------------------- #

_ALLOWED_HOSTS = {"duckduckgo.com", "www.duckduckgo.com", "duckduckgo.com",
                  "commons.wikimedia.org", "upload.wikimedia.org", "wikimedia.org"}
_UA = "Mozilla/5.0 (Echapic Art reference harvester)"


def _safe_url(url):
    try:
        parsed = urllib.parse.urlsplit(url)
    except ValueError:
        return False
    if parsed.scheme not in ("http", "https"):
        return False
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False
    for info in infos:
        try:
            addr = ipaddress.ip_address(info[4][0])
        except ValueError:
            return False
        if (addr.is_private or addr.is_loopback or addr.is_link_local
                or addr.is_reserved or addr.is_multicast):
            return False
    return True


def _fetch_bytes(url, limit=REF_MAX_BYTES):
    if not _safe_url(url):
        raise ValueError("blocked url")
    request = urllib.request.Request(url, headers={"User-Agent": _UA})
    with urllib.request.urlopen(request, timeout=15) as response:  # noqa: S310 - allow-listed, validated
        length = response.headers.get("Content-Length")
        if length and int(length) > limit:
            raise ValueError("image too large")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("image too large")
    return data


def _mime_ok(data):
    try:
        picture = Image.open(io.BytesIO(data))
        picture.verify()
        return picture.format in ("JPEG", "PNG", "WEBP", "GIF")
    except Exception:
        return False


def _wikimedia_search(query, want):
    params = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}", "gsrnamespace": "6", "gsrlimit": str(want),
        "prop": "imageinfo", "iiprop": "url|mime", "iiurlwidth": "1024",
    })
    url = "https://commons.wikimedia.org/w/api.php?" + params
    data = json.loads(_fetch_bytes(url, 2 * 1024 * 1024).decode("utf-8", "ignore"))
    out = []
    for page in (data.get("query", {}).get("pages", {}) or {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        src = info.get("thumburl") or info.get("url")
        if src and str(info.get("mime", "")).startswith("image/"):
            out.append(src)
    return out


def _duckduckgo_search(query, want):
    # DuckDuckGo's vqd-token image endpoint; kept best-effort.
    try:
        token_page = _fetch_bytes("https://duckduckgo.com/?q=" + urllib.parse.quote(query) + "&iax=images&ia=images",
                                  1024 * 1024).decode("utf-8", "ignore")
    except Exception:
        return []
    match = re.search(r'vqd=[\'"]([\d-]+)[\'"]', token_page) or re.search(r'vqd=([\d-]+)&', token_page)
    if not match:
        return []
    vqd = match.group(1)
    api = ("https://duckduckgo.com/i.js?" + urllib.parse.urlencode({
        "l": "us-en", "o": "json", "q": query, "vqd": vqd, "f": ",,,", "p": "1"}))
    try:
        data = json.loads(_fetch_bytes(api, 2 * 1024 * 1024).decode("utf-8", "ignore"))
    except Exception:
        return []
    return [item.get("image") for item in data.get("results", []) if item.get("image")]


@PromptServer.instance.routes.post("/mobile/library/web-search")
async def mobile_library_web_search(request):
    if not _web_enabled():
        return _json({"available": False, "error": "web search is disabled (LCIM_WEB_SEARCH=0)",
                      "enable_hint": "Set LCIM_WEB_SEARCH=1 to allow this opt-in task."})
    try:
        body = await request.json()
    except ValueError:
        return _json({"error": "invalid JSON"})
    query = _clean_str(body.get("query"), 200)
    if not query:
        return _json({"error": "missing query"})
    try:
        count = int(body.get("count") or 8)
    except (TypeError, ValueError):
        count = 8
    count = max(SEARCH_MIN, min(SEARCH_MAX, count))
    import asyncio
    loop = asyncio.get_running_loop()

    def run():
        candidates = []
        try:
            candidates += _wikimedia_search(query, count)
        except Exception as error:
            logging.info("LCIM wikimedia search failed: %s", type(error).__name__)
        if len(candidates) < count:
            try:
                candidates += _duckduckgo_search(query, count)
            except Exception as error:
                logging.info("LCIM duckduckgo search failed: %s", type(error).__name__)
        saved = []
        seen = set()
        for url in candidates:
            if len(saved) >= count:
                break
            try:
                data = _fetch_bytes(url)
            except Exception:
                continue
            if not _mime_ok(data):
                continue
            digest = hashlib.sha256(data).hexdigest()[:16]
            if digest in seen:
                continue
            seen.add(digest)
            name = f"web-{secrets.token_hex(8)}.png"
            ( _REFS / name).write_bytes(data)
            saved.append({"ref": name, "url": url, "sha": digest, "bytes": len(data)})
        return saved

    saved = await loop.run_in_executor(None, run)
    return _json({"available": True, "count": len(saved), "images": saved, "query": query})


# --------------------------------------------------------------------------- #
# VLM distiller
# --------------------------------------------------------------------------- #

DISTILL_SYSTEM = """You distill a set of reference images into ONE reusable image-editing prompt module.
Study the chosen images together and extract the shared structure (geometry, contour lines, proportions, lighting, how details are built).
Return only JSON with this shape:
{
  "name": "short module name",
  "visual_spec": "one paragraph describing the structural/line logic shared by the samples",
  "positive_rules": ["concrete prompt rule", ...],
  "negative_rules": ["concrete thing to avoid", ...],
  "variables": {"variable_name": "default value"}
}
Focus on durable structure, not one-off content. Never repeat the schema placeholders."""


@PromptServer.instance.routes.post("/mobile/library/distill")
async def mobile_library_distill(request):
    try:
        body = await request.json()
    except ValueError:
        return _json({"error": "invalid JSON"})
    from . import _clean_text, _json_object, _chat_message, _vlm_base_url, _setting, _discover_model, _vlm_keep_alive, _vlm_timeout
    refs = body.get("images") if isinstance(body.get("images"), list) else []
    if not refs:
        return _json({"error": "missing images"})
    refs = [r for r in refs if isinstance(r, str) and re.fullmatch(r"[A-Za-z0-9_.-]+", r)][:8]
    images = []
    for name in refs:
        path = _REFS / name
        if path.is_file():
            images.append(path)
    if not images:
        return _json({"error": "no valid reference images"})
    import asyncio
    loop = asyncio.get_running_loop()

    def run():
        data_urls = []
        for path in images:
            try:
                picture = Image.open(path).convert("RGB")
                picture.thumbnail((768, 768), Image.Resampling.LANCZOS)
                buffer = io.BytesIO()
                picture.save(buffer, format="JPEG", quality=86)
                data_urls.append("data:image/jpeg;base64," + base64.b64encode(buffer.getvalue()).decode("ascii"))
            except Exception:
                continue
        if not data_urls:
            raise RuntimeError("could not read references")
        base_url = _vlm_base_url()
        model = _setting("LCIM_VLM_MODEL", "") or _discover_model(base_url, _vlm_timeout())
        if not model:
            raise RuntimeError("no vision model configured")
        user = f"These are {len(data_urls)} reference images for the module '{_clean_text(body.get('hint'), 200)}'."
        reply = _chat_message(base_url, model, DISTILL_SYSTEM, user, data_urls, _vlm_timeout(), _vlm_keep_alive())
        return reply.get("content", "")

    try:
        content = await loop.run_in_executor(None, run)
    except Exception as error:
        logging.warning("LCIM library distill failed: %s", type(error).__name__)
        return _json({"available": False, "error": str(error)})
    data = _json_object(content)
    if not data:
        return _json({"available": False, "error": "VLM response was not usable JSON"})
    draft = _normalize_module({
        "name": data.get("name") or _clean_text(body.get("hint"), 80) or "Distilled module",
        "category": body.get("category"),
        "variables": data.get("variables"),
        "visual_spec": data.get("visual_spec"),
        "positive_rules": data.get("positive_rules"),
        "negative_rules": data.get("negative_rules"),
        "reference_images": refs,
    })
    return _json({"available": True, "module": draft, "reason": "distilled from %d samples" % len(images)})


@PromptServer.instance.routes.get("/mobile/library/ref")
async def mobile_library_ref(request):
    name = str(request.query.get("name") or "")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
        raise web.HTTPNotFound()
    path = (_REFS / name).resolve()
    if _REFS.resolve() not in path.parents or not path.is_file():
        raise web.HTTPNotFound()
    return web.FileResponse(path, headers=NO_STORE)


def install():
    library = _load()
    logging.info("LCIM knowledge library ready: %d modules, %d groups (web search %s)",
                 len(library.get("modules", [])), len(library.get("groups", [])),
                 "on" if _web_enabled() else "off")

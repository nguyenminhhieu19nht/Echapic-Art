"""Bounded local records for the editor. One process owns each JSONL file."""

import copy
from collections import OrderedDict
from datetime import datetime, timezone
import json
import logging
import math
import os
from pathlib import Path
import re
import tempfile
import threading
import uuid


REPORT_CATEGORIES = {
    "anatomy_extra_limbs": {"label": "Thừa tay chân", "description": "Xuất hiện chi thừa hoặc bị nhân đôi."},
    "anatomy_distorted_body": {"label": "Cơ thể biến dạng", "description": "Hình dáng hoặc tỷ lệ cơ thể sai ngoài ý muốn."},
    "clothing_through_body": {"label": "Quần áo xuyên cơ thể", "description": "Vải xuyên qua da, cơ thể hoặc lớp trang phục khác."},
    "clothing_wrong_style": {"label": "Sai kiểu trang phục", "description": "Kiểu dáng trang phục không đúng yêu cầu."},
    "face_identity_changed": {"label": "Thay đổi danh tính khuôn mặt", "description": "Khuôn mặt không còn giống chủ thể gốc."},
    "hands_broken": {"label": "Lỗi bàn tay", "description": "Bàn tay hoặc ngón tay bị gãy, dính hoặc biến dạng."},
    "pose_changed": {"label": "Sai tư thế", "description": "Tư thế của chủ thể thay đổi ngoài ý muốn."},
    "background_unwanted_change": {"label": "Nền thay đổi ngoài ý muốn", "description": "Chi tiết nền cần giữ đã bị thay thế hoặc mất."},
    "prompt_ignored": {"label": "Bỏ qua yêu cầu", "description": "Thay đổi được yêu cầu không xuất hiện hoặc bị làm sai."},
    "artifact_blur": {"label": "Mờ hoặc mất chi tiết", "description": "Xuất hiện vùng mờ hoặc nhòe không có trong ảnh gốc."},
    "artifact_seams": {"label": "Lộ viền ghép", "description": "Có đường nối, viền sáng hoặc ranh giới ghép rõ."},
    "color_mismatch": {"label": "Sai lệch màu sắc", "description": "Màu không khớp yêu cầu hoặc vùng lân cận."},
    "lighting_inconsistent": {"label": "Ánh sáng không nhất quán", "description": "Hướng sáng, bóng đổ hoặc độ sáng không ăn khớp."},
    "text_logo_broken": {"label": "Lỗi chữ hoặc logo", "description": "Chữ hoặc logo bị méo, mất hoặc khó đọc hơn."},
    "other": {"label": "Khác", "description": "Vấn đề chưa có trong các mục trên."},
}
REPORT_STATUSES = {"reported", "triaged", "applied", "rejected"}
SEVERITIES = {"low", "medium", "high", "critical"}
_IMAGE_URL = re.compile(r"data\s*:\s*image/[^,\s]*,\s*[^\s\"'<>]+", re.I)
# Also discard conspicuously long bare base64 tokens in otherwise free text.
_BASE64 = re.compile(r"(?<![\w+/])[A-Za-z0-9+/_-]{128,}={0,2}(?![\w+/])")


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def int_env(name, default, minimum=1):
    try:
        return max(minimum, int(os.environ.get(name, default)))
    except ValueError:
        return default


def public_text(value, limit):
    if not isinstance(value, str):
        return ""
    value = _IMAGE_URL.sub("[image omitted]", value)
    value = _BASE64.sub("[data omitted]", value)
    return value[:limit].encode("utf-8", errors="replace").decode("utf-8")


def number(value, low, high, default=None):
    if isinstance(value, bool):
        return default
    try:
        value = float(value)
    except (ValueError, TypeError, OverflowError):
        return default
    return min(high, max(low, value)) if math.isfinite(value) else default


def new_record(kind, prompt_id="", record_id=None):
    return {"id": record_id or str(uuid.uuid4()), "kind": kind,
            "timestamp": utc_now(), "prompt_id": public_text(prompt_id, 80)}


def _line(record):
    return (json.dumps(record, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


class BoundedRecords:
    """Atomic snapshots, oldest-first on disk. No partial lines become visible.

    The lock covers load, read and read/modify/write. A failed write leaves both
    the last committed memory snapshot and the on-disk file untouched.
    """

    def __init__(self, path, max_bytes, max_entries):
        self.path = path
        self.max_bytes = max_bytes
        self.max_entries = max_entries
        self._lock = threading.Lock()
        self._entries = None
        self._dropped = 0

    def config(self):
        return {"path": str(self.path), "max_bytes": self.max_bytes, "max_entries": self.max_entries}

    def _header(self, count, dropped):
        return _line({"kind": "header", "version": 1, "entries": count, "dropped": dropped})

    def _load(self):
        if self._entries is not None:
            return
        entries = OrderedDict()
        dropped = size = 0
        try:
            with self.path.open("rb") as file:
                while raw := file.readline(self.max_bytes + 1):
                    if not raw.endswith(b"\n"):
                        if len(raw) <= self.max_bytes:
                            break  # Incomplete tail.
                        while raw and not raw.endswith(b"\n"):
                            raw = file.readline(self.max_bytes + 1)
                        continue
                    try:
                        entry = json.loads(raw)
                    except (ValueError, RecursionError):
                        continue
                    if not isinstance(entry, dict):
                        continue
                    if entry.get("kind") == "header" and not entries:
                        value = entry.get("dropped", 0)
                        dropped = value if type(value) is int and 0 <= value <= 10**18 else 0
                    elif isinstance(entry.get("id"), str):
                        old = entries.pop(entry["id"], None)
                        size += len(raw) - (len(old[1]) if old else 0)
                        entries[entry["id"]] = (entry, raw)
                        while len(entries) > self.max_entries or size + len(self._header(len(entries), dropped)) > self.max_bytes:
                            _, (_, line) = entries.popitem(last=False)
                            size -= len(line)
                            dropped += 1
        except FileNotFoundError:
            pass
        self._entries = entries
        self._dropped = dropped

    def list(self, *, limit=None, **filters):
        with self._lock:
            self._load()
            matches = []
            for entry, _ in reversed(self._entries.values()):
                if all(entry.get(key) == value for key, value in filters.items() if value):
                    matches.append(copy.deepcopy(entry))
                    if limit is not None and len(matches) >= limit:
                        break
            return matches

    def get(self, record_id):
        with self._lock:
            self._load()
            entry = self._entries.get(record_id)
            return copy.deepcopy(entry[0]) if entry else None

    def put(self, entry):
        return self.update(entry["id"], lambda _: entry)

    def clear(self):
        """Drop every record and rewrite an empty file with a fresh header."""
        with self._lock:
            self._load()
            self._entries = OrderedDict()
            self._dropped = 0
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.path.parent, prefix=self.path.name + ".",
                                                 suffix=".tmp", delete=False) as file:
                    temp = Path(file.name)
                    file.write(self._header(0, 0))
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temp, self.path)
            except OSError:
                logging.warning("LCIM could not clear %s", self.path.name)
            finally:
                if temp is not None:
                    try:
                        temp.unlink(missing_ok=True)
                    except OSError:
                        pass

    def update(self, record_id, change):
        with self._lock:
            self._load()
            old = self._entries.get(record_id)
            entry = change(copy.deepcopy(old[0]) if old else None)
            if entry is None:
                return None
            raw = _line(entry)
            if old and raw == old[1]:
                return entry
            if len(raw) + len(self._header(1, self._dropped + len(self._entries))) > self.max_bytes:
                raise ValueError("record exceeds configured store capacity")
            entries = self._entries.copy()
            entries[record_id] = (copy.deepcopy(entry), raw)
            size = sum(len(line) for _, line in entries.values())
            dropped = self._dropped
            # Retention is by creation order; updates do not make old reports new.
            while len(entries) > self.max_entries or size + len(self._header(len(entries), dropped)) > self.max_bytes:
                _, (_, line) = entries.popitem(last=False)
                size -= len(line)
                dropped += 1
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = None
            try:
                with tempfile.NamedTemporaryFile(dir=self.path.parent, prefix=self.path.name + ".",
                                                 suffix=".tmp", delete=False) as file:
                    temp = Path(file.name)
                    file.write(self._header(len(entries), dropped))
                    for _, line in entries.values():
                        file.write(line)
                    file.flush()
                    os.fsync(file.fileno())
                os.replace(temp, self.path)
            finally:
                if temp is not None:
                    try:
                        temp.unlink(missing_ok=True)
                    except OSError:
                        logging.warning("LCIM could not clean up a records temporary file")
            self._entries = entries
            self._dropped = dropped
            return entry if record_id in entries else None


def open_store(prefix, name, default_bytes, default_entries):
    default_path = Path(__file__).resolve().parent / "data" / name
    path = Path(os.environ.get(prefix + "_PATH", "").strip() or default_path).expanduser().absolute()
    return BoundedRecords(path, int_env(prefix + "_MAX_BYTES", default_bytes, 128),
                          int_env(prefix + "_MAX_ENTRIES", default_entries))

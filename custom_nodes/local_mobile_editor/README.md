# Echapic Art — `local_mobile_editor`

> Version **1.0.6** (2026-12-08). This custom node serves the `/mobile` PWA (alias `/editor`) and the JSON routes used by the editor. Its core service is local, private **image-to-image** editing; SAM 3.1, BiRefNet, Text-to-Image and the VLM are supporting tools. v1.0.6 adds the **Album Engine**: batch skip/hard-stop and a server-side ZIP. Two opt-in locks (Token Lock, Password Lock) are off by default.

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文)

---

## English

### What this node does

This node serves local, private **image-to-image** editing as the core service; SAM 3.1, BiRefNet, Text-to-Image and the VLM are supporting tools.

- Serves the responsive PWA: `index.html`, `app.js`, `style.css`, `zh.js`, `sw.js`, `manifest.webmanifest`, icons.
- Builds the Qwen Image 2.1 graph and adds the `LcimSmartQwenImage21` and `LcimEmptyQwenLatent` nodes.
- Adds VLM analysis, forecast, autotune, review, reports, recipes and the run journal.
- Adds SAM 3.1 mask, BiRefNet cutout, VRAM release, maintenance cleanup and privacy purge routes.
- Adds the Album Engine routes: batch skip/hard-stop (`/mobile/batch-control`), the album registry (`/mobile/batch-album`) and the streaming ZIP (`/mobile/batch-zip`).
- Keeps records in `data/` (ignored by Git): `run-journal.jsonl`, `reports.jsonl`.
- Adds opt-in Token Lock and Password Lock routes (`/mobile/security/*`), with `auth-config.json` and `auth-token.txt` in `data/`. Both locks are off by default; `Reset-Auth.bat` deletes the config.

### Routes

| Method | Route | Purpose |
|---|---|---|
| GET | `/mobile`, `/editor` | PWA |
| GET | `/mobile/config` | Version, VLM state, tools, hardware, presets, ControlNet readiness |
| GET | `/mobile/auth/status` | Public lock state for the gate |
| GET | `/mobile/security/token-info` | Token and lock state (authenticated or locks off) |
| POST | `/mobile/security/auth` | Toggle Token Lock / Password Lock |
| GET/POST | `/mobile/security/passwords*` | List, add, update, delete passwords |
| POST | `/mobile/security/unlock` | Password → short-lived session token |
| GET | `/mobile/security/recovery` | Token state and password names for the recovery card |
| GET | `/mobile/tools` | SAM/BiRefNet/ControlNet availability |
| GET | `/mobile/hardware` | VRAM tier |
| GET | `/mobile/recipes` | High-scoring journal runs |
| POST | `/mobile/sam-mask` | SAM 3.1 point prompt → mask PNG |
| POST | `/mobile/background-cutout` | BiRefNet remove background → mask PNG |
| POST | `/mobile/vlm-analyze` | Three-role analysis + final prompt |
| POST | `/mobile/vlm-forecast` | One-call preflight forecast |
| POST | `/mobile/vlm-autotune` | Choose denoise/resolution/speed/locks |
| POST | `/mobile/vlm-review` | Anatomy/fidelity/artifact review |
| POST | `/mobile/report` | Issue report |
| GET | `/mobile/reports/summary` | Category counts and suggestions |
| POST | `/mobile/vram/release` | Ollama `keep_alive: 0`, empty cache |
| POST | `/mobile/maintenance/cleanup` | Delete editor temp files |
| POST | `/mobile/privacy/purge` | Delete journal, reports and temp files |
| POST | `/mobile/batch-control` | `skip` one prompt or `hard_stop` the whole album |
| POST | `/mobile/batch-album` | Register an album's image refs, return a token |
| GET | `/mobile/batch-zip` | Stream the registered album as one ZIP |

### Client behaviour that matters

- **Four editing modes**: Manual (`M`), Direct (`D`), Automatic (`A`), Text-to-Image (`T`). T hides the source/mask cards and shows the ratio inline; after the draft the tab switches to Manual.
- **Mask drafts**: painted regions are saved to IndexedDB under `tab.id:image-fingerprint`, debounced 0.7 s, restored on reload, deleted on image change/clear/disable.
- **Album Engine**: in Separate edits one tab holds an album. Files live in IndexedDB (`album-files`), thumbnails are lazy 128 px, a sliding/wave window of 4/8/16 runs jobs, uploads happen per job and temp files are cleaned per image. One tap skips the current image; two taps hard-stop the album.
- **App background**: an image/GIF is stored as a Blob in IndexedDB (`qwen-editor-app-bg-v1`), with opacity, blur, readability overlay, fit, X/Y offset, zoom/crop, position and scroll. It is never uploaded.
- **Forecast** is debounced 1.6 s and keyed by image URL, prompt, mask version and settings; it is cancelled on submit/tab switch.
- **Colour fidelity** runs client-side: original pixels outside the mask + CIELAB Reinhard match on a/b + optional chroma/luminosity blend. The result uses a blob `displayUrl`, so the session snapshot is not bloated.
- **Mask/split/zoom** are canvas work; no extra server model.

### ControlNet Canny is locked

`tools.controlnet_ready` is `false` on ComfyUI 0.45.0. The graph path `Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` fails because `Wan21().process_in` uses 5D mean/std `[1,16,1,1,1]` on a 4D latent `[1,16,30,40]`; the subtraction broadcasts to `[16,16,30,40]` and raises `RuntimeError: expanded size ... 1 vs 16`. The client therefore keeps the v1.0.2 fallback: `VAEEncode` + low denoise + prompt. The model is still detected so it can be re-enabled when ComfyUI is fixed.

### Identity / PuLID

PuLID and InstantID are not available for Qwen Image 2.1 in ComfyUI 0.45.0. Only `PhotoMakerLoader`/`PhotoMakerEncode` exist, with no PhotoMaker model, and InstantID targets SDXL/InsightFace. Do not promise a face-lock; use reference images, prompts and the identity lock.

### Tests

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile __init__.py tools.py records.py
```

`test-ui.cjs` uses CDP port 9333 and fixture `test-fixtures/ui-fixture.png`; `test-editor.cjs` uses 9335 and runs 1280/393/320 px. Both mock `/prompt`, `/history`, `/queue`, VLM and forecast, and need a synced runtime with the server on port 8188.

### Local data

`data/run-journal.jsonl` and `data/reports.jsonl` are bounded and local. They can contain prompts and image references. `data/` is ignored by Git; do not commit it.

---

## Tiếng Việt

### Node này làm gì

Node này phục vụ **image-to-image cục bộ, riêng tư** làm dịch vụ cốt lõi; SAM 3.1, BiRefNet, Tạo ảnh từ văn bản và VLM là công cụ hỗ trợ.

- Phục vụ PWA responsive: `index.html`, `app.js`, `style.css`, `zh.js`, `sw.js`, `manifest.webmanifest`, icon.
- Dựng graph Qwen Image 2.1 và thêm node `LcimSmartQwenImage21`, `LcimEmptyQwenLatent`.
- Thêm phân tích VLM, dự đoán, autotune, đánh giá, báo cáo, kho công thức và nhật ký chạy.
- Thêm route SAM 3.1, BiRefNet, giải phóng VRAM, dọn file tạm và xóa dữ liệu riêng tư.
- Lưu records trong `data/` (đã ignore): `run-journal.jsonl`, `reports.jsonl`.

### Route

| Method | Route | Mục đích |
|---|---|---|
| GET | `/mobile`, `/editor` | PWA |
| GET | `/mobile/config` | Phiên bản, VLM, tools, phần cứng, preset, ControlNet |
| GET | `/mobile/tools` | Trạng thái SAM/BiRefNet/ControlNet |
| GET | `/mobile/hardware` | Phân tầng VRAM |
| GET | `/mobile/recipes` | Lượt chạy điểm cao |
| POST | `/mobile/sam-mask` | SAM 3.1 point prompt → mask PNG |
| POST | `/mobile/background-cutout` | BiRefNet → mask PNG |
| POST | `/mobile/vlm-analyze` | Phân tích 3 vai + prompt cuối |
| POST | `/mobile/vlm-forecast` | Dự đoán một call |
| POST | `/mobile/vlm-autotune` | Chọn denoise/độ phân giải/tốc độ/khóa |
| POST | `/mobile/vlm-review` | Đánh giá anatomy/fidelity/artifact |
| POST | `/mobile/report` | Báo cáo lỗi |
| GET | `/mobile/reports/summary` | Đếm nhóm và gợi ý |
| POST | `/mobile/vram/release` | Ollama `keep_alive: 0`, empty cache |
| POST | `/mobile/maintenance/cleanup` | Xóa file tạm |
| POST | `/mobile/privacy/purge` | Xóa nhật ký, báo cáo, file tạm |

### Hành vi client quan trọng

- **Bốn chế độ**: Thủ công (`M`), Trực tiếp (`D`), Tự động (`A`), Tạo từ văn bản (`T`). Chế độ `T` hiện tỷ lệ và prompt ngay trong form; sau khi có nháp, tab chuyển sang Thủ công.
- **Nháp mask**: lưu IndexedDB theo `tab.id:fingerprint ảnh`, debounce 0,7 s, khôi phục khi reload, xóa khi đổi ảnh/xóa mask/tắt setting.
- **Hình nền ứng dụng**: ảnh/GIF lưu Blob trong IndexedDB (`qwen-editor-app-bg-v1`), có độ mờ, làm mờ, lớp phủ, cách khớp, vị trí, cuộn; không upload.
- **Dự đoán** debounce 1,6 s, key theo URL ảnh, prompt, phiên bản mask và thiết lập; hủy khi submit/đổi tab.
- **Giữ màu** chạy phía client: pixel gốc ngoài mask + CIELAB Reinhard a/b + hòa trộn chroma/luminosity. Kết quả dùng blob `displayUrl`, không phình sessionStorage.

### ControlNet Canny đang khóa

`tools.controlnet_ready` là `false` trên ComfyUI 0.45.0. Đường `Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` lỗi vì `Wan21().process_in` dùng mean/std 5D `[1,16,1,1,1]` cho latent 4D `[1,16,30,40]`; phép trừ broadcast `[16,16,30,40]` và báo `RuntimeError: expanded size ... 1 vs 16`. Client giữ fallback v1.0.2: `VAEEncode` + denoise thấp + prompt. Model vẫn được nhận diện để bật lại khi ComfyUI sửa.

### Identity / PuLID

PuLID và InstantID không có cho Qwen Image 2.1 trong ComfyUI 0.45.0. Chỉ có `PhotoMakerLoader`/`PhotoMakerEncode`, không có model PhotoMaker; InstantID gắn SDXL/InsightFace. Đừng hứa face-lock; dùng ảnh tham chiếu, prompt và khóa chủ thể.

### Test

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile __init__.py tools.py records.py
```

`test-ui.cjs` dùng CDP 9333 và fixture `test-fixtures/ui-fixture.png`; `test-editor.cjs` dùng 9335, chạy 1280/393/320 px. Cả hai mock `/prompt`, `/history`, `/queue`, VLM, forecast và cần runtime đã sync, server cổng 8188.

### Dữ liệu cục bộ

`data/run-journal.jsonl` và `data/reports.jsonl` có giới hạn, lưu cục bộ, có thể chứa prompt và tham chiếu ảnh. `data/` đã ignore; không commit.

---

## 中文

### 这个节点做什么

本节点以**本机私密图像到图像**编辑为核心服务；SAM 3.1、BiRefNet、文字生成与 VLM 是辅助工具。

- 提供响应式 PWA：`index.html`、`app.js`、`style.css`、`zh.js`、`sw.js`、`manifest.webmanifest`、图标。
- 构建 Qwen Image 2.1 图，并加入 `LcimSmartQwenImage21`、`LcimEmptyQwenLatent` 节点。
- 增加 VLM 分析、预测、自动调参、评估、报告、提示词配方与运行日志。
- 增加 SAM 3.1、BiRefNet、显存释放、临时清理与隐私清除接口。
- 记录保存在 `data/`（已被 Git 忽略）：`run-journal.jsonl`、`reports.jsonl`。

### 接口

| 方法 | 接口 | 用途 |
|---|---|---|
| GET | `/mobile`, `/editor` | PWA |
| GET | `/mobile/config` | 版本、VLM、工具、硬件、预设、ControlNet 状态 |
| GET | `/mobile/tools` | SAM/BiRefNet/ControlNet 可用性 |
| GET | `/mobile/hardware` | 显存档位 |
| GET | `/mobile/recipes` | 高分运行 |
| POST | `/mobile/sam-mask` | SAM 3.1 点提示 → 遮罩 PNG |
| POST | `/mobile/background-cutout` | BiRefNet → 遮罩 PNG |
| POST | `/mobile/vlm-analyze` | 三角色分析 + 最终提示词 |
| POST | `/mobile/vlm-forecast` | 单次预测 |
| POST | `/mobile/vlm-autotune` | 选择 denoise/分辨率/速度/锁定 |
| POST | `/mobile/vlm-review` | anatomy/fidelity/artifact 评估 |
| POST | `/mobile/report` | 问题报告 |
| GET | `/mobile/reports/summary` | 分类统计与建议 |
| POST | `/mobile/vram/release` | Ollama `keep_alive: 0`，清空缓存 |
| POST | `/mobile/maintenance/cleanup` | 删除临时文件 |
| POST | `/mobile/privacy/purge` | 删除日志、报告、临时文件 |

### 重要客户端行为

- **四种模式**：手动（`M`）、直接（`D`）、自动（`A`）、文字生成（`C`）。`C` 打开文字生成对话框；生成初稿后标签切到手动。
- **遮罩草稿**：按 `tab.id:图片指纹` 存入 IndexedDB，0.7 秒防抖，刷新恢复，换图/清除/关闭设置时删除。
- **应用背景**：图片/GIF 以 Blob 存入 IndexedDB（`qwen-editor-app-bg-v1`），可调透明度、模糊、可读性遮罩、适配、位置、滚动；从不上传。
- **预测**：1.6 秒防抖，按图片 URL、提示词、遮罩版本与设置缓存；提交/切标签时取消。
- **颜色保真**：客户端合成遮罩外原始像素 + CIELAB Reinhard a/b + 可选色度/亮度混合；结果用 blob `displayUrl`，不塞满 sessionStorage。

### ControlNet Canny 已锁定

ComfyUI 0.45.0 上 `tools.controlnet_ready` 为 `false`。`Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` 失败，因为 `Wan21().process_in` 用 5D mean/std `[1,16,1,1,1]` 处理 4D latent `[1,16,30,40]`，广播成 `[16,16,30,40]`，触发 `RuntimeError: expanded size ... 1 vs 16`。客户端保留 v1.0.2 回退：`VAEEncode` + 低 denoise + 提示词。模型仍会被识别，便于上游修复后重新启用。

### 身份 / PuLID

ComfyUI 0.45.0 没有适用于 Qwen Image 2.1 的 PuLID/InstantID；只有 `PhotoMakerLoader`/`PhotoMakerEncode`，且缺少 PhotoMaker 模型；InstantID 依赖 SDXL/InsightFace。不要承诺 face-lock；使用参考图、提示词与主体锁定。

### 测试

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile __init__.py tools.py records.py
```

`test-ui.cjs` 使用 CDP 9333 与 `test-fixtures/ui-fixture.png`；`test-editor.cjs` 使用 9335，运行 1280/393/320 px。两者都 mock `/prompt`、`/history`、`/queue`、VLM 与预测，需要已同步的运行时和 8188 端口服务器。

### 本地数据

`data/run-journal.jsonl` 与 `data/reports.jsonl` 有大小限制、仅本地保存，可能包含提示词与图片引用。`data/` 已被忽略，不要提交。
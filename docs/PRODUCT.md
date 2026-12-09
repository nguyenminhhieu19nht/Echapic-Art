# Echapic Art — Product Guide

**Version 1.0.7 · 2026-12-09**

This is the detailed product document. For a quick scan, start with [`../README.md`](../README.md). For installation, see [`SETUP.md`](SETUP.md); for the feature/settings reference, [`FEATURES.md`](FEATURES.md); for screenshots, [`UI.md`](UI.md).

**v1.0.7 highlights.** A stable album queue (serialized, retrying uploads; independent Blob copies), a Classic-vs-Album run mode whose window defaults to 2 for 6 GB VRAM, a **Clear all** source button, dark-lighting / skin-tone / garment locks, a structural line-blueprint lock (Canny reference, not ControlNet), boundary-ring mask colour harmony, a **prompt & knowledge module library** with groups and six built-in categories, an **opt-in web reference distiller** (off by default, SSRF-blocked), and UI/UX fixes (hide-all when progress is hidden, no hard-stop icon, VLM reasoning reload with *Analyze VLM now*, no-ZIP photo download, result zoom/pan, compact Split toggle).

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文)

---

## English

### 1. What Echapic Art is

Echapic Art is a local, private **image-to-image** photo editor for Windows. Its core service is editing an image you already have: keep the subject's identity and fine detail, paint a region to inpaint, expand the frame to outpaint, and match colour in CIELAB so the result blends into the original. The editor, the image model and the records run on your own PC. It is built around three parts:

1. **ComfyUI** — the local inference server. It loads Qwen Image 2.1 and executes the graph the editor builds.
2. **`local_mobile_editor` custom node** — serves `/mobile` (alias `/editor`), adds VLM analysis, forecasting, review, reports, recipes, privacy routes and the run journal.
3. **A PWA** — one responsive interface for desktop, Android and iOS, installable to the home screen.

SAM 3.1 (object selection), BiRefNet (background cutout), Text-to-Image (`T` mode) and the VLM planner are **supporting tools** around the image-to-image core. The name combines **E**dit · **Cha**nge · **Pic**ture · **Art**. The product is designed for people who want natural-language image editing without uploading photos to a cloud service, and who accept the trade-off of running a 6–20 GB model on their own GPU.

### 2. Design principles

| Principle | What it means in the product |
|---|---|
| **Intent-driven UI** | Ask for the result in words; the app translates that into a mask, strength, prompt and plan. |
| **Progressive disclosure** | Four compact tool buttons open bottom sheets; rarely used settings live in Settings. |
| **Calm technology** | One job at a time per tab, visible progress, a Stop button, no surprise background work. |
| **Transparent AI** | The VLM reasoning, the final prompt and the forecast are readable before and after a run. |
| **Local by default** | No cloud image API; phone access is a private tailnet link to your PC. |
| **Recoverable** | Tabs, pending jobs and mask drafts survive a reload; a crash does not silently lose work. |

### 3. Architecture

```text
Phone / desktop browser
        │  HTTPS inside the tailnet (Tailscale Serve)
        ▼
ComfyUI on 127.0.0.1:8188
  ├─ /mobile, /editor          PWA (index.html, app.js, style.css, zh.js)
  ├─ /mobile/*                 JSON routes from local_mobile_editor
  ├─ /prompt, /history, /queue ComfyUI core
  └─ custom node               LcimSmartQwenImage21 + LcimEmptyQwenLatent
        │
        ├─ models/               Qwen 2.1, VAE, Qwen3-VL, SAM 3.1, BiRefNet, ControlNet
        ├─ input/                uploads prepared by the client
        ├─ output/               rendered results
        └─ custom_nodes/local_mobile_editor/data/
                                 run-journal.jsonl, reports.jsonl (ignored by git)
```

The client builds the graph. With a mask or outpainting it prepares a correctly sized image and a red-channel mask, uploads both, and adds `LoadImageMask` (20), `VAEEncode` (21) and `SetLatentNoiseMask` (22). The sampler becomes a `KSampler` with the chosen denoise. Without a mask it keeps the original Qwen reference path.

### 4. Editing modes

| Mode | Badge | Pipeline | Best for |
|---|---|---|---|
| **Manual** | M | Mask, SAM, outpainting, background, forecast, VLM debate, approval | Precise, high-value edits |
| **Direct** | D | Image + prompt + settings only | You already know the prompt and settings |
| **Automatic** | A | `/mobile/vlm-autotune` chooses denoise, resolution, speed, locks and preset | You want the app to propose settings |
| **Text-to-Image** | T | Blank canvas → `LcimEmptyQwenLatent` → Qwen draft → switches to Manual | Starting without a source photo |

The mode badge is the only place to switch. Text-to-Image is deliberately inside this list, not a separate button, so the interface has one mental model: **what am I doing with this tab?**

### 5. Feature reference

#### 5.1 Source images and references

- Add several images at once or incrementally; paste from the clipboard.
- The first image is the main image and sets the output aspect ratio.
- Extra images become references; reference groups can carry their own positive/negative prompt.
- Above 16 image inputs, the client builds labeled contact sheets; fine detail can be lost.
- Source thumbnails open a full-screen viewer.

#### 5.2 Region tools

- **Brush**, **Eraser**, **Hand**, undo/redo, clear paint.
- **Tap region** — local colour flood fill with adjustable tolerance.
- **Object (SAM)** — sends a point prompt to SAM 3.1 and receives a real segmentation mask. A second tap adds a part; Erase removes extra area.
- **Magnetic edge** — snaps a stroke to the nearest strong colour/clothing edge.
- **Shrink / Expand** — adjusts the painted region by a few pixels and reports coverage.
- **Protect painted area** — edits only outside the mask.
- **Offset cursor** — draws about 34 px above the finger on phones.
- **Zoom/pan** — pinch, `+ / −`, Hand tool, double-tap reset.

#### 5.3 Strength and colour

- Denoise 20–100% with slider, numeric input and 35/55/75/100 presets.
- Effective floor: 0.35 without a mask, 0.20 with a mask/outpaint, to avoid “15 minutes, same image”.
- **Structure lock** and **identity lock** add preserve instructions.
- **Keep original palette** blends original pixels outside the mask, matches CIELAB Reinhard on the a/b channels and can blend chroma or luminosity.
- **Split Before/After** compares one region with a draggable line.

#### 5.4 Framing and background

- Outpainting to auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2 or 2:3.
- Prompt-based background replacement.
- **AI cutout (BiRefNet)** — local background removal; the background is painted as the editable mask.
- Text-to-image uses the installed Qwen model; no extra download or VRAM.

#### 5.5 VLM, forecast and review

- **Three roles** — analyst describes the image and what to preserve; planner writes the concrete edit; critic removes overreach and hallucinations.
- **Forecast** — one lightweight VLM call after 1.6 s of inactivity; shows likely result, expected changes, risks, confidence and elapsed time.
- **Approval gate** — pause after the debate, edit the final prompt, then draw.
- **Review** — anatomy / fidelity / artifact roles compare source and result and return a verdict, score and findings.
- **Reports** — 15 categories, status (`reported → triaged → applied/rejected`) and a local summary with suggested categories.
- **Prompt recipes** — high-scoring journal runs can be applied in one tap.
- **Run journal** — queued → executing → completed, duration, final prompt, results and review, stored locally with size limits.

#### 5.6 Speed and hardware

| Speed | Steps | Model | Typical use |
|---|---:|---|---|
| Fast | 8 | Turbo | Layout and prompt tests |
| Balanced | 12 | Turbo | Default; final drafts |
| Maximum | 25 | Base | Final image; 10–15 minutes on 6 GB |

The app reads VRAM from `/system_stats` and applies a hardware tier once (resolution and speed). You can switch Auto/Manual in Settings → Data. Before a render it asks Ollama to release VRAM with `keep_alive: 0`.

#### 5.7 Privacy and data

- **No prompt logging** — the prompt text becomes `[hidden]`; timing, settings and scores remain.
- **Delete uploaded inputs after a run** — only the editor's own copies; your files are untouched.
- **Mask drafts** — painted regions are saved to IndexedDB per tab and image fingerprint; they can be disabled and deleted.
- **Offline mode** — blocks requests that would leave the device.
- **Network audit** — the last 80 requests, visible in Settings.
- **Purge all** — removes journal, reports, editor temp uploads, mask drafts and saved tabs after a confirmation.
- **App background** — an image or GIF stored as a Blob in IndexedDB, with opacity, blur, readability overlay, fit, X/Y offset, zoom/crop, position and scroll; Reset adjustments keeps the file. It is never uploaded.

#### 5.8 Interface and language

- 28 light/dark palettes with search and JSON import.
- 20+ guide entries; every feature has an `i` button.
- 45+ rotating tips, a tips library and an on/off switch.
- Multiple tabs with independent images, prompt, progress and results.
- PWA install; background sync of running jobs; local notifications (not server push).
- **English is the default**; Vietnamese and Chinese are one tap away. The repo docs follow the same order: English → Tiếng Việt → 中文.

#### 5.9 Album Engine

- **One tab, one album** — in Separate edits, each image is a separate job inside the tab's album. Any number of images stage from Add images or the paste tray; the original Files live in IndexedDB (`album-files`) and reload keeps them.
- **Sliding or wave** — `sliding` (default) keeps the window full; `wave` drains a block before the next. The window is 4 / 8 / 16, default 16, set on `#album-panel` or in Settings → Create.
- **Lazy thumbnails and a paged grid** — 128 px thumbnails built three at a time, a 60-per-page grid and seven states (`waiting | queued | drawing | done | skipped | stopped | error`).
- **Skip and Hard stop** — one tap cancels the current image and starts the next; two taps within two seconds stop the whole album, wiping the queue, interrupting the GPU and closing the VLM socket. Finished images are kept.
- **Two-lane pacer** — uploads pace at ≥2400 ms and heavy GPU routes at ≥5600 ms, matching the server limits; automatic on remote access, off on loopback.
- **Batch ZIP** — 20 results or fewer zip in the browser; above that the server builds a ZIP and streams it, accepting `?token=` for locked remote access.

### 6. Technical audit

#### 6.1 ControlNet Canny (locked)

- Model: `qwen_image_canny_diffsynth_controlnet.safetensors`, 2.16 GB, in `models/model_patches`.
- The graph `Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` fails in ComfyUI 0.45.0.
- Traceback: `nodes_model_patch.py:64` → `latent_image[:, :16] = comfy.latent_formats.Wan21().process_in(...)`.
- Cause: `Wan21` mean/std are 5D `[1,16,1,1,1]`; the image latent is 4D `[1,16,30,40]`. The subtraction broadcasts to `[16,16,30,40]` and cannot be assigned back, so `RuntimeError: expanded size ... 1 vs 16`.
- Decision: `tools.controlnet_ready = false`; the client never inserts the node. Structure lock uses `VAEEncode` + low denoise + prompt. When upstream fixes it, set the flag to `true`; no client change is needed.

#### 6.2 PuLID / InstantID (not supported)

- ComfyUI 0.45.0 has no PuLID/InstantID node compatible with Qwen Image 2.1; only `PhotoMakerLoader`/`PhotoMakerEncode` exist, and no PhotoMaker model is installed.
- InstantID is tied to SDXL + InsightFace + `onnxruntime`, a different architecture.
- Adding it would require extra custom nodes, a CLIP-vision model and more VRAM than a 6 GB card can spare.
- Decision: keep identity with reference images, prompt wording and the identity lock. This is honest about the limit instead of shipping a broken face-lock.

#### 6.3 Verified GPU runs (RTX 3050 Laptop 6 GB)

| Test | Result |
|---|---|
| `POST /mobile/sam-mask` (SAM 3.1, one point) | PASS, 3.6 s |
| `POST /mobile/background-cutout` (BiRefNet) | PASS, 3.0 s |
| Text-to-image 512 (`LcimEmptyQwenLatent`) | PASS, 69.7 s |
| Mask smoke test 256×256 | PASS, 65–72 s |

### 7. Security and remote access

Since **v1.0.5** the editor ships two independent, opt-in locks. Both are **off by default**, so the editor opens directly and the header chip stays hidden. Turn either one on in **Settings → Data → Security**; any enabled token or password opens the editor, and remote clients otherwise get a 401/403.

- **Token Lock** uses the startup token from `LCIM_AUTH_TOKEN` or `data/auth-token.txt`. Turning it on first shows the token, its file, a copyable `#token=` link and the protected routes.
- **Password Lock** stores any number of passwords of any length as salted PBKDF2-SHA256 hashes. Several passwords unlock in parallel; the short session lives in `sessionStorage`, so a reload keeps it while closing the tab clears it.
- **Reset-Auth.bat** deletes `auth-config.json` (runtime and source) and both locks return to off immediately thanks to the mtime check; no ComfyUI restart is needed. A recovery card lists token state and password names without printing the passwords.

**ComfyUI core still has no login and the locks cover only `/mobile/*` plus the ComfyUI routes the editor uses.** Uncovered routes remain unauthenticated. Keep the server on `127.0.0.1`; for phone access use Tailscale Serve only.

**Safe remote access**

1. Install Tailscale on the PC and phone under the same account.
2. `tailscale serve --bg --https=443 http://127.0.0.1:8188`
3. Open `https://<machine>.<tailnet>.ts.net/mobile`.
4. `tailscale serve --https=443 off` when finished.

**Never** use `--listen 0.0.0.0`, router port forwarding or `tailscale funnel`. Anyone who reaches an uncovered route can read inputs/results, submit jobs and execute Python through custom nodes — effectively **RCE** on your PC. Keep device approval/ACLs on, use a separate Windows user or VM for untrusted access, and run `Remote-Access-Off.bat` when finished.

### 8. Data locations

| Data | Location |
|---|---|
| Uploads | `ComfyUI_windows_portable/ComfyUI/input/` |
| Results | `ComfyUI_windows_portable/ComfyUI/output/Qwen_Image_2.1/` |
| Journal, reports | `custom_nodes/local_mobile_editor/data/` |
| Settings, pending jobs | browser `localStorage` |
| Tabs, mask drafts, app background | browser `sessionStorage` / IndexedDB |

None of the runtime data directories are tracked by Git.

### 9. Repository map

| Path | Purpose |
|---|---|
| `custom_nodes/local_mobile_editor/` | PWA, backend routes, records, tests |
| `custom_nodes/local_clipboard/` | Clipboard image paste |
| `workflows/` | ComfyUI workflows |
| `install-local.ps1` | ComfyUI + base model download |
| `prepare-runtime.ps1` | Extract the portable runtime |
| `scripts/fetch-models.ps1` | SAM 3.1, BiRefNet, ControlNet download |
| `launcher.py`, `install.sh` | Cross-platform helpers (not verified on macOS/Linux) |
| `docs/` | Product, setup, features, UI and screenshots |

---

## Tiếng Việt

### 1. Sản phẩm là gì?

Echapic Art là trình **chỉnh sửa ảnh image-to-image cục bộ, riêng tư** trên Windows. Dịch vụ cốt lõi là chỉnh sửa một ảnh bạn đã có: giữ danh tính và chi tiết chủ thể, tô vùng để inpaint, mở rộng khung để outpaint, và khớp màu trong CIELAB để kết quả hòa vào ảnh gốc. Editor, model và nhật ký đều nằm trên PC của bạn. Sản phẩm gồm ba phần:

1. **ComfyUI** — server suy luận cục bộ, nạp Qwen Image 2.1 và chạy graph do editor dựng.
2. **Custom node `local_mobile_editor`** — phục vụ `/mobile` (alias `/editor`), thêm phân tích VLM, dự đoán, đánh giá, báo cáo, công thức prompt, route quyền riêng tư và nhật ký chạy.
3. **PWA** — một giao diện responsive cho máy tính, Android và iOS, cài được lên màn hình chính.

SAM 3.1 (chọn vật thể), BiRefNet (tách nền), Tạo ảnh từ văn bản (chế độ `T`) và VLM planner là **công cụ hỗ trợ** quanh lõi image-to-image. Tên ghép từ **E**dit · **Cha**nge · **Pic**ture · **Art**. Sản phẩm dành cho người muốn chỉnh ảnh bằng ngôn ngữ tự nhiên mà không tải ảnh lên cloud, chấp nhận chạy model 6–20 GB trên GPU của mình.

### 2. Nguyên tắc thiết kế

| Nguyên tắc | Biểu hiện |
|---|---|
| **Giao diện theo ý định** | Yêu cầu bằng lời; app chuyển thành mask, mức độ, prompt và kế hoạch. |
| **Hiện dần** | Bốn nút công cụ mở bottom sheet; tùy chọn ít dùng nằm trong Cài đặt. |
| **Công nghệ êm dịu** | Mỗi tab một job, tiến độ rõ, nút Dừng, không tự chạy ngầm bất ngờ. |
| **AI minh bạch** | Đọc được suy luận VLM, prompt cuối và dự đoán trước/sau khi chạy. |
| **Cục bộ mặc định** | Không API ảnh cloud; điện thoại chỉ nối vào PC qua tailnet riêng. |
| **Có thể phục hồi** | Tab, job đang chờ và nháp mask sống qua reload. |

### 3. Kiến trúc

```text
Điện thoại / trình duyệt máy tính
        │  HTTPS trong tailnet (Tailscale Serve)
        ▼
ComfyUI tại 127.0.0.1:8188
  ├─ /mobile, /editor          PWA
  ├─ /mobile/*                 route JSON của local_mobile_editor
  ├─ /prompt, /history, /queue lõi ComfyUI
  └─ custom node               LcimSmartQwenImage21 + LcimEmptyQwenLatent
        ├─ models/               Qwen 2.1, VAE, Qwen3-VL, SAM 3.1, BiRefNet, ControlNet
        ├─ input/                ảnh client chuẩn bị
        ├─ output/               kết quả
        └─ data/                 nhật ký, báo cáo (không đưa vào git)
```

Client dựng graph. Khi có mask hoặc outpaint, client chuẩn bị ảnh đúng kích thước và mask kênh đỏ, upload cả hai rồi thêm `LoadImageMask` (20), `VAEEncode` (21), `SetLatentNoiseMask` (22); sampler thành `KSampler` với denoise đã chọn. Không có mask thì giữ đường tham chiếu Qwen gốc.

### 4. Bốn chế độ chỉnh sửa

| Chế độ | Huy hiệu | Pipeline | Phù hợp |
|---|---|---|---|
| **Thủ công** | M | Mask, SAM, outpaint, nền, dự đoán, VLM, duyệt | Chỉnh quan trọng, cần kiểm soát |
| **Trực tiếp** | D | Chỉ ảnh + prompt + thiết lập | Đã biết rõ prompt |
| **Tự động** | A | `/mobile/vlm-autotune` chọn denoise, độ phân giải, tốc độ, khóa, preset | Muốn app đề xuất |
| **Tạo từ văn bản** | T | Canvas trống → `LcimEmptyQwenLatent` → nháp Qwen → chuyển Thủ công | Bắt đầu không có ảnh gốc |

Huy hiệu chế độ là nơi duy nhất để chuyển. Tạo từ văn bản nằm trong danh sách này, không phải nút riêng, để chỉ có một mô hình tư duy: **tab này đang làm gì?**

### 5. Tham chiếu tính năng

#### 5.1 Ảnh gốc và tham chiếu

- Thêm nhiều ảnh cùng lúc hoặc dần; dán từ clipboard.
- Ảnh đầu là ảnh chính, quyết định tỷ lệ kết quả.
- Ảnh thêm là tham chiếu; nhóm tham chiếu có positive/negative prompt riêng.
- Trên 16 ảnh, client gom contact sheet; chi tiết nhỏ có thể mất.
- Ảnh thu nhỏ mở viewer toàn màn hình.

#### 5.2 Vùng chọn

- **Cọ**, **Tẩy**, **Bàn tay**, hoàn tác/làm lại, xóa nét tô.
- **Chạm vùng** — flood-fill màu cục bộ, chỉnh độ nhạy.
- **Vật thể (SAM)** — gửi point prompt tới SAM 3.1, nhận mask segmentation thật. Chạm thêm để bổ sung; Tẩy để bỏ phần thừa.
- **Bám biên** — hút nét về biên màu/quần áo gần nhất.
- **Co/Giãn** — chỉnh vùng tô vài pixel, hiện phần trăm.
- **Bảo vệ vùng tô** — chỉ sửa ngoài mask.
- **Bù con trỏ** — vẽ cao hơn ngón tay khoảng 34 px.
- **Zoom/pan** — chụm, `+ / −`, Bàn tay, nhấn đúp reset.

#### 5.3 Mức độ và màu

- Denoise 20–100%, thanh kéo, ô số, preset 35/55/75/100.
- Sàn hiệu dụng: 0,35 không mask; 0,20 có mask/outpaint.
- **Khóa cấu trúc** và **khóa chủ thể** thêm chỉ dẫn giữ.
- **Giữ bảng màu gốc** ghép pixel ngoài mask, khớp CIELAB Reinhard kênh a/b, hòa trộn chroma hoặc luminosity.
- **Chia đôi Trước/Sau** so sánh một vùng bằng thanh kéo.

#### 5.4 Khung hình và nền

- Outpaint auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3.
- Thay nền bằng prompt.
- **Tách nền AI (BiRefNet)** — xóa nền cục bộ; vùng nền được tô làm mask.
- Text-to-image dùng model Qwen đã cài; không tải thêm, không tốn thêm VRAM.

#### 5.5 VLM, dự đoán và đánh giá

- **Ba vai** — analyst mô tả ảnh và phần cần giữ; planner viết kế hoạch; critic loại bỏ thái quá và ảo giác.
- **Dự đoán** — một call VLM nhẹ sau 1,6 giây ngừng chỉnh; hiện kết quả khả thi, thay đổi, rủi ro, độ tin cậy và thời gian.
- **Cổng duyệt** — dừng sau tranh luận, sửa prompt cuối rồi vẽ.
- **Đánh giá** — anatomy/fidelity/artifact so ảnh gốc và kết quả, trả verdict, điểm và lỗi.
- **Báo cáo** — 15 nhóm, trạng thái `reported → triaged → applied/rejected`, summary cục bộ.
- **Kho công thức** — lượt chạy điểm cao trong nhật ký, áp dụng một chạm.
- **Nhật ký chạy** — queued → executing → completed, thời lượng, prompt cuối, kết quả, đánh giá; lưu cục bộ có giới hạn.

#### 5.6 Tốc độ và phần cứng

| Tốc độ | Bước | Model | Dùng khi |
|---|---:|---|---|
| Nhanh | 8 | Turbo | Thử bố cục, prompt |
| Cân bằng | 12 | Turbo | Mặc định; bản nháp cuối |
| Tối đa | 25 | Base | Ảnh cuối; 10–15 phút trên 6 GB |

App đọc VRAM từ `/system_stats`, áp hồ sơ phần cứng một lần (độ phân giải, tốc độ). Đổi Auto/Manual trong Cài đặt → Dữ liệu. Trước khi vẽ, app yêu cầu Ollama nhả VRAM bằng `keep_alive: 0`.

#### 5.7 Quyền riêng tư và dữ liệu

- **Không ghi prompt** — nội dung thành `[hidden]`; thời gian, thiết lập và điểm vẫn lưu.
- **Tự xóa ảnh đầu vào sau khi chạy** — chỉ bản sao editor tải lên; tệp gốc không bị đụng.
- **Nháp mask** — lưu IndexedDB theo tab và fingerprint ảnh; tắt được và xóa được.
- **Chế độ ngoại tuyến** — chặn request rời thiết bị.
- **Kiểm tra mạng** — 80 request gần nhất trong Cài đặt.
- **Xóa toàn bộ** — nhật ký, báo cáo, file tạm, nháp mask, tab đã lưu, sau khi xác nhận.
- **Hình nền ứng dụng** — ảnh/GIF lưu Blob trong IndexedDB, có độ mờ, làm mờ, lớp phủ, cách khớp, vị trí, cuộn; không upload.

#### 5.8 Giao diện và ngôn ngữ

- 28 bảng màu sáng/tối, tìm kiếm, nhập JSON.
- Hơn 20 mục hướng dẫn; mỗi tính năng có nút `i`.
- Hơn 45 tips tự đổi, có kho tips và công tắc.
- Nhiều tab độc lập.
- Cài PWA; nhớ job đang chạy; thông báo cục bộ (không phải push server).
- **Mặc định tiếng Anh**; Tiếng Việt và 中文 trong một chạm. Tài liệu repo theo thứ tự English → Tiếng Việt → 中文.

#### 5.9 Album Engine

- **Một tab, một album** — ở chế độ Xử lý theo lượt, mỗi ảnh là một job riêng trong album của tab. Bao nhiêu ảnh cũng nạp từ Thêm ảnh hoặc khay dán; `File` gốc nằm trong IndexedDB (`album-files`) nên reload vẫn giữ.
- **Cuốn chiếu hoặc Từng đợt** — `sliding` (mặc định) giữ đầy cửa sổ; `wave` xong cả khối mới sang khối kế. Cửa sổ 4 / 8 / 16, mặc định 16, đặt trên `#album-panel` hoặc trong Cài đặt → Tạo ảnh.
- **Thumbnail lười và lưới phân trang** — thumbnail 128 px dựng ba luồng một lúc, lưới 60 ảnh/trang, bảy trạng thái (`waiting | queued | drawing | done | skipped | stopped | error`).
- **Bỏ qua và Dừng tất cả** — một chạm hủy ảnh hiện tại và nạp ảnh kế; hai chạm trong hai giây dừng cả album, dọn queue, ngắt GPU và đóng socket VLM. Ảnh đã xong được giữ.
- **Pacer 2 làn** — upload ≥2400 ms, route GPU nặng ≥5600 ms, khớp giới hạn server; tự bật khi truy cập từ xa, tắt trên loopback.
- **ZIP theo lô** — từ 20 kết quả trở xuống thì gói trong trình duyệt; trên 20 máy chủ dựng ZIP và stream, nhận `?token=` khi khóa bảo mật bật.

### 6. Audit kỹ thuật

#### 6.1 ControlNet Canny (tạm khóa)

- Model `qwen_image_canny_diffsynth_controlnet.safetensors`, 2,16 GB, trong `models/model_patches`.
- Graph `Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` lỗi trong ComfyUI 0.45.0.
- Traceback: `nodes_model_patch.py:64` → `latent_image[:, :16] = comfy.latent_formats.Wan21().process_in(...)`.
- Nguyên nhân: mean/std `Wan21` là 5D `[1,16,1,1,1]`; latent ảnh là 4D `[1,16,30,40]`; phép trừ broadcast thành `[16,16,30,40]`, gán ngược thất bại → `RuntimeError: expanded size ... 1 vs 16`.
- Quyết định: `tools.controlnet_ready = false`; client không chèn node. Khóa cấu trúc dùng `VAEEncode` + denoise thấp + prompt. Khi upstream sửa, đổi cờ thành `true`; không cần sửa client.

#### 6.2 PuLID / InstantID (không hỗ trợ)

- ComfyUI 0.45.0 không có node PuLID/InstantID tương thích Qwen Image 2.1; chỉ có `PhotoMakerLoader`/`PhotoMakerEncode` và không có model PhotoMaker.
- InstantID gắn với SDXL + InsightFace + `onnxruntime`, khác kiến trúc.
- Thêm sẽ cần custom node, model CLIP-vision và VRAM vượt 6 GB.
- Quyết định: giữ chủ thể bằng ảnh tham chiếu, prompt và khóa chủ thể; nói rõ giới hạn thay vì phát hành face-lock lỗi.

#### 6.3 Kiểm chứng GPU (RTX 3050 Laptop 6 GB)

| Test | Kết quả |
|---|---|
| `POST /mobile/sam-mask` (SAM 3.1, 1 điểm) | PASS 3,6 s |
| `POST /mobile/background-cutout` (BiRefNet) | PASS 3,0 s |
| Text-to-image 512 (`LcimEmptyQwenLatent`) | PASS 69,7 s |
| Mask smoke 256×256 | PASS 65–72 s |

### 7. Bảo mật và truy cập từ xa

Từ **v1.0.5**, editor có hai khóa độc lập, tuỳ chọn. Cả hai **mặc định tắt**, nên editor mở thẳng và chip header bị ẩn. Bật một trong hai trong **Cài đặt → Dữ liệu → Bảo mật**; trúng token hoặc password đang bật là vào, còn client từ xa không có sẽ nhận 401/403.

- **Khóa Token** dùng token lúc khởi động từ `LCIM_AUTH_TOKEN` hoặc `data/auth-token.txt`. Khi bật, hộp thoại hiện token, tệp lưu, link `#token=` để sao chép và các route được bảo vệ.
- **Khóa Password** lưu bao nhiêu password cũng được, độ dài tự do, dưới dạng hash PBKDF2-SHA256 kèm salt. Nhiều password mở khóa song song; phiên ngắn nằm trong `sessionStorage`, reload vẫn giữ còn đóng tab thì xóa.
- **Reset-Auth.bat** xóa `auth-config.json` (runtime và source) và cả hai khóa về tắt ngay nhờ kiểm tra mtime; không cần khởi động lại ComfyUI. Thẻ khôi phục liệt kê trạng thái token và tên password mà không in password.

**ComfyUI lõi vẫn không có đăng nhập và khóa chỉ phủ `/mobile/*` cùng các route ComfyUI mà editor dùng.** Route ngoài phạm vi vẫn chưa xác thực. Giữ server trên `127.0.0.1`; truy cập điện thoại chỉ dùng Tailscale Serve.

**Cách an toàn**

1. Cài Tailscale trên PC và điện thoại cùng tài khoản.
2. `tailscale serve --bg --https=443 http://127.0.0.1:8188`
3. Mở `https://<may>.<tailnet>.ts.net/mobile`.
4. Xong thì `tailscale serve --https=443 off`.

**Tuyệt đối không** dùng `--listen 0.0.0.0`, mở cổng router hoặc Funnel. Ai vào được route ngoài phạm vi có thể đọc ảnh, gửi job và chạy Python qua custom node — tức **RCE** trên PC. Dùng ACL tailnet, thiết bị tin cậy và user/VM riêng nếu cần.

### 8. Vị trí dữ liệu

| Dữ liệu | Vị trí |
|---|---|
| Ảnh tải lên | `ComfyUI_windows_portable/ComfyUI/input/` |
| Kết quả | `ComfyUI_windows_portable/ComfyUI/output/Qwen_Image_2.1/` |
| Nhật ký, báo cáo | `custom_nodes/local_mobile_editor/data/` |
| Cài đặt, job chờ | `localStorage` của trình duyệt |
| Tab, nháp mask, hình nền | `sessionStorage` / IndexedDB |

Các thư mục dữ liệu runtime không được Git theo dõi.

### 9. Bản đồ repo

| Đường dẫn | Mục đích |
|---|---|
| `custom_nodes/local_mobile_editor/` | PWA, route backend, records, test |
| `custom_nodes/local_clipboard/` | Dán ảnh clipboard |
| `workflows/` | Workflow ComfyUI |
| `install-local.ps1` | Tải ComfyUI + model nền |
| `prepare-runtime.ps1` | Giải nén runtime |
| `scripts/fetch-models.ps1` | Tải SAM 3.1, BiRefNet, ControlNet |
| `launcher.py`, `install.sh` | Hỗ trợ đa nền tảng (chưa kiểm chứng macOS/Linux) |
| `docs/` | Sản phẩm, cài đặt, tính năng, UI, ảnh |

---

## 中文

### 1. 产品是什么

Echapic Art 是一款在 Windows 本机运行的**私密图像到图像**修图工具。核心服务是编辑你已有的图片：保留主体身份与细节，涂抹区域局部重绘，扩展画幅扩图，并在 CIELAB 中匹配颜色让结果融入原图。编辑器、模型与记录都在你的 PC 上，由三部分组成：

1. **ComfyUI** — 本地推理服务器，加载 Qwen Image 2.1 并执行编辑器构建的图。
2. **`local_mobile_editor` 自定义节点** — 提供 `/mobile`（别名 `/editor`），并增加 VLM 分析、预测、评估、报告、提示词配方、隐私接口与运行日志。
3. **PWA** — 一套响应式界面，适用于电脑、Android 和 iOS，可安装到主屏幕。

SAM 3.1（物体选择）、BiRefNet（抠图）、文字生成图片（`T` 模式）与 VLM 规划是围绕图像到图像核心的**辅助工具**。名称来自 **E**dit · **Cha**nge · **Pic**ture · **Art**。适合希望用自然语言修图、不想把照片上传云端，并接受在自己的 GPU 上运行 6–20 GB 模型的用户。

### 2. 设计原则

| 原则 | 在产品中的体现 |
|---|---|
| **意图驱动** | 用文字描述结果；应用转换为遮罩、强度、提示词与计划。 |
| **渐进展示** | 四个紧凑工具按钮打开底部面板；少用设置放进设置页。 |
| **平静技术** | 每个标签一次任务、进度可见、可停止、不偷偷后台运行。 |
| **AI 透明** | 运行前后都能查看 VLM 推理、最终提示词和预测。 |
| **默认本地** | 不调用云端图片 API；手机只通过私有 tailnet 连接 PC。 |
| **可恢复** | 标签、待处理任务和遮罩草稿在刷新后保留。 |

### 3. 架构

```text
手机 / 桌面浏览器
        │  tailnet 内 HTTPS（Tailscale Serve）
        ▼
ComfyUI 127.0.0.1:8188
  ├─ /mobile, /editor          PWA
  ├─ /mobile/*                 local_mobile_editor 的 JSON 接口
  ├─ /prompt, /history, /queue ComfyUI 核心
  └─ 自定义节点                LcimSmartQwenImage21 + LcimEmptyQwenLatent
        ├─ models/               Qwen 2.1、VAE、Qwen3-VL、SAM 3.1、BiRefNet、ControlNet
        ├─ input/                客户端准备的图片
        ├─ output/               渲染结果
        └─ data/                 日志与报告（不进入 git）
```

客户端负责构建图。有遮罩或扩图时，客户端准备正确尺寸的图片与红色通道遮罩，上传后加入 `LoadImageMask` (20)、`VAEEncode` (21)、`SetLatentNoiseMask` (22)，采样器改为带 denoise 的 `KSampler`。没有遮罩时保留 Qwen 原始参考路径。

### 4. 四种编辑模式

| 模式 | 徽标 | 流程 | 适合 |
|---|---|---|---|
| **手动** | M | 遮罩、SAM、扩图、背景、预测、VLM、审批 | 需要精确控制的重要图片 |
| **直接** | D | 仅图片 + 提示词 + 设置 | 已明确提示词与参数 |
| **自动** | A | `/mobile/vlm-autotune` 选择 denoise、分辨率、速度、锁定、预设 | 想让应用给出建议 |
| **文字生成** | T | 空白画布 → `LcimEmptyQwenLatent` → Qwen 初稿 → 切到手动 | 没有原图时开始 |

模式徽标是唯一入口。文字生成放在这个列表里，而不是单独按钮，让用户只有一个心智模型：**这个标签在做什么？**

### 5. 功能参考

#### 5.1 原图与参考图

- 一次或逐步添加多张图片；从剪贴板粘贴。
- 第一张是主图，决定输出比例。
- 其余图片作为参考；参考组可带独立正/负提示词。
- 超过 16 张时生成联系表，细节可能丢失。
- 缩略图可全屏查看。

#### 5.2 区域工具

- **画笔**、**橡皮**、**抓手**、撤销/重做、清除涂抹。
- **点选区域** — 局部颜色 flood-fill，可调容差。
- **对象（SAM）** — 向 SAM 3.1 发送点提示，返回真实分割遮罩。再点可补充，橡皮可去掉多余部分。
- **吸附边缘** — 笔画吸附到最近的强颜色/衣物边缘。
- **收缩/扩张** — 调整几个像素并显示覆盖率。
- **保护涂抹区** — 只修改遮罩外。
- **光标偏移** — 手机上在手指上方约 34 px 绘制。
- **缩放/平移** — 双指、`+ / −`、抓手、双击复位。

#### 5.3 强度与颜色

- Denoise 20–100%，滑杆、数字输入、35/55/75/100 预设。
- 有效下限：无遮罩 0.35；有遮罩/扩图 0.20。
- **结构锁定**、**主体锁定** 增加保留指令。
- **保留原配色** 合成遮罩外原始像素，在 a/b 通道做 CIELAB Reinhard 匹配，可混合色度或亮度。
- **前后分割** 用可拖动线比较局部。

#### 5.4 构图与背景

- 扩图支持 auto、16:9、9:16、1:1、4:3、3:4、3:2、2:3。
- 提示词换背景。
- **AI 抠图（BiRefNet）** — 本地移除背景，背景区域作为可编辑遮罩。
- 文字生成使用已安装的 Qwen 模型；无需额外下载或显存。

#### 5.5 VLM、预测与评估

- **三个角色** — analyst 描述图片与需保留部分；planner 写计划；critic 去掉过度修改与幻觉。
- **预测** — 停止编辑 1.6 秒后调用一次轻量 VLM，显示可能结果、变化、风险、置信度与耗时。
- **审批门** — 讨论后暂停，编辑最终提示词再绘制。
- **评估** — anatomy/fidelity/artifact 对比原图与结果，返回结论、分数与问题。
- **报告** — 15 类，状态 `reported → triaged → applied/rejected`，本地汇总建议。
- **提示词配方** — 本地日志中的高分运行，一键应用。
- **运行日志** — queued → executing → completed、耗时、最终提示词、结果与评估；本地存储并限量。

#### 5.6 速度与硬件

| 速度 | 步数 | 模型 | 用途 |
|---|---:|---|---|
| 快速 | 8 | Turbo | 构图与提示词测试 |
| 平衡 | 12 | Turbo | 默认；最终草稿 |
| 最大 | 25 | Base | 最终图片；6 GB 上 10–15 分钟 |

应用从 `/system_stats` 读取显存，一次性应用硬件档位（分辨率、速度）。可在设置 → 数据中切换自动/手动。渲染前用 `keep_alive: 0` 让 Ollama 释放显存。

#### 5.7 隐私与数据

- **不记录提示词** — 提示词变为 `[hidden]`；时间、设置与评分保留。
- **运行后删除上传输入** — 只删编辑器自己的副本，原文件不动。
- **遮罩草稿** — 按标签与图片指纹存入 IndexedDB；可关闭和删除。
- **离线模式** — 阻止离开设备的请求。
- **网络审计** — 设置中显示最近 80 条请求。
- **全部清除** — 确认后删除日志、报告、临时上传、遮罩草稿与已保存标签。
- **应用背景** — 图片/GIF 以 Blob 存入 IndexedDB，可调透明度、模糊、可读性遮罩、适配、位置、滚动；从不上传。

#### 5.8 界面与语言

- 28 套明/暗配色，可搜索、导入 JSON。
- 20+ 条指南；每个功能都有 `i` 按钮。
- 45+ 条轮换提示、提示库与开关。
- 多标签，各自保存图片、提示词、进度与结果。
- 可安装 PWA；记住运行中的任务；本地通知（非服务器推送）。
- **默认英语**；越南语和中文一键切换。仓库文档同样按 English → Tiếng Việt → 中文 排列。

#### 5.9 相册引擎

- **一个标签页，一本相册** — 在逐张处理模式下，每张图是标签页相册中的一个独立任务。可从添加图片或粘贴托盘载入任意数量；原始 `File` 保存在 IndexedDB（`album-files`），刷新仍保留。
- **滑动窗口或分波** — `sliding`（默认）保持窗口满载；`wave` 先跑完一组再进入下一组。窗口 4 / 8 / 16，默认 16，可在 `#album-panel` 或设置 → 创建中设置。
- **惰性缩略图与分页网格** — 128 px 缩略图三路并发生成，网格每页 60 张，七种状态（`waiting | queued | drawing | done | skipped | stopped | error`）。
- **跳过与全部停止** — 一次点击取消当前图并启动下一张；两秒内点两次停止整个相册，清空队列、中断 GPU 并关闭 VLM 套接字。已完成的图片保留。
- **双层限速器** — 上传 ≥2400 ms、重型 GPU 路由 ≥5600 ms，与服务器限制一致；远程访问自动开启，回环关闭。
- **按批 ZIP** — 20 个结果及以下在浏览器内打包；超过 20 由服务器生成 ZIP 并流式传输，锁定远程访问时接受 `?token=`。

### 6. 技术审计

#### 6.1 ControlNet Canny（暂时锁定）

- 模型 `qwen_image_canny_diffsynth_controlnet.safetensors`，2.16 GB，位于 `models/model_patches`。
- `Canny → ModelPatchLoader → QwenImageDiffsynthControlnet` 在 ComfyUI 0.45.0 中失败。
- Traceback：`nodes_model_patch.py:64` → `latent_image[:, :16] = comfy.latent_formats.Wan21().process_in(...)`。
- 原因：`Wan21` 的 mean/std 是 5D `[1,16,1,1,1]`，图片 latent 是 4D `[1,16,30,40]`，相减广播为 `[16,16,30,40]`，无法赋回，触发 `RuntimeError: expanded size ... 1 vs 16`。
- 决定：`tools.controlnet_ready = false`，客户端不插入该节点。结构锁定改用 `VAEEncode` + 低 denoise + 提示词。上游修复后把标志改为 `true`，无需改客户端。

#### 6.2 PuLID / InstantID（不支持）

- ComfyUI 0.45.0 没有兼容 Qwen Image 2.1 的 PuLID/InstantID 节点；只有 `PhotoMakerLoader`/`PhotoMakerEncode`，且没有 PhotoMaker 模型。
- InstantID 依赖 SDXL + InsightFace + `onnxruntime`，架构不同。
- 加入需要额外自定义节点、CLIP-vision 模型，显存超出 6 GB 预算。
- 决定：用参考图、提示词与主体锁定保持一致性；明确说明限制，而不是发布不可用的 face-lock。

#### 6.3 GPU 验证（RTX 3050 Laptop 6 GB）

| 测试 | 结果 |
|---|---|
| `POST /mobile/sam-mask`（SAM 3.1，1 点） | 通过 3.6 s |
| `POST /mobile/background-cutout`（BiRefNet） | 通过 3.0 s |
| 文字生成 512（`LcimEmptyQwenLatent`） | 通过 69.7 s |
| 遮罩冒烟 256×256 | 通过 65–72 s |

### 7. 安全与远程访问

自 **v1.0.5** 起，编辑器提供两个独立的可选锁，二者**默认关闭**，因此编辑器直接打开且顶部芯片隐藏。在**设置 → 数据 → 安全**中开启任一锁；任一已启用的令牌或密码均可进入，否则远程客户端会收到 401/403。

- **令牌锁**使用启动令牌，来自 `LCIM_AUTH_TOKEN` 或 `data/auth-token.txt`。开启时会先显示令牌、保存文件、可复制的 `#token=` 链接与受保护路由。
- **密码锁**可保存任意数量、任意长度的密码，仅以加盐 PBKDF2-SHA256 哈希存储。多个密码可并行解锁；短会话保存在 `sessionStorage`，刷新保留，关闭标签页清除。
- **Reset-Auth.bat** 删除 `auth-config.json`（运行时与源码），依靠 mtime 检查让两个锁立即恢复关闭，无需重启 ComfyUI。恢复卡列出令牌状态与密码名称，但不打印密码。

**ComfyUI 核心仍没有登录，锁只覆盖 `/mobile/*` 及编辑器使用的 ComfyUI 路由。** 未覆盖路由仍未认证。请让服务器只监听 `127.0.0.1`；手机访问只用 Tailscale Serve。

**安全做法**

1. 在 PC 和手机安装 Tailscale，登录同一账号。
2. `tailscale serve --bg --https=443 http://127.0.0.1:8188`
3. 打开 `https://<machine>.<tailnet>.ts.net/mobile`。
4. 用完执行 `tailscale serve --https=443 off`。

**绝不**使用 `--listen 0.0.0.0`、路由器端口转发或 Funnel。能访问未覆盖路由的人可以读取图片、提交任务并通过自定义节点执行 Python，等同于 PC 上的 **RCE**。请使用 tailnet ACL、可信设备，必要时用独立 Windows 用户或虚拟机。

### 8. 数据位置

| 数据 | 位置 |
|---|---|
| 上传图片 | `ComfyUI_windows_portable/ComfyUI/input/` |
| 结果 | `ComfyUI_windows_portable/ComfyUI/output/Qwen_Image_2.1/` |
| 日志、报告 | `custom_nodes/local_mobile_editor/data/` |
| 设置、待处理任务 | 浏览器 `localStorage` |
| 标签、遮罩草稿、应用背景 | `sessionStorage` / IndexedDB |

运行数据目录都不被 Git 跟踪。

### 9. 仓库地图

| 路径 | 用途 |
|---|---|
| `custom_nodes/local_mobile_editor/` | PWA、后端接口、记录、测试 |
| `custom_nodes/local_clipboard/` | 剪贴板粘贴图片 |
| `workflows/` | ComfyUI 工作流 |
| `install-local.ps1` | 下载 ComfyUI + 基础模型 |
| `prepare-runtime.ps1` | 解压便携运行时 |
| `scripts/fetch-models.ps1` | 下载 SAM 3.1、BiRefNet、ControlNet |
| `launcher.py`、`install.sh` | 跨平台辅助（未在 macOS/Linux 实测） |
| `docs/` | 产品、安装、功能、界面与截图 |

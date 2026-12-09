# Echapic Art

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Privacy: local by default](https://img.shields.io/badge/privacy-local%20by%20default-2fb7a6.svg)](#security-and-privacy)
[![Version](https://img.shields.io/badge/version-1.0.7-087b70.svg)](CHANGELOG.md)
[![Status](https://img.shields.io/badge/status-paused%20indefinitely-lightgrey.svg)](#project-status)

> [!IMPORTANT]
> ## ⏸️ Project status: paused indefinitely at v1.0.7
>
> **English** — Development of Echapic Art is **paused indefinitely** as of **v1.0.7**. No new features, releases or security patches are planned. The **entire source code remains open and public under the MIT License**: you are free to use, study, modify, self-host and fork it for any purpose, including commercial use. The repository is kept online as a reference for the community.
>
> **Tiếng Việt** — Dự án Echapic Art **tạm ngưng phát triển vô thời hạn** kể từ **v1.0.7**. Sẽ không có tính năng, bản phát hành hay bản vá bảo mật mới. **Toàn bộ mã nguồn vẫn mở công khai dưới giấy phép MIT**: bạn được tự do sử dụng, nghiên cứu, chỉnh sửa, tự triển khai và fork cho bất kỳ mục đích nào, kể cả thương mại. Kho mã được giữ lại làm tài liệu tham khảo cho cộng đồng.
>
> **中文** — Echapic Art 项目自 **v1.0.7** 起**无限期暂停开发**。不再计划推出新功能、新版本或安全补丁。**全部源代码仍以 MIT 许可证公开**：可自由使用、研究、修改、自行部署和 fork，包括商业用途。代码仓库将保留供社区参考。

> **Beta · v1.0.7.** Echapic Art now ships a **stable album queue** (serialized, retrying uploads and independent Blob copies), a **prompt & knowledge module library** with six built-in categories and groups, an **opt-in web reference distiller**, clearer **dark-lighting / skin-tone / garment locks**, a structural **line blueprint** lock, boundary-ring mask colour harmony, and UI/UX fixes (hide-all when progress is hidden, no hard-stop icon, VLM reasoning reload, no-ZIP photo download, result zoom/pan). The editor still opens directly until you turn on a lock. **Testers wanted:** run it on your own machine, then send feedback through [GitHub Issues](https://github.com/nguyenminhhieu19nht/Echapic-Art/issues).

**Local, private Image-to-Image photo editing for Windows.** Echapic Art runs ComfyUI + Qwen Image 2.1 on your own GPU, with a mobile-first web/PWA interface. **E**dit · **Cha**nge · **Pic**ture · **Art**.

**Latest release: v1.0.7 (2026-12-09)** · [Changelog](CHANGELOG.md) · [Detailed product guide](docs/PRODUCT.md)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文) · [Setup](docs/SETUP.md) · [Features](docs/FEATURES.md) · [UI tour](docs/UI.md) · [Security](SECURITY.md) · [Landing page](https://nguyenminhhieu19nht.github.io/Echapic-Art/)

![Echapic Art on desktop](docs/screenshots/main-desktop.png)

---

## English

### 30-second overview

| | |
|---|---|
| **What** | A private **image-to-image** editor: keep the photo's identity and detail, paint a region to inpaint, expand the frame to outpaint, and match colour in CIELAB so the edit blends in. |
| **Where** | On your Windows PC. The phone only sends requests over your own Tailscale network. |
| **Cost** | No per-image fee and no cloud image API in the default setup. Only your electricity and hardware. |
| **Interface** | One PWA at `/mobile` (alias `/editor`), installable on Android/iOS, desktop and mobile layouts. |
| **Default language** | English. Vietnamese and Chinese are available in Settings. |
| **License** | MIT for the editor code. Models keep their own licenses. |

### Core service: private image-to-image

Echapic Art is built around **editing an image you already have**. The main workflow is image-to-image: keep the subject and fine detail, paint a region to inpaint, expand the frame to outpaint, and match colour in CIELAB so the result blends into the original. **SAM 3.1** (object selection), **BiRefNet** (background cutout), **Text-to-Image** (`T` mode) and the **VLM planner** are supporting tools, not the main service.

### Four editing modes

| Mode | Badge | What it does |
|---|---|---|
| **Manual** | M | Full control: mask, SAM object select, strength, framing, background, forecast, VLM and approval. |
| **Direct** | D | Sends image + prompt + settings straight to Qwen. No forecast, VLM or approval. |
| **Automatic** | A | The VLM chooses denoise, resolution, speed, locks and preset, then explains why. |
| **Text-to-Image** | T | Starts from a blank canvas, shows the aspect ratio and prompt inline, draws a first draft, then switches to Manual. |

### What is new in v1.0.7

- **Stable album queue** — uploads are serialized (one image at a time, unique UUID names) and retried up to three times with 1.5 s → 3 s → 5 s backoff on network errors or HTTP 429/502/503. Each picked file is copied into an independent Blob before it is stored in IndexedDB `album-files`, so Android Chrome / Cốc Cốc revoking the original File handle cannot break a queued run.
- **Classic vs Album run mode** — `batchMode` adds **Classic** (sequential, window = 1) and **Album** (a window). The album window default drops to **2** for 6 GB VRAM, still selectable at 1 / 2 / 4 / 8 / 16. An in-panel explainer updates live for Classic / Sliding / Wave and notes that Sliding and Wave only apply when Window > 1.
- **Clear all source images** — a **Clear all** button beside the Source images title clears `tab.images`, `tab.states`, `tab.temps`, the tab's `album-files` and the file picker.
- **Dark lighting, skin-tone and garment locks** — luminance and a crude skin-tone CIELAB are measured before the VLM plans. A dark/low-key scene is locked from brightening, the original skin tone is preserved, and stockings plus unmentioned garments stay intact.
- **Line blueprint / structural edge lock** — *Draw line / structural edges* asks the VLM for an anatomical and contour description, and a real **Canny** edge map is fed to the Qwen encoder as a reference image, without touching the broken `QwenImageDiffsynthControlnet`.
- **Mask seam fix** — feather blur scales 12–20 px (up to 40 px via the **Mask feather** slider), the VLM reads the mask boundary, and `refineResult` runs **Boundary-Ring CIELAB Harmonization** against a ~20 px ring outside the mask.
- **Prompt & knowledge module library** — open **Library** in the Edit request header: six built-in categories, custom variables, named **groups**, module create/edit/duplicate/delete, and **AI picks modules**.
- **Opt-in web reference harvester** — off by default (`LCIM_WEB_SEARCH=0`) and separate from editing. In its own dialog: search 4–12 samples (DuckDuckGo / Wikimedia, SSRF-blocked), tick the ones you like or let the VLM choose, then **Distill** into a finished module.
- **UI/UX fixes** — hidden progress now hides Run/Stop/Skip/Hard-stop (only *Show progress* remains); Hard stop has no icon; the VLM reasoning sheet reloads from `/mobile/vlm-trace` and offers **Analyze VLM now**; **Download all to Photos (no ZIP)** saves each image with the auth header; the result frame zooms/pans and the **Split** toggle is a compact button on the Before/After bar.
- **Storage & permanent cleanup** — **Settings → Data** now lists every stored item with its real size (temp inputs, rendered outputs, run journal + VLM trace, error reports + audit log, downloaded references/custom modules, system caches, plus the four browser stores) and a **Delete permanently** button per item. **Clean all data (everything to date)** runs a two-step confirmation and wipes the six disk targets and the four browser stores while keeping AI models, the ComfyUI core and the security keys. A startup sweep also clears editor temp files older than 6 hours and empties `temp/`.

### What is new in v1.0.6

- **Album Engine** — in Separate-edits mode one tab holds an album of any number of images. Original Files live in IndexedDB (`album-files`) so a reload keeps them, and `save()` strips every bitmap so a 400-image album cannot fill sessionStorage.
- **Sliding or Wave window** — the panel on `#album-panel` and **Settings → Create** pick 4 / 8 / 16 and `sliding` (keep the window full) or `wave` (a block, then the next). Default is 16 and sliding.
- **Two-lane pacer** — uploads pace at ≥2400 ms and heavy GPU routes at ≥5600 ms, matching `security.py` (30 and 12 per minute). It turns on automatically when the editor is opened from another device (`authState.local === false`); loopback stays at 0 ms. Force it with the `#set-batch-pace` switch.
- **Skip this image** — one tap cancels that image's upload/VLM or interrupts its exact GPU job, marks the cell `skipped` and starts the next.
- **Hard stop** — tap twice within two seconds to wipe the queue, interrupt the GPU, close the VLM socket and clean temp files. Finished images are kept.
- **Batch ZIP** — 20 results or fewer zip in the browser; above that the server builds a `GET /mobile/batch-zip` album ZIP and the phone downloads it directly, with `?token=` for locked remote access.
- **Temp cleanup and review compatibility** — `prepared-*` and `mask-*` files are deleted after each image; `editor-*` stays until the album ends so `/mobile/vlm-review` can still read the source.

### What is new in v1.0.5

- **Two opt-in locks, off by default** — Token Lock and Password Lock are independent. With both off the editor opens directly and the header chip stays hidden; turn either on in **Settings → Data → Security**.
- **Password Lock** — add any number of passwords of any length (1 character or more). Each is stored only as a salted PBKDF2-SHA256 hash. Several passwords unlock in parallel, and the short session lives in `sessionStorage`, so a reload keeps it while closing the tab clears it.
- **Token Lock** — turning it on first shows the token, the file it is stored in, a copyable `#token=` link and the protected routes. `Reset-Auth.bat` deletes `auth-config.json` and returns both locks to off immediately, no ComfyUI restart.
- **Recovery** — open `/mobile` on this PC or run `Reset-Auth.bat`; a recovery card lists token state and password names without printing the passwords.
- **Hardware-aware Windows installer** — `Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` detects GPU/VRAM and writes `editor-config.json`, reusing an existing runtime token.
- **Image-to-Image first** — the repo, docs and landing page frame local, private **image-to-image** as the core service; SAM 3.1, BiRefNet, Text-to-Image and the VLM are supporting tools.
- **Measured benchmarks and compatibility check** — real timings on an RTX 3050 6 GB, plus `test-comfy-compat.py` and `scripts/verify-workflow.ps1`.

### Benchmarks on a real RTX 3050 6 GB

Measured end-to-end through the local `/prompt` API on the documented test machine (RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Qwen Image 2.1 Turbo int8, warm cache). **Measured** rows are real runs; **reference** rows are estimates and may differ.

| Workload | Measured on 6 GB | Reference 8–12 GB | Reference 16+ GB |
|---|---:|---:|---:|
| Image-to-Image 512 px · Fast (8) | **78.5 s** | ~45–55 s | ~30–40 s |
| Image-to-Image 512 px · Balanced (12) | **112.2 s** | ~60–75 s | ~40–55 s |
| Image-to-Image 512 px · Max (25, base) | **150.9 s** | ~80–110 s | ~55–75 s |
| Image-to-Image 768 px · Fast (8) | **96.6 s** | ~55–70 s | ~40–50 s |
| Image-to-Image 768 px · Balanced (12) | **133.8 s** | ~75–95 s | ~50–70 s |
| Image-to-Image 768 px · Max (25, base) | **223.6 s** | ~120–160 s | ~80–120 s |
| Mask Inpaint 768 px · Balanced (12) | **148.8 s** | ~85–110 s | ~55–75 s |
| SAM 3.1 tap-to-mask | **9.0 s** | ~4–6 s | ~2–4 s |
| BiRefNet background cutout | **4.6 s** | ~2–3 s | ~1–2 s |
| 1024 px · Max (25, base) | not run on 6 GB (VRAM risk) | ~4–6 min (est.) | ~2–4 min (est.) |

Full denoise (1.0) mask inpaint on 768 px took 163.6 s. The first run of a model includes loading time; the table is warm. See [SETUP](docs/SETUP.md) to reproduce.

**Before / After (real renders, same prompt on the source photo):**

| Green velvet sofas — 512 px balanced | Copper staircase — 768 px balanced | Mask inpaint — 768 px |
|---|---|---|
| ![Before and after: orange sofas changed to green velvet](docs/screenshots/benchmarks/before-after-green-sofas-512.jpg) | ![Before and after: blue staircase changed to copper](docs/screenshots/benchmarks/before-after-copper-stair-768.jpg) | ![Before and after: mask inpaint of the sofas](docs/screenshots/benchmarks/before-after-mask-inpaint-768.jpg) |

### Beta testers wanted

Echapic Art v1.0.7 is looking for outside testers. If you have a Windows PC with an NVIDIA GPU (6 GB or more), try one real edit and tell us what broke:

- Install with the steps below, open `/mobile`, and run one image-to-image edit.
- Note your GPU, VRAM, resolution, speed profile, and what you expected versus what you saw.
- Open an issue at [GitHub Issues](https://github.com/nguyenminhhieu19nht/Echapic-Art/issues). Screenshots help; do not paste private photos, prompts or full logs.

### Quick start

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1                 # ComfyUI + base models
.\prepare-runtime.ps1               # extract the portable runtime
.\scripts\fetch-models.ps1 -Model all   # SAM 3.1 + BiRefNet + ControlNet
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
.\Start-ComfyUI.bat
```

Open `http://127.0.0.1:8188/mobile`. Full details, including macOS/Linux notes: [`docs/SETUP.md`](docs/SETUP.md).

### Security and privacy

- The server listens on `127.0.0.1` by default. **Do not use `--listen 0.0.0.0` and do not forward a router port.**
- For phone access, use **Tailscale Serve only**. Never run `tailscale funnel`, never share the URL or the tailnet with an untrusted device, and keep device approval/ACLs on.
- **Two opt-in locks (v1.0.5).** Both are off by default. **Token Lock** accepts the startup token from `LCIM_AUTH_TOKEN` or `custom_nodes/local_mobile_editor/data/auth-token.txt`; **Password Lock** accepts any saved password. Turning either on makes remote clients unlock with a token or password, and its dialog shows what is protected before it switches on. Rate limits (`429`), a brute-force lock, `Origin`/`Host` checks and `data/audit.log` apply whenever a lock is on. Run `Reset-Auth.bat` to delete `auth-config.json` and return both locks to off at once.
- **ComfyUI core has no login.** The lock layer covers `/mobile/*` and the ComfyUI routes the editor uses, but the raw ComfyUI node UI and uncovered routes are still unauthenticated. Treat remote access as **remote code execution (RCE)** exposure: use tailnet ACLs, trusted devices and a separate Windows user or VM for untrusted access.
- Turn the proxy off when done: `tailscale serve --https=443 off` or `Remote-Access-Off.bat`.
- Images, prompts and records stay local. The service worker does not cache private images.

### Technical audit and limits

- **ControlNet Canny is locked (`controlnet_ready: false`).** The model (2.16 GB) is installed, but ComfyUI 0.45.0 fails inside `QwenImageDiffsynthControlnet`: `Wan21().process_in` uses 5D mean/std `[1,16,1,1,1]` on a 4D image latent `[1,16,30,40]`, broadcasts to `[16,16,30,40]` and raises `RuntimeError: expanded size ... 1 vs 16`. The app falls back to `VAEEncode` + low denoise + prompt. Re-enable the flag after an upstream fix; no client change is needed.
- **PuLID / InstantID are not supported on Qwen Image 2.1.** ComfyUI 0.45.0 has no compatible nodes, InstantID targets SDXL/InsightFace + `onnxruntime`, and PhotoMaker needs a model that is not installed and is architecturally incompatible. Identity is preserved with reference images, prompts and the identity lock.
- **6 GB VRAM:** SAM, BiRefNet and 512 px text-to-image were verified on an RTX 3050 Laptop. Keep resolution at 768 and avoid stacking heavy models.
- **AI is not pixel-identical.** Always compare Before/After and review the result.

### Documentation map

| File | Contents |
|---|---|
| [`docs/PRODUCT.md`](docs/PRODUCT.md) | Detailed product guide, architecture, every feature and design decision |
| [`docs/SETUP.md`](docs/SETUP.md) | Install, model download, Tailscale safety, troubleshooting |
| [`docs/FEATURES.md`](docs/FEATURES.md) | Feature and settings reference |
| [`docs/UI.md`](docs/UI.md) | Interface tour with screenshots |
| [`CHANGELOG.md`](CHANGELOG.md) | Release history |
| [`SECURITY.md`](SECURITY.md) | Private vulnerability reporting |

---

## Tiếng Việt

### Tổng quan trong 30 giây

**Echapic Art** là trình **chỉnh sửa ảnh Image-to-Image cục bộ, riêng tư** trên Windows, dùng ComfyUI + Qwen Image 2.1 trên GPU của bạn. Giao diện PWA tối ưu cho điện thoại và máy tính, mở tại `/mobile` (alias `/editor`).

| | |
|---|---|
| **Làm gì** | Chỉnh sửa **image-to-image**: giữ danh tính và chi tiết ảnh gốc, tô vùng để inpaint, mở rộng khung để outpaint, khớp màu CIELAB để kết quả hòa vào ảnh. |
| **Chạy ở đâu** | Trên PC Windows của bạn. Điện thoại chỉ gửi yêu cầu qua Tailscale riêng. |
| **Chi phí** | Không phí theo lượt, không API ảnh đám mây trong cấu hình mặc định. |
| **Ngôn ngữ mặc định** | Tiếng Anh; đổi sang Tiếng Việt hoặc 中文 trong Cài đặt. |
| **Giấy phép** | Mã editor theo MIT; model giữ giấy phép riêng. |

### Dịch vụ cốt lõi: image-to-image riêng tư

Echapic Art xoay quanh việc **chỉnh sửa một ảnh bạn đã có**. Luồng chính là image-to-image: giữ chủ thể và chi tiết, tô vùng để inpaint, mở rộng khung để outpaint, khớp màu trong không gian CIELAB để kết quả hòa vào ảnh gốc. **SAM 3.1** (chọn vật thể), **BiRefNet** (tách nền), **Tạo ảnh từ văn bản** (chế độ `T`) và **VLM planner** là công cụ hỗ trợ, không phải dịch vụ chính.

### Bốn chế độ chỉnh sửa

| Chế độ | Huy hiệu | Hành vi |
|---|---|---|
| **Thủ công** | M | Đầy đủ mask, SAM, mức độ, khung hình, nền, dự đoán, VLM và duyệt. |
| **Trực tiếp** | D | Gửi ảnh + prompt + thiết lập thẳng đến Qwen; bỏ VLM/duyệt/dự đoán. |
| **Tự động** | A | VLM chọn denoise, độ phân giải, tốc độ, khóa và preset, kèm lý do. |
| **Tạo ảnh từ văn bản** | T | Bắt đầu từ canvas trống, hiện tỷ lệ khung và prompt ngay trong form, vẽ bản nháp rồi chuyển sang Thủ công. |

### Mới trong v1.0.7

- **Hàng đợi album ổn định** — upload tuần tự (mỗi lần một ảnh, tên UUID duy nhất), tự thử lại tối đa 3 lần (1,5 → 3 → 5 s) khi lỗi mạng hoặc HTTP 429/502/503. Mỗi tệp được sao sang Blob độc lập trước khi lưu IndexedDB `album-files`, nên Android Chrome / Cốc Cốc thu hồi quyền đọc File gốc cũng không làm hỏng lượt chờ.
- **Chế độ chạy Tuần tự vs Album** — `batchMode` thêm **Tuần tự** (cửa sổ = 1) và **Album** (cửa sổ). Cửa sổ Album mặc định hạ về **2** cho 6 GB VRAM, vẫn chọn 1 / 2 / 4 / 8 / 16. Hộp giải thích trong bảng cập nhật động cho Tuần tự / Cuốn chiếu / Từng đợt và nói rõ Cuốn chiếu/Từng đợt chỉ áp dụng khi Cửa sổ > 1.
- **Xóa tất cả ảnh nguồn** — nút **Xóa tất cả** cạnh tiêu đề Ảnh gốc xóa `tab.images`, `tab.states`, `tab.temps`, `album-files` của tab và input file.
- **Khóa ánh sáng tối, màu da & trang phục** — đo độ sáng và tông da CIELAB trước khi VLM lập kế hoạch; cảnh tối/low-key bị khóa không cho làm sáng, giữ đúng tông da gốc, giữ vớ/tất và mọi trang phục không được yêu cầu sửa.
- **Vẽ line / khóa nét cấu trúc** — *Vẽ Line / Khóa nét cấu trúc* cho VLM mô tả giải phẫu và đường nét, đồng thời ảnh biên **Canny** được đưa vào encoder Qwen làm ảnh tham chiếu, không đụng `QwenImageDiffsynthControlnet` đang lỗi.
- **Sửa khớp mask** — viền mềm co giãn 12–20 px (tới 40 px qua thanh **Độ mềm viền mask**), VLM đọc vùng biên, và `refineResult` chạy **Boundary-Ring CIELAB** với vành đai ~20 px ngoài mask.
- **Kho thư viện module prompt & tri thức** — mở **Kho thư viện** ở tiêu đề Yêu cầu: 6 danh mục dựng sẵn, biến tùy chỉnh, **nhóm** đặt tên, tạo/sửa/nhân bản/xóa module, và **AI tự chọn module**.
- **Học từ Internet (tùy chọn)** — mặc định TẮT (`LCIM_WEB_SEARCH=0`) và tách khỏi luồng chỉnh ảnh. Dialog riêng: tìm 4–12 ảnh mẫu (DuckDuckGo / Wikimedia, chặn SSRF), tick ảnh ưng ý hoặc để VLM chọn, rồi **Chưng cất** thành module hoàn chỉnh.
- **Sửa lỗi UI/UX** — ẩn tiến độ nay ẩn cả Chạy / Dừng / Bỏ qua / Dừng tất cả (chỉ còn *Hiện tiến độ*); nút Dừng tất cả không icon; khung suy luận VLM tự tải lại từ `/mobile/vlm-trace` và có **Phân tích VLM ngay**; **Tải tất cả về Ảnh (Không nén ZIP)** lưu từng ảnh kèm auth header; khung kết quả zoom/pan và nút **Chia đôi** thu gọn trên thanh Trước/Sau.
- **Dọn dẹp dữ liệu & tối ưu dung lượng** — **Cài đặt → Dữ liệu** nay liệt kê từng mục kèm dung lượng thực tế (ảnh tạm, ảnh kết quả, nhật ký chạy + trace VLM, báo cáo lỗi + audit, ảnh tham chiếu/module tự tạo, cache hệ thống, cùng 4 kho trình duyệt) và nút **Xóa vĩnh viễn** riêng từng mục. **Dọn sạch tất cả dữ liệu (Từ trước tới nay)** mở hộp xác nhận 2 bước và xóa 6 mục trên ổ đĩa + 4 kho trình duyệt, vẫn giữ model AI, ComfyUI lõi và khóa bảo mật. Cơ chế tự dọn khi khởi động còn xóa file tạm editor cũ hơn 6 giờ và làm sạch `temp/`.

### Mới trong v1.0.6

- **Album Engine**: ở chế độ Xử lý theo lượt, một tab giữ album bao nhiêu ảnh cũng được. `File` gốc nằm trong IndexedDB (`album-files`) để reload không mất; `save()` bỏ mọi bitmap nên album 400 ảnh không làm phình sessionStorage.
- **Cửa sổ Cuốn chiếu / Từng đợt**: panel `#album-panel` và **Cài đặt → Tạo ảnh** chọn 4 / 8 / 16 và `sliding` (giữ đầy cửa sổ) hoặc `wave` (một khối rồi khối kế). Mặc định 16 và sliding.
- **Pacer 2 làn**: upload ≥2400 ms, route GPU nặng ≥5600 ms, khớp `security.py` (30 và 12 mỗi phút). Tự bật khi mở từ thiết bị khác (`authState.local === false`); loopback vẫn 0 ms. Công tắc `#set-batch-pace` ép bật/tắt.
- **Bỏ qua ảnh này**: một chạm hủy upload/VLM hoặc ngắt đúng job GPU của ảnh đó, đánh dấu `skipped` rồi nạp ảnh kế tiếp.
- **Dừng tất cả**: chạm hai lần trong hai giây để dọn queue, ngắt GPU, đóng socket VLM và dọn file tạm. Ảnh đã xong vẫn giữ.
- **ZIP theo lô**: từ 20 kết quả trở xuống thì gói trong trình duyệt; trên 20 thì máy chủ dựng `GET /mobile/batch-zip` và điện thoại tải thẳng, kèm `?token=` khi khóa bảo mật bật.
- **Dọn file tạm và tương thích đánh giá**: `prepared-*` và `mask-*` xoá sau mỗi ảnh; `editor-*` giữ đến khi lô kết thúc để `/mobile/vlm-review` vẫn đọc được ảnh gốc.

### Mới trong v1.0.5

- **Hai khóa tuỳ chọn, mặc định tắt**: Token Lock và Password Lock độc lập. Khi cả hai tắt, trình chỉnh sửa mở thẳng và chip trên header bị ẩn; bật một trong hai trong **Cài đặt → Dữ liệu → Bảo mật**.
- **Khóa Password**: thêm bao nhiêu password cũng được, độ dài tự do từ 1 ký tự. Mỗi password chỉ lưu dạng hash PBKDF2-SHA256 kèm salt. Nhiều password mở khóa song song; phiên ngắn nằm trong `sessionStorage`, reload vẫn giữ, đóng tab thì xóa.
- **Khóa Token**: khi bật, hộp thoại hiện token, tệp lưu, link `#token=` để sao chép và danh sách route được bảo vệ. `Reset-Auth.bat` xóa `auth-config.json` và đưa cả hai khóa về tắt ngay, không cần khởi động lại ComfyUI.
- **Khôi phục**: mở `/mobile` trên PC này hoặc chạy `Reset-Auth.bat`; thẻ khôi phục liệt kê trạng thái token và tên password mà không in password.
- **Bộ cài Windows dò phần cứng**: `Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` dò GPU/VRAM và ghi `editor-config.json`, tái sử dụng token runtime đã có.
- **Image-to-Image là trọng tâm**: repo, tài liệu và trang giới thiệu đặt **chỉnh sửa image-to-image cục bộ, riêng tư** làm dịch vụ chính; SAM 3.1, BiRefNet, Tạo ảnh từ văn bản và VLM là công cụ hỗ trợ.
- **Benchmark thực tế và kiểm tra tương thích**: đo trên RTX 3050 6 GB, kèm `test-comfy-compat.py` và `scripts/verify-workflow.ps1`.

### Benchmark thực tế trên RTX 3050 6 GB

Đo end-to-end qua API `/prompt` cục bộ trên máy test (RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Qwen Image 2.1 Turbo int8, cache đã nóng). Dòng **đo được** là chạy thật; dòng **tham chiếu** là ước tính và có thể khác.

| Tác vụ | Đo trên 6 GB | Tham chiếu 8–12 GB | Tham chiếu 16+ GB |
|---|---:|---:|---:|
| Image-to-Image 512 px · Fast (8) | **78,5 s** | ~45–55 s | ~30–40 s |
| Image-to-Image 512 px · Balanced (12) | **112,2 s** | ~60–75 s | ~40–55 s |
| Image-to-Image 512 px · Max (25, base) | **150,9 s** | ~80–110 s | ~55–75 s |
| Image-to-Image 768 px · Fast (8) | **96,6 s** | ~55–70 s | ~40–50 s |
| Image-to-Image 768 px · Balanced (12) | **133,8 s** | ~75–95 s | ~50–70 s |
| Image-to-Image 768 px · Max (25, base) | **223,6 s** | ~120–160 s | ~80–120 s |
| Mask Inpaint 768 px · Balanced (12) | **148,8 s** | ~85–110 s | ~55–75 s |
| SAM 3.1 tap-to-mask | **9,0 s** | ~4–6 s | ~2–4 s |
| BiRefNet tách nền | **4,6 s** | ~2–3 s | ~1–2 s |
| 1024 px · Max (25, base) | chưa chạy trên 6 GB (nguy cơ VRAM) | ~4–6 phút (ước tính) | ~2–4 phút (ước tính) |

Mask inpaint 768 px với denoise đầy đủ (1.0) mất 163,6 s. Lần chạy đầu của một model gồm thời gian nạp; bảng là cache nóng. Xem [SETUP](docs/SETUP.md) để tái lập.

**Trước / Sau (render thật, cùng prompt trên ảnh gốc):**

| Sofa nhung xanh — 512 px balanced | Cầu thang đồng — 768 px balanced | Mask inpaint — 768 px |
|---|---|---|
| ![Trước và sau: sofa cam đổi sang nhung xanh](docs/screenshots/benchmarks/before-after-green-sofas-512.jpg) | ![Trước và sau: cầu thang xanh đổi sang đồng](docs/screenshots/benchmarks/before-after-copper-stair-768.jpg) | ![Trước và sau: mask inpaint sofa](docs/screenshots/benchmarks/before-after-mask-inpaint-768.jpg) |

### Tìm người thử nghiệm Beta

Echapic Art v1.0.7 cần tester bên ngoài. Nếu bạn có PC Windows với GPU NVIDIA (từ 6 GB), hãy thử một lượt chỉnh ảnh thật và cho biết chỗ nào hỏng:

- Cài theo các bước dưới, mở `/mobile`, chạy một lượt image-to-image.
- Ghi GPU, VRAM, độ phân giải, mức tốc độ, và điều bạn mong đợi so với thực tế.
- Mở issue tại [GitHub Issues](https://github.com/nguyenminhhieu19nht/Echapic-Art/issues). Ảnh chụp màn hình rất hữu ích; không dán ảnh riêng tư, prompt hay log đầy đủ.

### Bắt đầu nhanh

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
.\scripts\fetch-models.ps1 -Model all
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
.\Start-ComfyUI.bat
```

Mở `http://127.0.0.1:8188/mobile`. Chi tiết: [`docs/SETUP.md`](docs/SETUP.md).

### Bảo mật và quyền riêng tư

- Server chỉ nghe `127.0.0.1`. **Không dùng `--listen 0.0.0.0`**, không mở cổng router.
- Truy cập điện thoại: chỉ dùng **Tailscale Serve**, không chạy `tailscale funnel`, không chia sẻ link hoặc tailnet cho thiết bị lạ; bật phê duyệt thiết bị/ACL.
- **Hai khóa tuỳ chọn (v1.0.5).** Cả hai mặc định tắt. **Khóa Token** nhận token lúc khởi động từ `LCIM_AUTH_TOKEN` hoặc `custom_nodes/local_mobile_editor/data/auth-token.txt`; **Khóa Password** nhận bất kỳ password đã lưu. Bật một trong hai thì client từ xa phải mở khóa bằng token hoặc password, và hộp thoại hiện rõ phần được bảo vệ trước khi bật. Rate-limit (`429`), khoá chống dò, kiểm tra `Origin`/`Host` và `data/audit.log` áp dụng khi có khóa. Chạy `Reset-Auth.bat` để xóa `auth-config.json` và đưa cả hai khóa về tắt ngay.
- **ComfyUI lõi không có đăng nhập.** Lớp khóa phủ `/mobile/*` và các route ComfyUI mà editor dùng, nhưng giao diện node ComfyUI gốc và route ngoài phạm vi vẫn chưa xác thực. Hãy coi truy cập từ xa là nguy cơ **RCE**: dùng ACL tailnet, thiết bị tin cậy, và user/VM riêng nếu cần.
- Tắt khi xong: `tailscale serve --https=443 off` hoặc `Remote-Access-Off.bat`.

### Audit kỹ thuật và giới hạn

- **ControlNet Canny tạm khóa (`controlnet_ready: false`).** Model 2,16 GB đã có, nhưng ComfyUI 0.45.0 lỗi trong `QwenImageDiffsynthControlnet`: `Wan21().process_in` dùng mean/std 5D `[1,16,1,1,1]` cho latent 4D `[1,16,30,40]`, broadcast thành `[16,16,30,40]` và báo `RuntimeError: expanded size ... 1 vs 16`. App tự quay về `VAEEncode` + denoise thấp + prompt; bật lại cờ sau khi upstream sửa.
- **PuLID / InstantID chưa hỗ trợ Qwen Image 2.1.** ComfyUI 0.45.0 không có node tương thích; InstantID gắn với SDXL/InsightFace + `onnxruntime`; PhotoMaker thiếu model và không hợp kiến trúc. Giữ chủ thể bằng ảnh tham chiếu + prompt + khóa chủ thể.
- **6 GB VRAM:** SAM, BiRefNet và text-to-image 512 đã kiểm chứng trên RTX 3050 Laptop. Giữ 768 và tránh chồng model nặng.
- **AI không giữ pixel tuyệt đối.** Luôn xem Trước/Sau và đánh giá ảnh.

Chi tiết đầy đủ: [`docs/PRODUCT.md`](docs/PRODUCT.md).

---

## 中文

### 30 秒概览

**Echapic Art** 是一款在 Windows 本机运行的**私密图像到图像（Image-to-Image）修图工具**，基于 ComfyUI + Qwen Image 2.1，提供手机优先的 PWA 界面，地址为 `/mobile`（别名 `/editor`）。

| | |
|---|---|
| **功能** | **图像到图像**编辑：保留原图身份与细节，涂抹区域局部重绘，扩展画幅扩图，在 CIELAB 中匹配颜色让结果融入原图。 |
| **运行位置** | 你自己的 Windows PC；手机只通过私有 Tailscale 发送请求。 |
| **费用** | 默认配置不按张收费，也不调用云端图片 API。 |
| **默认语言** | 英语；可在设置中切换为 Tiếng Việt 或中文。 |
| **许可证** | 编辑器代码 MIT；模型保留各自许可证。 |

### 核心服务：私密图像到图像

Echapic Art 围绕**编辑你已有的图片**构建。主流程是图像到图像：保留主体与细节，涂抹区域局部重绘，扩展画幅扩图，并在 CIELAB 空间匹配颜色，让结果融入原图。**SAM 3.1**（物体选择）、**BiRefNet**（抠图）、**文字生成图片**（`T` 模式）与 **VLM 规划**是辅助工具，不是主服务。

### 四种编辑模式

| 模式 | 徽标 | 行为 |
|---|---|---|
| **手动** | M | 完整遮罩、SAM、强度、构图、背景、预测、VLM 与审批。 |
| **直接** | D | 图片 + 提示词 + 设置直接发给 Qwen，跳过预测/VLM/审批。 |
| **自动** | A | VLM 选择 denoise、分辨率、速度、锁定与预设，并说明理由。 |
| **文字生成** | T | 从空白画布开始，在表单内显示比例与提示词，生成初稿后切到手动模式。 |

### v1.0.7 新增

- **稳定的相册队列** — 上传串行（一次一张、唯一 UUID 文件名），遇到网络错误或 HTTP 429/502/503 时按 1.5 → 3 → 5 s 重试最多三次。每个文件先复制为独立 Blob 再写入 IndexedDB `album-files`，Android Chrome / Cốc Cốc 收回原 File 句柄也不会破坏排队任务。
- **顺序 vs 相册 运行模式** — `batchMode` 新增 **顺序**（窗口 = 1）与 **相册**（窗口）。相册窗口默认降到 **2**（6 GB 显存），仍可选 1 / 2 / 4 / 8 / 16。面板内说明随 顺序/滑动/分波 实时更新，并注明滑动与分波仅在窗口 > 1 时生效。
- **清除全部原图** — 原图标题旁的 **全部清除** 按钮清空 `tab.images`、`tab.states`、`tab.temps`、该标签的 `album-files` 与文件选择框。
- **暗光、肤色与服装锁定** — 规划前测量亮度与粗略肤色 CIELAB；暗调/low-key 场景禁止提亮，保留原始肤色，并保留丝袜及所有未被要求修改的服装。
- **描线 / 结构边缘锁定** — *描线 / 结构边缘锁定* 让 VLM 描述解剖与轮廓，并把真实 **Canny** 边缘图作为参考图送入 Qwen 编码器，不触碰损坏的 `QwenImageDiffsynthControlnet`。
- **遮罩接缝修复** — 羽化随图在 12–20 px（滑块可至 40 px），VLM 读取遮罩边界，`refineResult` 对遮罩外约 20 px 环做 **边界环 CIELAB 协调**。
- **提示词与知识模块库** — 在请求标题打开 **资源库**：6 个内置类别、自定义变量、命名 **组**、模块增删改复制，以及 **AI 选模块**。
- **可选的网络参考采集** — 默认关闭（`LCIM_WEB_SEARCH=0`）且与修图分离。独立对话框：搜索 4–12 张样图（DuckDuckGo / Wikimedia，封锁 SSRF），勾选喜欢的或让 VLM 选择，再 **提炼** 为完整模块。
- **UI/UX 修复** — 隐藏进度时同时隐藏 运行/停止/跳过/全部停止（仅留 *显示进度*）；全部停止无图标；VLM 推理面板自动从 `/mobile/vlm-trace` 重载并提供 **立即分析 VLM**；**全部下载到相册（不打包 ZIP）** 带鉴权逐张保存；结果框支持缩放/平移，**分割** 收为 前/后 栏上的小按钮。
- **存储清理与永久删除** — **设置 → 数据** 现列出每个存储项及其真实大小（临时输入、已渲染输出、运行日志 + VLM 推理、错误报告 + 审计日志、下载的参考图/自定义模块、系统缓存，以及四个浏览器存储），每项都有 **永久删除** 按钮。**清除全部数据（至今为止）** 经两步确认后清除 6 个磁盘目标与 4 个浏览器存储，同时保留 AI 模型、ComfyUI 核心与安全密钥。启动时还会清理超过 6 小时的编辑器临时文件并清空 `temp/`。

### v1.0.6 新增

- **相册引擎（Album Engine）**：在逐张处理模式下，一个标签页可容纳任意数量的图片。原始 `File` 保存在 IndexedDB（`album-files`），刷新不丢失；`save()` 去除所有位图，400 张相册也不会撑爆 sessionStorage。
- **滑动窗口 / 分波**：`#album-panel` 与**设置 → 创建**可选 4 / 8 / 16 与 `sliding`（保持窗口满载）或 `wave`（先跑完一组再跑下一组）。默认 16、滑动。
- **双层限速器**：上传 ≥2400 ms、重型 GPU 路由 ≥5600 ms，匹配 `security.py`（每分钟 30 与 12）。从其他设备打开时（`authState.local === false`）自动开启；回环仍为 0 ms。`#set-batch-pace` 可强制开关。
- **跳过此图**：一次点击取消该图的上传/VLM，或只中断它的 GPU 任务，标记 `skipped` 后启动下一张。
- **全部停止**：两秒内点两次，清空队列、中断 GPU、关闭 VLM 套接字并清理临时文件。已完成的图片保留。
- **按批 ZIP**：20 个结果及以下在浏览器内打包；超过 20 则服务器生成 `GET /mobile/batch-zip`，手机直接下载，锁定远程访问时带 `?token=`。
- **临时清理与评估兼容**：`prepared-*`、`mask-*` 在每张图后删除；`editor-*` 保留至整批结束，好让 `/mobile/vlm-review` 仍能读取原图。

### v1.0.5 新增

- **两个可选锁，默认关闭**：令牌锁与密码锁相互独立。两者都关闭时编辑器直接打开，顶部芯片隐藏；在**设置 → 数据 → 安全**中开启任一锁。
- **密码锁**：可添加任意数量、任意长度（至少 1 个字符）的密码，仅以加盐 PBKDF2-SHA256 哈希保存。多个密码可并行解锁；短会话保存在 `sessionStorage`，刷新保留，关闭标签页清除。
- **令牌锁**：开启前先显示令牌、保存文件、可复制的 `#token=` 链接与受保护路由。`Reset-Auth.bat` 删除 `auth-config.json` 并立即把两个锁恢复为关闭，无需重启 ComfyUI。
- **恢复**：在本机打开 `/mobile` 或运行 `Reset-Auth.bat`；恢复卡列出令牌状态与密码名称，但不打印密码。
- **硬件感知的 Windows 安装器**：`Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` 检测 GPU/显存并写入 `editor-config.json`，复用运行时已有令牌。
- **以图像到图像为核心**：仓库、文档与落地页把**本机私密图像到图像**作为主服务；SAM 3.1、BiRefNet、文字生成与 VLM 为辅助工具。
- **实测基准与兼容检查**：在 RTX 3050 6 GB 上实测，并含 `test-comfy-compat.py` 与 `scripts/verify-workflow.ps1`。

### RTX 3050 6 GB 实测基准

通过本地 `/prompt` API 端到端测量（测试机：RTX 3050 Laptop 6 GB、16 GB 内存、ComfyUI 0.45.0、Qwen Image 2.1 Turbo int8、缓存已预热）。**实测**为真实运行；**参考**为估计值，可能不同。

| 任务 | 6 GB 实测 | 参考 8–12 GB | 参考 16+ GB |
|---|---:|---:|---:|
| 图像到图像 512 px · Fast (8) | **78.5 s** | ~45–55 s | ~30–40 s |
| 图像到图像 512 px · Balanced (12) | **112.2 s** | ~60–75 s | ~40–55 s |
| 图像到图像 512 px · Max (25, base) | **150.9 s** | ~80–110 s | ~55–75 s |
| 图像到图像 768 px · Fast (8) | **96.6 s** | ~55–70 s | ~40–50 s |
| 图像到图像 768 px · Balanced (12) | **133.8 s** | ~75–95 s | ~50–70 s |
| 图像到图像 768 px · Max (25, base) | **223.6 s** | ~120–160 s | ~80–120 s |
| 遮罩局部重绘 768 px · Balanced (12) | **148.8 s** | ~85–110 s | ~55–75 s |
| SAM 3.1 点选遮罩 | **9.0 s** | ~4–6 s | ~2–4 s |
| BiRefNet 抠图 | **4.6 s** | ~2–3 s | ~1–2 s |
| 1024 px · Max (25, base) | 6 GB 未运行（显存风险） | ~4–6 分钟（估计） | ~2–4 分钟（估计） |

768 px 遮罩局部重绘在完整 denoise（1.0）下耗时 163.6 s。模型首次运行包含加载时间；本表为热缓存。复现见 [SETUP](docs/SETUP.md)。

**前后对比（真实渲染，同一提示词作用于原图）：**

| 绿色天鹅绒沙发 — 512 px balanced | 铜色楼梯 — 768 px balanced | 遮罩局部重绘 — 768 px |
|---|---|---|
| ![前后对比：橙色沙发改为绿色天鹅绒](docs/screenshots/benchmarks/before-after-green-sofas-512.jpg) | ![前后对比：蓝色楼梯改为铜色](docs/screenshots/benchmarks/before-after-copper-stair-768.jpg) | ![前后对比：沙发遮罩局部重绘](docs/screenshots/benchmarks/before-after-mask-inpaint-768.jpg) |

### 招募 Beta 测试者

Echapic Art v1.0.7 正在寻找外部测试者。如果你有一台带 NVIDIA GPU（6 GB 及以上）的 Windows PC，请实际修一张图并告诉我们哪里出问题：

- 按下方步骤安装，打开 `/mobile`，运行一次图像到图像编辑。
- 记录 GPU、显存、分辨率、速度档位，以及你的预期与实际结果。
- 在 [GitHub Issues](https://github.com/nguyenminhhieu19nht/Echapic-Art/issues) 提交 issue。截图有帮助；不要粘贴私密照片、提示词或完整日志。

### 快速开始

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
.\scripts\fetch-models.ps1 -Model all
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
.\Start-ComfyUI.bat
```

打开 `http://127.0.0.1:8188/mobile`。详见 [`docs/SETUP.md`](docs/SETUP.md)。

### 安全与隐私

- 服务器默认只监听 `127.0.0.1`。**不要使用 `--listen 0.0.0.0`**，不要做路由器端口转发。
- 手机访问只用 **Tailscale Serve**，不要运行 `tailscale funnel`，不要把链接或 tailnet 分享给不可信设备；保持设备审批/ACL 开启，完成后运行 `Remote-Access-Off.bat`。
- **两个可选锁（v1.0.5）。** 两者默认关闭。**令牌锁**接受启动令牌，来自 `LCIM_AUTH_TOKEN` 或 `custom_nodes/local_mobile_editor/data/auth-token.txt`；**密码锁**接受任意已保存密码。开启任一锁后，远程客户端须用令牌或密码解锁，开启前的对话框会说明受保护范围。有锁时启用限流（`429`）、防爆破锁定、`Origin`/`Host` 校验与 `data/audit.log`。运行 `Reset-Auth.bat` 删除 `auth-config.json`，两个锁立即恢复关闭。
- **ComfyUI 核心没有登录。** 锁层覆盖 `/mobile/*` 及编辑器使用的 ComfyUI 路由，但原生 ComfyUI 节点界面与未覆盖路由仍未认证。请把远程访问视为 **RCE** 风险：使用 tailnet ACL、可信设备，必要时使用独立 Windows 用户或虚拟机。
- 用完后关闭：`tailscale serve --https=443 off`。

### 技术审计与限制

- **ControlNet Canny 暂时锁定（`controlnet_ready: false`）。** 2.16 GB 模型已安装，但 ComfyUI 0.45.0 在 `QwenImageDiffsynthControlnet` 中报错：`Wan21().process_in` 用 5D mean/std `[1,16,1,1,1]` 处理 4D latent `[1,16,30,40]`，广播成 `[16,16,30,40]`，触发 `RuntimeError: expanded size ... 1 vs 16`。应用自动回退到 `VAEEncode` + 低 denoise + 提示词；上游修复后再打开标志。
- **PuLID / InstantID 不支持 Qwen Image 2.1。** ComfyUI 0.45.0 没有兼容节点；InstantID 依赖 SDXL/InsightFace + `onnxruntime`；PhotoMaker 缺模型且架构不兼容。用参考图 + 提示词 + 主体锁定保持一致性。
- **6 GB 显存：** SAM、BiRefNet、512 文字生成已在 RTX 3050 Laptop 验证。保持 768，避免叠加重型模型。
- **AI 不保证像素完全一致。** 始终查看前后对比并评估结果。

完整说明：[`docs/PRODUCT.md`](docs/PRODUCT.md)。

---

## Credits

Echapic Art is the editor layer around these open projects:

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI) — local inference engine.
- [Qwen Image 2.1](https://github.com/QwenLM/Qwen-Image-2.1) — image editing and generation models.
- [SAM 3.1](https://huggingface.co/Comfy-Org/sam3.1) — tap-to-mask segmentation.
- [BiRefNet](https://huggingface.co/Comfy-Org/BiRefNet) — background removal.
- [Ollama](https://ollama.com/) — optional local VLM server.
- [Tailscale](https://tailscale.com/) — optional private remote access.

Model weights are **not** included in this repository. They are downloaded from their official sources under their own licenses. The Echapic Art editor code is released under the [MIT license](LICENSE).

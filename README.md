# Echapic Art

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Privacy: local by default](https://img.shields.io/badge/privacy-local%20by%20default-2fb7a6.svg)](#security-and-privacy)
[![Version](https://img.shields.io/badge/version-1.0.4--beta-087b70.svg)](CHANGELOG.md)
[![Status](https://img.shields.io/badge/status-beta-f5a623.svg)](#beta-testers-wanted)

> **Beta · v1.0.4-beta.** Echapic Art now ships an access-token layer for remote access, a hardware-aware Windows installer and measured GPU benchmarks. **Testers wanted:** run it on your own machine, then send feedback through [GitHub Issues](https://github.com/nguyenminhhieu19nht/Echapic-Art/issues). See [Beta testers wanted](#beta-testers-wanted) below.

**Local, private Image-to-Image photo editing for Windows.** Echapic Art runs ComfyUI + Qwen Image 2.1 on your own GPU, with a mobile-first web/PWA interface. **E**dit · **Cha**nge · **Pic**ture · **Art**.

**Latest release: v1.0.4-beta (2026-12-07)** · [Changelog](CHANGELOG.md) · [Detailed product guide](docs/PRODUCT.md)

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

### What is new in v1.0.4-beta

- **Access token for remote access** — `/mobile` and the ComfyUI routes it uses now require a token from non-loopback or forwarded clients. Generated token in `data/auth-token.txt`, `#token=` URL, unlock screen, per-client rate limits, `429` lock, `Origin`/`Host` checks and `data/audit.log`.
- **Hardware-aware Windows installer** — `Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` detects GPU/VRAM and writes `editor-config.json`, reusing an existing runtime token.
- **Image-to-Image first** — the repo, docs and landing page now frame local, private **image-to-image** as the core service; SAM 3.1, BiRefNet, Text-to-Image and the VLM are supporting tools.
- **Measured benchmarks** — real timings on an RTX 3050 6 GB for 512/768 at fast/balanced/max, mask inpaint, SAM and BiRefNet, with Before/After images.
- **ComfyUI compatibility check** — `test-comfy-compat.py` and `scripts/verify-workflow.ps1`.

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

Echapic Art v1.0.4-beta is looking for outside testers. If you have a Windows PC with an NVIDIA GPU (6 GB or more), try one real edit and tell us what broke:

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
- **Access token (v1.0.4-beta).** Requests from a non-loopback address, a forwarded client (Tailscale Serve) or a non-loopback `Host` need a token. It comes from `LCIM_AUTH_TOKEN` or the generated `custom_nodes/local_mobile_editor/data/auth-token.txt` and is printed once on startup. Open `.../mobile#token=<token>` once; the app stores it and removes it from the URL. Rate limits (`429`), a brute-force lock, `Origin`/`Host` checks and `data/audit.log` are included.
- **ComfyUI core has no login.** The token layer covers `/mobile/*` and the ComfyUI routes the editor uses, but the raw ComfyUI node UI and uncovered routes are still unauthenticated. Treat remote access as **remote code execution (RCE)** exposure: use tailnet ACLs, trusted devices and a separate Windows user or VM for untrusted access.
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

### Mới trong v1.0.4-beta

- **Token truy cập khi truy cập từ xa**: `/mobile` và các route ComfyUI liên quan yêu cầu token khi client không phải loopback hoặc có header chuyển tiếp. Token sinh ở `data/auth-token.txt`, URL `#token=`, màn hình mở khoá, rate-limit theo client, khoá `429`, kiểm tra `Origin`/`Host`, `data/audit.log`.
- **Bộ cài Windows dò phần cứng**: `Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` dò GPU/VRAM và ghi `editor-config.json`, tái sử dụng token runtime đã có.
- **Image-to-Image là trọng tâm**: repo, tài liệu và trang giới thiệu đặt **chỉnh sửa image-to-image cục bộ, riêng tư** làm dịch vụ chính; SAM 3.1, BiRefNet, Tạo ảnh từ văn bản và VLM là công cụ hỗ trợ.
- **Benchmark thực tế**: đo trên RTX 3050 6 GB cho 512/768 ở fast/balanced/max, mask inpaint, SAM và BiRefNet, kèm ảnh Trước/Sau.
- **Kiểm tra tương thích ComfyUI**: `test-comfy-compat.py` và `scripts/verify-workflow.ps1`.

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

Echapic Art v1.0.4-beta cần tester bên ngoài. Nếu bạn có PC Windows với GPU NVIDIA (từ 6 GB), hãy thử một lượt chỉnh ảnh thật và cho biết chỗ nào hỏng:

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
- **Token truy cập (v1.0.4-beta).** Request từ địa chỉ không phải loopback, client chuyển tiếp (Tailscale Serve) hoặc `Host` không loopback cần token. Token lấy từ `LCIM_AUTH_TOKEN` hoặc `custom_nodes/local_mobile_editor/data/auth-token.txt` (in một lần lúc khởi động). Mở `.../mobile#token=<token>` một lần; app lưu token và xoá khỏi URL. Có rate-limit (`429`), khoá chống dò, kiểm tra `Origin`/`Host` và `data/audit.log`.
- **ComfyUI lõi không có đăng nhập.** Lớp token phủ `/mobile/*` và các route ComfyUI mà editor dùng, nhưng giao diện node ComfyUI gốc và route ngoài phạm vi vẫn chưa xác thực. Hãy coi truy cập từ xa là nguy cơ **RCE**: dùng ACL tailnet, thiết bị tin cậy, và user/VM riêng nếu cần.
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

### v1.0.4-beta 新增

- **远程访问令牌**：来自非回环地址、转发客户端（Tailscale Serve）或非回环 `Host` 的请求需要令牌。令牌生成于 `data/auth-token.txt`，支持 `#token=` URL、解锁界面、按客户端限流、`429` 锁定、`Origin`/`Host` 校验与 `data/audit.log`。
- **硬件感知的 Windows 安装器**：`Setup-Echapic-Art.bat` → `Install-Echapic-Art.ps1` 检测 GPU/显存并写入 `editor-config.json`，复用运行时已有令牌。
- **以图像到图像为核心**：仓库、文档与落地页把**本机私密图像到图像**作为主服务；SAM 3.1、BiRefNet、文字生成与 VLM 为辅助工具。
- **实测基准**：在 RTX 3050 6 GB 上实测 512/768 的 fast/balanced/max、遮罩局部重绘、SAM 与 BiRefNet，并附前后对比图。
- **ComfyUI 兼容检查**：`test-comfy-compat.py` 与 `scripts/verify-workflow.ps1`。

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

Echapic Art v1.0.4-beta 正在寻找外部测试者。如果你有一台带 NVIDIA GPU（6 GB 及以上）的 Windows PC，请实际修一张图并告诉我们哪里出问题：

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
- **访问令牌（v1.0.4-beta）。** 来自非回环地址、转发客户端（Tailscale Serve）或非回环 `Host` 的请求需要令牌。令牌来自 `LCIM_AUTH_TOKEN` 或生成的 `custom_nodes/local_mobile_editor/data/auth-token.txt`（启动时打印一次）。打开一次 `.../mobile#token=<token>`；应用保存令牌并从 URL 移除。包含限流（`429`）、防爆破锁定、`Origin`/`Host` 校验与 `data/audit.log`。
- **ComfyUI 核心没有登录。** 令牌层覆盖 `/mobile/*` 及编辑器使用的 ComfyUI 路由，但原生 ComfyUI 节点界面与未覆盖路由仍未认证。请把远程访问视为 **RCE** 风险：使用 tailnet ACL、可信设备，必要时使用独立 Windows 用户或虚拟机。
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

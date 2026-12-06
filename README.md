# Echapic Art

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Privacy: local by default](https://img.shields.io/badge/privacy-local%20by%20default-2fb7a6.svg)](#security-and-privacy)
[![Version](https://img.shields.io/badge/version-1.0.3-087b70.svg)](CHANGELOG.md)

**Local AI photo editor for Windows.** Echapic Art runs ComfyUI + Qwen Image 2.1 on your own GPU, with a mobile-first web/PWA interface. **E**dit · **Cha**nge · **Pic**ture · **Art**.

**Latest release: v1.0.3 (2026-12-06)** · [Changelog](CHANGELOG.md) · [Detailed product guide](docs/PRODUCT.md)

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文) · [Setup](docs/SETUP.md) · [Features](docs/FEATURES.md) · [UI tour](docs/UI.md) · [Security](SECURITY.md) · [Landing page](https://nguyenminhhieu19nht.github.io/Echapic-Art/)

![Echapic Art on desktop](docs/screenshots/main-desktop.png)

---

## English

### 30-second overview

| | |
|---|---|
| **What** | A private AI photo editor: masks, inpaint/outpaint, background replacement, text-to-image and VLM planning. |
| **Where** | On your Windows PC. The phone only sends requests over your own Tailscale network. |
| **Cost** | No per-image fee and no cloud image API in the default setup. Only your electricity and hardware. |
| **Interface** | One PWA at `/mobile` (alias `/editor`), installable on Android/iOS, desktop and mobile layouts. |
| **Default language** | English. Vietnamese and Chinese are available in Settings. |
| **License** | MIT for the editor code. Models keep their own licenses. |

### Four editing modes

| Mode | Badge | What it does |
|---|---|---|
| **Manual** | M | Full control: mask, SAM object select, strength, framing, background, forecast, VLM and approval. |
| **Direct** | D | Sends image + prompt + settings straight to Qwen. No forecast, VLM or approval. |
| **Automatic** | A | The VLM chooses denoise, resolution, speed, locks and preset, then explains why. |
| **Text-to-Image** | T | Starts from a blank canvas, shows the aspect ratio and prompt inline, draws a first draft, then switches to Manual. |

### What is new in v1.0.3

- **SAM 3.1 tap-to-mask** — tap an object once; a real segmentation mask comes back.
- **BiRefNet background cutout** — local background removal, not prompt-only.
- **Text-to-image** — `LcimEmptyQwenLatent` creates a draft with the installed Qwen model; now the 4th editing mode.
- **Mask drafts in IndexedDB** — reload or a crashed tab no longer loses the painted area.
- **VRAM handshake** — releases Ollama VRAM (`keep_alive: 0`) before a render.
- **Split Before/After** — drag a slider to compare one region.
- **Colour fidelity** — original pixels outside the mask + CIELAB Reinhard match + chroma blend.
- **Prompt recipes** — apply high-scoring runs from the local journal in one tap.
- **Privacy controls** — no prompt logging, delete inputs after a run, offline mode, purge all local data.
- **Hardware tiers, Chinese UI, app background** — image/GIF background with opacity, blur, fit, X/Y offset, zoom/crop, position and scroll; stored in IndexedDB.
- **Docs and app default to English**, then Vietnamese, then Chinese.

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
- **ComfyUI has no login.** Anyone who can reach it can read inputs/results, submit jobs and run Python through custom nodes. Treat remote access as **remote code execution (RCE)** exposure: use tailnet ACLs, trusted devices and a separate Windows user or VM for untrusted access.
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

**Echapic Art** là trình chỉnh sửa ảnh AI chạy cục bộ trên Windows, dùng ComfyUI + Qwen Image 2.1 trên GPU của bạn. Giao diện PWA tối ưu cho điện thoại và máy tính, mở tại `/mobile` (alias `/editor`).

| | |
|---|---|
| **Làm gì** | Mask, inpaint/outpaint, thay nền, tạo ảnh từ văn bản, VLM lập kế hoạch và dự đoán. |
| **Chạy ở đâu** | Trên PC Windows của bạn. Điện thoại chỉ gửi yêu cầu qua Tailscale riêng. |
| **Chi phí** | Không phí theo lượt, không API ảnh đám mây trong cấu hình mặc định. |
| **Ngôn ngữ mặc định** | Tiếng Anh; đổi sang Tiếng Việt hoặc 中文 trong Cài đặt. |
| **Giấy phép** | Mã editor theo MIT; model giữ giấy phép riêng. |

### Bốn chế độ chỉnh sửa

| Chế độ | Huy hiệu | Hành vi |
|---|---|---|
| **Thủ công** | M | Đầy đủ mask, SAM, mức độ, khung hình, nền, dự đoán, VLM và duyệt. |
| **Trực tiếp** | D | Gửi ảnh + prompt + thiết lập thẳng đến Qwen; bỏ VLM/duyệt/dự đoán. |
| **Tự động** | A | VLM chọn denoise, độ phân giải, tốc độ, khóa và preset, kèm lý do. |
| **Tạo ảnh từ văn bản** | T | Bắt đầu từ canvas trống, hiện tỷ lệ khung và prompt ngay trong form, vẽ bản nháp rồi chuyển sang Thủ công. |

### Mới trong v1.0.3

- **SAM 3.1 tap-to-mask**: chạm một điểm, nhận mask vật thể thật.
- **BiRefNet tách nền**: chạy model cục bộ, không chỉ dựa vào prompt.
- **Tạo ảnh từ văn bản** bằng `LcimEmptyQwenLatent`; nay là chế độ thứ 4.
- **Lưu nháp mask trong IndexedDB**: reload hoặc tab bị đóng không mất vùng tô.
- **Giải phóng VRAM Ollama** (`keep_alive: 0`) trước khi vẽ.
- **Chia đôi Trước/Sau** bằng thanh kéo.
- **Giữ màu gốc**: ghép pixel ngoài mask + CIELAB Reinhard + hòa trộn sắc độ.
- **Kho công thức prompt** từ nhật ký chạy điểm cao.
- **Kiểm soát quyền riêng tư**: không ghi prompt, tự xóa ảnh đầu vào, chế độ ngoại tuyến, xóa toàn bộ dữ liệu.
- **Phân tầng phần cứng, giao diện tiếng Trung, hình nền ứng dụng** (ảnh/GIF, độ mờ, làm mờ, cách khớp, dịch X/Y, phóng/cắt, vị trí, cuộn; nút đặt lại vẫn giữ tệp).
- **Tài liệu và app mặc định tiếng Anh**, sau đó Tiếng Việt, rồi 中文.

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
- **ComfyUI không có đăng nhập.** Ai vào được có thể đọc ảnh, gửi job và chạy Python qua custom node. Hãy coi đây là nguy cơ **RCE**: dùng ACL tailnet, thiết bị tin cậy, và user/VM riêng nếu cần.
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

**Echapic Art** 是一款在 Windows 本机 GPU 上运行的 AI 修图工具，基于 ComfyUI + Qwen Image 2.1，提供手机优先的 PWA 界面，地址为 `/mobile`（别名 `/editor`）。

| | |
|---|---|
| **功能** | 遮罩、局部重绘/扩图、换背景、文字生成图片、VLM 规划与预测。 |
| **运行位置** | 你自己的 Windows PC；手机只通过私有 Tailscale 发送请求。 |
| **费用** | 默认配置不按张收费，也不调用云端图片 API。 |
| **默认语言** | 英语；可在设置中切换为 Tiếng Việt 或中文。 |
| **许可证** | 编辑器代码 MIT；模型保留各自许可证。 |

### 四种编辑模式

| 模式 | 徽标 | 行为 |
|---|---|---|
| **手动** | M | 完整遮罩、SAM、强度、构图、背景、预测、VLM 与审批。 |
| **直接** | D | 图片 + 提示词 + 设置直接发给 Qwen，跳过预测/VLM/审批。 |
| **自动** | A | VLM 选择 denoise、分辨率、速度、锁定与预设，并说明理由。 |
| **文字生成** | T | 从空白画布开始，在表单内显示比例与提示词，生成初稿后切到手动模式。 |

### v1.0.3 新增

- **SAM 3.1 点选遮罩**：点一下即可获得真实物体遮罩。
- **BiRefNet 抠图**：本地背景移除，不再只靠提示词。
- **文字生成图片**：使用 `LcimEmptyQwenLatent`，现为第 4 种编辑模式。
- **IndexedDB 遮罩草稿**：刷新或标签崩溃后不丢失涂抹区域。
- **VRAM 握手**：渲染前释放 Ollama 显存（`keep_alive: 0`）。
- **前后分割对比**：拖动滑杆比较局部。
- **颜色保真**：遮罩外原始像素 + CIELAB Reinhard + 色度混合。
- **提示词配方**：一键应用本地日志中的高分运行。
- **隐私控制**：不记录提示词、运行后删除输入、离线模式、清除全部本地数据。
- **硬件分层、中文界面、应用背景**（图片/GIF，可调透明度、模糊、适配、X/Y 偏移、缩放/裁剪、位置、滚动；重置保留文件）。
- **文档与应用默认英语**，其次越南语，最后中文。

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
- **ComfyUI 没有登录。** 能访问的人可以读取图片、提交任务并通过自定义节点运行 Python，等同于 **RCE** 风险。请使用 tailnet ACL、可信设备，必要时使用独立 Windows 用户或虚拟机。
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

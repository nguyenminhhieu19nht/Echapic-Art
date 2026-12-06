# Changelog

All notable changes to Echapic Art. Newest first. Each release is written **English → Tiếng Việt → 中文**.

---

## v1.0.3 — 2026-12-06

### English

**Real local tools, four editing modes, privacy and a safer remote story.**

- **SAM 3.1 tap-to-mask** — new `POST /mobile/sam-mask`; tap one point and receive a real segmentation mask. Verified on GPU in 3.6 s. Flood-fill remains the fallback when the model is missing.
- **BiRefNet background cutout** — new `POST /mobile/background-cutout`; local background removal in 3.0 s, then the background is painted as the editable mask.
- **Text-to-image** — `LcimEmptyQwenLatent` draws a first draft with the installed Qwen model (512 px in 69.7 s). It is now the **fourth editing mode** (`T`), not a separate button; after the draft the app switches to Manual.
- **Mask drafts in IndexedDB** — the painted region survives reload, a closed tab or a crash, keyed by tab + image fingerprint. Can be disabled and deleted.
- **VRAM handshake** — before a render the backend asks Ollama to release VRAM with `keep_alive: 0`; Settings → Data shows the current state.
- **Split Before/After** — a draggable line compares one region of the source and result.
- **Colour fidelity** — original pixels outside the mask + CIELAB Reinhard match on a/b + optional chroma/luminosity blend.
- **Prompt recipes** — high-scoring journal runs can be applied in one tap.
- **Privacy controls** — no prompt logging, delete uploaded inputs after a run, offline mode, network audit, purge all local history and temp data.
- **Hardware tiers** — VRAM is read from `/system_stats` and applied once; Auto/Manual in Settings.
- **Chinese UI** — `zh.js` with English fallback; new documentation order is English → Vietnamese → Chinese.
- **App background** — upload an image or GIF, then adjust opacity, blur, readability overlay, fit, X/Y offset, zoom/crop, position and scroll; reset keeps the file. Stored in IndexedDB, never uploaded.
- **Docs and app default to English** — the repo, PWA and new screenshots use English first.
- **Tailscale safety guide** — Serve only, never `tailscale funnel`, no port forwarding; keep device approval/ACLs on and run Remote-Access-Off.bat when done; ComfyUI has no login, so remote access is documented as an RCE risk.
- **Scripts** — `scripts/fetch-models.ps1`, `launcher.py`, `install.sh` (macOS/Linux helpers are written but not verified on those systems).

**Technical audit and limits**

- **ControlNet Canny is locked (`controlnet_ready: false`).** The 2.16 GB model is installed, but ComfyUI 0.45.0 fails inside `QwenImageDiffsynthControlnet`: `Wan21().process_in` uses 5D mean/std `[1,16,1,1,1]` on a 4D latent `[1,16,30,40]`, broadcasts to `[16,16,30,40]` and raises `RuntimeError: expanded size ... 1 vs 16`. The app falls back to `VAEEncode` + low denoise + prompt. Re-enable after an upstream fix.
- **PuLID / InstantID are not supported on Qwen Image 2.1.** No compatible nodes in ComfyUI 0.45.0; InstantID targets SDXL/InsightFace + `onnxruntime`; PhotoMaker needs a missing, incompatible model. Identity uses reference images, prompts and the identity lock.
- **CI workflow skipped:** the GitHub token has `repo`, `gist`, `read:org` but not `workflow`, so `.github/workflows/verify.yml` was not added.

### Tiếng Việt

**Công cụ cục bộ thật, bốn chế độ chỉnh sửa, quyền riêng tư và truy cập từ xa an toàn hơn.**

- **SAM 3.1 tap-to-mask** — route `POST /mobile/sam-mask`; chạm một điểm, nhận mask segmentation thật (3,6 s trên GPU). Flood-fill vẫn là fallback khi thiếu model.
- **BiRefNet tách nền** — `POST /mobile/background-cutout` (3,0 s); vùng nền được tô làm mask để thay thế.
- **Tạo ảnh từ văn bản** — `LcimEmptyQwenLatent` vẽ bản nháp bằng Qwen đã cài (512 px trong 69,7 s). Nay là **chế độ thứ 4** (`T`), không còn nút riêng; sau khi tạo, app chuyển sang Thủ công.
- **Nháp mask trong IndexedDB** — vùng tô sống qua reload/đóng tab/crash, theo tab + fingerprint ảnh; tắt và xóa được.
- **VRAM handshake** — trước khi vẽ, backend gọi Ollama `keep_alive: 0`; Cài đặt → Dữ liệu hiện trạng thái.
- **Chia đôi Trước/Sau** — thanh kéo so sánh một vùng.
- **Giữ màu gốc** — ghép pixel ngoài mask + CIELAB Reinhard kênh a/b + hòa trộn chroma/luminosity.
- **Kho công thức prompt** — áp dụng lượt chạy điểm cao trong nhật ký bằng một chạm.
- **Quyền riêng tư** — không ghi prompt, tự xóa ảnh đầu vào, chế độ ngoại tuyến, kiểm tra mạng, xóa toàn bộ lịch sử/dữ liệu tạm.
- **Phân tầng phần cứng** — đọc VRAM từ `/system_stats`, áp một lần; Auto/Manual trong Cài đặt.
- **Giao diện tiếng Trung** — `zh.js`, fallback tiếng Anh; thứ tự tài liệu mới: English → Tiếng Việt → 中文.
- **Hình nền ứng dụng** — tải ảnh/GIF, chỉnh độ mờ, làm mờ, lớp phủ, cách khớp, vị trí, cuộn; lưu IndexedDB, không upload.
- **Mặc định tiếng Anh** — repo, PWA và ảnh giao diện mới dùng tiếng Anh trước.
- **An toàn Tailscale** — chỉ dùng **Tailscale Serve**, không chạy `tailscale funnel`, không chia sẻ link hoặc tailnet cho thiết bị lạ; bật phê duyệt thiết bị/ACL; chạy `Remote-Access-Off.bat` khi xong. ComfyUI không có đăng nhập nên truy cập từ xa được ghi nhận là nguy cơ RCE.
- **Script** — `scripts/fetch-models.ps1`, `launcher.py`, `install.sh` (bản macOS/Linux đã viết nhưng chưa kiểm chứng).

**Audit kỹ thuật và giới hạn**

- **ControlNet Canny tạm khóa (`controlnet_ready: false`).** Model 2,16 GB đã có, nhưng ComfyUI 0.45.0 lỗi trong `QwenImageDiffsynthControlnet`: `Wan21().process_in` dùng mean/std 5D `[1,16,1,1,1]` cho latent 4D `[1,16,30,40]`, broadcast `[16,16,30,40]` → `RuntimeError: expanded size ... 1 vs 16`. App tự dùng `VAEEncode` + denoise thấp + prompt; bật lại sau khi upstream sửa.
- **PuLID / InstantID chưa hỗ trợ Qwen Image 2.1.** Không có node tương thích trong ComfyUI 0.45.0; InstantID gắn SDXL/InsightFace + `onnxruntime`; PhotoMaker thiếu model và không hợp kiến trúc. Giữ chủ thể bằng ảnh tham chiếu, prompt và khóa chủ thể.
- **Bỏ qua CI:** token GitHub có `repo`, `gist`, `read:org` nhưng không có `workflow`, nên không thêm `.github/workflows/verify.yml`.

### 中文

**真正的本地工具、四种编辑模式、隐私与更安全的远程访问。**

- **SAM 3.1 点选遮罩** — 新增 `POST /mobile/sam-mask`；点一下即可获得真实分割遮罩（GPU 3.6 秒）。缺少模型时回退到 flood-fill。
- **BiRefNet 抠图** — 新增 `POST /mobile/background-cutout`（3.0 秒），背景区域作为可编辑遮罩。
- **文字生成图片** — `LcimEmptyQwenLatent` 用已安装的 Qwen 生成初稿（512 px 69.7 秒），现为**第 4 种模式**（`T`），不再是单独按钮；生成后切到手动模式。
- **IndexedDB 遮罩草稿** — 按标签 + 图片指纹保存，刷新/关闭/崩溃后不丢失；可关闭和删除。
- **VRAM 握手** — 渲染前让 Ollama 以 `keep_alive: 0` 释放显存；设置 → 数据可见状态。
- **前后分割对比** — 拖动分隔线比较局部。
- **颜色保真** — 遮罩外原始像素 + CIELAB Reinhard a/b 匹配 + 可选色度/亮度混合。
- **提示词配方** — 一键应用日志中的高分运行。
- **隐私控制** — 不记录提示词、运行后删除上传输入、离线模式、网络审计、清除全部本地历史与临时数据。
- **硬件分层** — 从 `/system_stats` 读取显存并应用一次；设置中可自动/手动。
- **中文界面** — `zh.js`，缺失时回退英语；文档顺序改为 English → Tiếng Việt → 中文。
- **应用背景** — 上传图片/GIF，可调透明度、模糊、可读性遮罩、适配、位置、滚动；存入 IndexedDB，从不上传。
- **默认英语** — 仓库、PWA 与新的界面截图优先英语。
- **Tailscale 安全** — 只用 **Tailscale Serve**，不要运行 `tailscale funnel`，不要把链接或 tailnet 分享给不可信设备；保持设备审批/ACL 开启，完成后运行 `Remote-Access-Off.bat`。ComfyUI 没有登录，因此远程访问视为 RCE 风险。
- **脚本** — `scripts/fetch-models.ps1`、`launcher.py`、`install.sh`（macOS/Linux 辅助脚本已编写但未实测）。

**技术审计与限制**

- **ControlNet Canny 暂时锁定（`controlnet_ready: false`）。** 2.16 GB 模型已安装，但 ComfyUI 0.45.0 在 `QwenImageDiffsynthControlnet` 中报错：`Wan21().process_in` 用 5D mean/std `[1,16,1,1,1]` 处理 4D latent `[1,16,30,40]`，广播为 `[16,16,30,40]`，触发 `RuntimeError: expanded size ... 1 vs 16`。应用回退到 `VAEEncode` + 低 denoise + 提示词；上游修复后再开启。
- **PuLID / InstantID 不支持 Qwen Image 2.1。** ComfyUI 0.45.0 无兼容节点；InstantID 依赖 SDXL/InsightFace + `onnxruntime`；PhotoMaker 缺模型且架构不兼容。用参考图、提示词与主体锁定保持一致性。
- **跳过 CI：** GitHub token 只有 `repo`、`gist`、`read:org`，没有 `workflow`，因此未添加 `.github/workflows/verify.yml`。

---

## v1.0.2 — 2026-12-06

### English

- **Download all images (ZIP)** for two or more results, built offline in the browser.
- **Full-screen source preview** from a thumbnail.
- **Five-job queue limit** for separate edits; later jobs wait.
- **Single-scroll VLM reasoning** — the original request starts collapsed.
- **Language-correct review** and visible Shrink/Expand feedback.
- **Clear-paint icon** (trash + pencil) and a fifth public release of polish.

### Tiếng Việt

- **Tải tất cả ảnh (ZIP)** khi có từ hai kết quả, tạo offline trong trình duyệt.
- **Xem ảnh gốc toàn màn hình** từ ảnh thu nhỏ.
- **Giới hạn 5 job** cho Xử lý theo lượt; job sau chờ.
- **Suy luận VLM một vùng cuộn** — yêu cầu gốc thu gọn.
- **Đánh giá đúng ngôn ngữ** và phản hồi Co/Giãn rõ ràng.
- **Icon xóa nét tô** (thùng rác + bút) và nhiều chỉnh chu.

### 中文

- 两个以上结果时可**下载全部图片（ZIP）**，浏览器离线打包。
- 缩略图可**全屏查看原图**。
- 逐张处理**最多 5 个任务**排队。
- **单区域滚动的 VLM 推理**，原始请求默认折叠。
- **按界面语言评估**，收缩/扩张有可见反馈。
- **清除涂抹图标**（垃圾桶 + 铅笔）及细节打磨。

---

## v1.0.1 — 2026-12-06

### English

- Hand is the default tool; a quick Brush/Eraser/Hand row and Undo/Redo/Clear paint sit outside the Tools sheet, with Ctrl+Z / Ctrl+Y.
- Fixed Shrink/Expand with coverage percentage, toast and pulse.
- M/D/A badge replaces the old select.
- Privacy-first README, SECURITY, LICENSE, landing page, sitemap and robots.
- Runtime extraction fails fast with a clear message when the archive is missing.

### Tiếng Việt

- Bàn tay là mặc định; hàng Cọ/Tẩy/Bàn tay và Hoàn tác/Làm lại/Xóa nét tô nằm ngoài Tools, có Ctrl+Z / Ctrl+Y.
- Sửa Co/Giãn: hiện phần trăm, toast và pulse.
- Huy hiệu M/D/A thay select cũ.
- README privacy-first, SECURITY, LICENSE, landing page, sitemap, robots.
- `prepare-runtime.ps1` báo lỗi sớm khi thiếu gói runtime.

### 中文

- 默认抓手；画笔/橡皮/抓手与撤销/重做/清除涂抹在工具面板外，支持 Ctrl+Z / Ctrl+Y。
- 修复收缩/扩张，显示覆盖率、提示与脉冲。
- 用 M/D/A 徽标替代旧下拉框。
- 隐私优先 README、SECURITY、LICENSE、落地页、sitemap 与 robots。
- 缺少运行时压缩包时 `prepare-runtime.ps1` 立即给出清晰错误。

---

## v1.0.0 — 2026-12-05

### English

- First public release: ComfyUI + Qwen Image 2.1, mask inpainting, outpainting, VLM planner, approval gate, forecast, tabs, themes, tips and a phone-friendly PWA.

### Tiếng Việt

- Bản public đầu tiên: ComfyUI + Qwen Image 2.1, inpaint bằng mask, outpaint, VLM lập kế hoạch, cổng duyệt, dự đoán, tab, theme, tips và PWA cho điện thoại.

### 中文

- 首个公开版本：ComfyUI + Qwen Image 2.1、遮罩局部重绘、扩图、VLM 规划、审批门、预测、标签、主题、提示与手机 PWA。

---

Older development notes: [`docs/DEV-HISTORY.md`](docs/DEV-HISTORY.md).

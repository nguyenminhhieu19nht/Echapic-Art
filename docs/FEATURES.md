# Features and settings

**Echapic Art v1.0.7.** The interface defaults to English; Vietnamese and Chinese are in Settings. This page is the reference for what each control does. For the narrative product guide, see [`PRODUCT.md`](PRODUCT.md).

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文)

---

## v1.0.7 — what is new

- **Run mode (Album panel).** **Classic** uploads and runs one image at a time (window = 1). **Album** runs a window; the default window is **2** for 6 GB VRAM and can be **1 / 2 / 4 / 8 / 16**. **Sliding** keeps the window full; **Wave** drains a block before starting the next. Sliding and Wave only apply when Window > 1; the in-panel explainer says so.
- **Stable uploads.** Uploads are serialized with unique UUID names and retried 3× (1.5 s → 3 s → 5 s) on network errors or HTTP 429/502/503. Each picked file is copied into an independent Blob before it is stored in IndexedDB.
- **Clear all source images.** A **Clear all** button beside the Source images title clears the images, states, temp refs, the tab's IndexedDB album files and the file picker.
- **Dark lighting / skin tone / garments.** Luminance and a crude skin-tone CIELAB are measured before the VLM plans. A dark scene locks the low-key lighting; the original skin tone is preserved; stockings and unmentioned garments stay intact.
- **Line blueprint.** *Draw line / structural edges* asks the VLM for a structural description and feeds a real **Canny** edge map to the Qwen encoder as a reference — without the broken ControlNet.
- **Mask seam.** Feather blur scales 12–20 px (up to 40 px via the **Mask feather** slider), the VLM reads the boundary pixels, and `refineResult` runs **Boundary-Ring CIELAB Harmonization** against a ~20 px ring outside the mask.
- **Prompt & knowledge library.** Open **Library** in the Edit request header: six built-in categories, custom variables, **groups**, module create/edit/duplicate/delete, and **AI picks modules**.
- **Learn from the Internet (opt-in).** Off by default (`LCIM_WEB_SEARCH=0`). In its own dialog: search 4–12 samples (DuckDuckGo / Wikimedia, SSRF-blocked), tick or let the VLM choose, then **Distill** into a finished module.
- **UI/UX.** Hidden progress hides Run + Stop + Skip + Hard stop (only *Show progress* remains); Hard stop has no icon; the VLM reasoning sheet reloads from `/mobile/vlm-trace` and offers **Analyze VLM now**; **Download all to Photos (no ZIP)** saves each image with the auth header; the result frame zooms/pans and the **Split** toggle is a compact button on the Before/After bar.

---

## v1.0.7 — những điểm mới

- **Chế độ chạy (bảng Album).** **Tuần tự** tải và chạy từng ảnh (cửa sổ = 1). **Album** chạy theo cửa sổ; mặc định **2** cho 6 GB VRAM, chọn **1 / 2 / 4 / 8 / 16**. **Cuốn chiếu** giữ đầy cửa sổ; **Từng đợt** xong cả khối mới sang khối sau. Cuốn chiếu/Từng đợt chỉ áp dụng khi Cửa sổ > 1; hộp giải thích trong bảng nói rõ.
- **Upload ổn định.** Tải tuần tự, tên UUID, thử lại 3 lần (1,5 → 3 → 5 s) khi lỗi mạng hoặc 429/502/503. Mỗi tệp được sao sang Blob độc lập trước khi lưu IndexedDB.
- **Xóa tất cả ảnh nguồn.** Nút **Xóa tất cả** cạnh tiêu đề Ảnh gốc xóa ảnh, trạng thái, temp, `album-files` của tab và input file.
- **Ánh sáng tối / màu da / trang phục.** Đo độ sáng và tông da CIELAB trước khi VLM lập kế hoạch; cảnh tối khóa low-key, giữ tông da gốc, giữ vớ/tất và trang phục không yêu cầu sửa.
- **Vẽ line cấu trúc.** *Vẽ Line / Khóa nét cấu trúc* cho VLM mô tả cấu trúc và đưa ảnh biên **Canny** vào encoder Qwen làm tham chiếu — không dùng ControlNet lỗi.
- **Khớp mask.** Viền mềm 12–20 px (tới 40 px qua thanh **Độ mềm viền mask**), VLM đọc vùng biên, `refineResult` chạy **Boundary-Ring CIELAB** với vành đai ~20 px ngoài mask.
- **Kho module prompt & tri thức.** Mở **Kho thư viện** ở tiêu đề Yêu cầu: 6 danh mục dựng sẵn, biến tùy chỉnh, **nhóm**, tạo/sửa/nhân bản/xóa module, và **AI tự chọn module**.
- **Học từ Internet (tùy chọn).** Mặc định TẮT (`LCIM_WEB_SEARCH=0`). Dialog riêng: tìm 4–12 ảnh mẫu (DuckDuckGo / Wikimedia, chặn SSRF), tick hoặc để VLM chọn, rồi **Chưng cất** thành module.
- **UI/UX.** Ẩn tiến độ ẩn cả Chạy + Dừng + Bỏ qua + Dừng tất cả (chỉ còn *Hiện tiến độ*); Dừng tất cả không icon; khung suy luận VLM tự tải lại từ `/mobile/vlm-trace` và có **Phân tích VLM ngay**; **Tải tất cả về Ảnh (Không nén ZIP)** lưu từng ảnh kèm auth; khung kết quả zoom/pan và nút **Chia đôi** thu gọn trên thanh Trước/Sau.

---

## v1.0.7 — 新增内容

- **运行模式（相册面板）。** **顺序** 一次上传并运行一张（窗口 = 1）。**相册** 按窗口运行；6 GB 显存默认 **2**，可选 **1 / 2 / 4 / 8 / 16**。**滑动** 保持窗口满载；**分波** 跑完一组再下一组。滑动/分波仅在窗口 > 1 时生效；面板内说明会明示。
- **稳定上传。** 串行上传，唯一 UUID 文件名，遇到网络错误或 429/502/503 时重试 3 次（1.5 → 3 → 5 s）。每个文件先复制为独立 Blob 再存入 IndexedDB。
- **清除全部原图。** 原图标题旁的 **全部清除** 按钮清除图片、状态、临时引用、该标签的 `album-files` 与文件选择框。
- **暗光 / 肤色 / 服装。** 规划前测量亮度与粗略肤色 CIELAB；暗场景锁定 low-key，保留原始肤色，保留丝袜及未被要求修改的服装。
- **结构描线。** *描线 / 结构边缘锁定* 让 VLM 描述结构，并把真实 **Canny** 边缘图作为参考送入 Qwen 编码器——不使用损坏的 ControlNet。
- **遮罩接缝。** 羽化随图在 12–20 px（滑块可至 40 px），VLM 读取边界像素，`refineResult` 对遮罩外约 20 px 环做 **边界环 CIELAB 协调**。
- **提示词与知识模块库。** 在请求标题打开 **资源库**：6 个内置类别、自定义变量、**组**、模块增删改复制，以及 **AI 选模块**。
- **从互联网学习（可选）。** 默认关闭（`LCIM_WEB_SEARCH=0`）。独立对话框：搜索 4–12 张样图（DuckDuckGo / Wikimedia，封锁 SSRF），勾选或让 VLM 选择，再 **提炼** 为模块。
- **UI/UX。** 隐藏进度时同时隐藏 运行 + 停止 + 跳过 + 全部停止（仅留 *显示进度*）；全部停止无图标；VLM 推理面板自动从 `/mobile/vlm-trace` 重载并提供 **立即分析 VLM**；**全部下载到相册（不打包 ZIP）** 带鉴权逐张保存；结果框支持缩放/平移，**分割** 收为 前/后 栏上的小按钮。

---

## English

Echapic Art's core service is local, private **image-to-image** editing: keep the source identity and detail, paint a region to inpaint, expand the frame to outpaint, and match colour in CIELAB so the edit blends in. SAM 3.1, BiRefNet, Text-to-Image and the VLM are supporting tools described further down.

### 1. Four editing modes

| Mode | Badge | Pipeline | Use it when |
|---|---|---|---|
| **Manual** | M | Mask, SAM, outpainting, background, forecast, VLM debate, approval | You want full control and readable reasoning |
| **Direct** | D | Image + prompt + settings only | You know the prompt and want speed |
| **Automatic** | A | `/mobile/vlm-autotune` picks denoise, resolution, speed, locks and preset | You want a strong starting point |
| **Text-to-Image** | T | Blank canvas → `LcimEmptyQwenLatent` → Qwen draft → Manual | You have no source photo |

The mode is chosen from the `M / D / A / T` badge above the form. Text-to-Image is inside this list by design.

### 2. Processing layouts

- **Separate edits** — each source image is its own job inside the tab's **album**. The Album Engine runs a sliding window (default 16) or a wave, uploads per job and cleans temp files after each image. Results appear one by one; one tap **Skip this image** or two taps **Hard stop**. With two or more results, **Download all images (ZIP)** appears; above 20 results the server streams the ZIP.
- **Combine images** — all images and reference groups go into one job; the first image sets the output ratio. Mask/outpainting only runs in this layout.

### 2b. Album Engine

| Control | Behaviour |
|---|---|
| Strategy | `sliding` keeps the window full; `wave` runs a block then the next |
| Window | 4 / 8 / 16 images in flight; default 16 |
| Progress | `done/total` plus the images currently in the window |
| Grid | 60 images per page, seven states: waiting / queued / drawing / done / skipped / stopped / error |
| Skip | One tap cancels this image's upload/VLM or interrupts its GPU job |
| Hard stop | Two taps within two seconds wipe the queue, interrupt the GPU, close the VLM socket and clean temp files; finished images are kept |
| Reload | Original Files live in IndexedDB; above 400 images the reload snapshot is flagged instead of stored |
| Pacing | Upload ≥2400 ms, heavy ≥5600 ms; automatic on remote access, off on loopback |

### 3. Source and references

| Control | Behaviour |
|---|---|
| Add images | One or many files; the first is the main image |
| Paste image | Clipboard paste, with an Android long-press helper |
| Reorder | ↑ / ↓ changes the reference order |
| Reference groups | Extra images with their own positive/negative prompt |
| Viewer | Tap a thumbnail for a full-screen preview |
| Limit | 16 native image slots; beyond that, labelled contact sheets lose detail |

### 4. Region and mask

| Tool | Behaviour |
|---|---|
| Brush / Eraser | Paint or remove the editable region |
| Tap region | Local colour flood fill; adjust tolerance |
| **Object (SAM)** | SAM 3.1 point prompt → real segmentation mask |
| Hand | Pan a zoomed image |
| Magnetic edge | Snap strokes to nearby strong edges |
| Shrink / Expand | Adjust the painted region; shows coverage |
| Protect painted area | Edit only outside the mask |
| Offset cursor | Draw above the finger (default 34 px) |
| Zoom | Pinch, `+ / −`, reset; double-tap resets |
| Undo / Redo / Clear | Full paint history; shortcuts Ctrl+Z / Ctrl+Y |

**SAM 3.1** is a real model (`sam3.1_multiplex_fp16.safetensors`, 1.67 GB). It is a one-point selection: tap an object, wait for the mask, add taps for missing parts, erase excess. Without the model the button hides and **Tap region** remains.

**Mask drafts** are saved to IndexedDB per tab + image fingerprint (debounced 0.7 s) when *Keep mask drafts* is on. They are deleted when the image changes, the mask is cleared, or the setting is turned off.

### 5. Strength and colour

| Control | Range | Notes |
|---|---|---|
| Denoise | 20–100% | Slider, numeric field, 35/55/75/100 presets |
| Structure lock | on/off | Preserve pose, silhouette, layout |
| Identity lock | on/off | Preserve faces, labels, logos |
| Let VLM choose | on/off | Apply the suggested denoise |
| Keep original palette | on/off | Original pixels outside the mask + CIELAB Reinhard |
| Chroma blend | off / colour / luminosity | Blend source colour or light |
| ControlNet strength | 10–120% | Only when structure lock + Canny model are usable |

Effective floors: 0.35 without a mask, 0.20 with a mask/outpaint. Below 50% without a mask the app warns that the result will barely change.

### 6. Framing, background and text-to-image

- **Outpainting** to auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3. The original stays intact; only the new border is masked.
- **Background replacement** from a prompt; the subject edges and light direction are prioritised.
- **AI cutout (BiRefNet)** — local background removal (3.0 s verified); the background is painted as the editable mask.
- **Text-to-image** — `LcimEmptyQwenLatent` uses the installed Qwen model; no extra download or VRAM. 512 px verified in 69.7 s.

### 7. VLM, forecast, review and recipes

| Feature | What it does |
|---|---|
| Three roles | Analyst → planner → critic; each is readable |
| Forecast | One lightweight VLM call 1.6 s after you stop editing |
| Approval | Pause after the debate; edit the final prompt |
| Review | anatomy/fidelity/artifact verdict, score and findings |
| Report | 15 categories with triage status |
| Recipes | High-scoring journal runs, applied in one tap |
| Journal | queued → executing → completed, bounded and local |

The forecast is a prediction, not a render. Review runs three VLM passes and is off by default.

### 8. Settings

| Group | Contents |
|---|---|
| **General** | Language (English default), light/dark, 28 themes, avatar, tips, **app background** |
| **Create** | Default resolution, speed, export format, JPG/WebP quality, credit display |
| **VLM** | VLM on/off, three roles, translation, forecast, critic preset, approval, vibration, compact cards, auto review |
| **Region** | Show mask/outpaint, brush size, cursor offset, magnetic edge, tap tolerance, outpaint ratio, default denoise |
| **Guide** | Searchable guide and tips library |
| **Background** | Remember running jobs, notifications, permission |
| **Data** | Hardware tier, server/VRAM, **Security (Token Lock + Password Lock)**, privacy toggles, network audit, **storage & permanent cleanup**, clear tabs, reset |

**App background** accepts PNG, JPEG, WebP or GIF (about 12 MB max). Controls: show/hide, opacity, blur, readability overlay, fit (cover/contain/stretch/tile), position (centre/top/bottom/left/right), X/Y offset, zoom/crop, scroll and Reset adjustments. The file is a Blob in IndexedDB and is never uploaded.

### 8b. Storage & permanent cleanup

Open **Settings → Data**. The **Storage & permanent cleanup** panel reads `GET /mobile/storage/stats` and lists each item with its live file count, real size and a **Delete permanently** button. **↻ Refresh** re-measures every item and the bar shows the total in use.

| Item | Path / source |
|---|---|
| Temp inputs & processing masks | `input/editor-*`, `prepared-*`, `mask-*`, `sam-*`, `bgcut-*`, `control-*`, `t2i-*` · `temp/` |
| Rendered result images | `output/Qwen_Image_2.1/` · `output/lcim-*` (flagged as permanent) |
| Run journal, VLM reasoning & recipes | `data/run-journal.jsonl` |
| Error reports & security audit log | `data/reports.jsonl` · `data/audit.log` · `logs/*.log` |
| Downloaded references & custom modules | `data/library-refs/` (the six built-in categories are kept) |
| System caches & test data | `__pycache__` · `test-output/` · source `data/` copies |

Four browser items are cleared locally instead: the album queue (`album-files`), mask drafts, the app background + preview cache, and working tabs / job history / UI customisation — the login token is kept so you are not logged out.

**Delete permanently** on a single item asks for a short confirmation, then updates that row to `0 B` and shows a toast with the freed size. **Clean all data (everything to date)** shows the total to be freed, opens a two-step confirmation listing all ten items, and on confirm purges the six disk targets and the four browser stores, reloads the editor to one empty tab and reports the total. **AI models, the ComfyUI core and `auth-config.json`/`auth-token.txt` are never deleted.** The server also sweeps editor temp files older than six hours and empties `temp/` at startup, and refuses a purge with **409** while a GPU job is running.

### 9. Security locks

Both locks are **off by default**, so the editor opens directly and the header chip stays hidden. Turn either on in **Settings → Data → Security**; any enabled token or password opens the editor, and remote clients otherwise get a 401/403.

| Control | What it does |
|---|---|
| **Token Lock** | Enabling first opens `#token-info-dialog`: the current token, its file, the protected routes and a copyable `#token=` link. The token comes from `LCIM_AUTH_TOKEN` or `data/auth-token.txt`. Turning it off shows the security risk warning. |
| **Password Lock** | Add any number of passwords of any length (1 character or more); each is stored only as a salted PBKDF2-SHA256 hash. Several passwords unlock in parallel, and the session lives in `sessionStorage` (reload keeps it, closing the tab clears it). |
| **Recovery card** | Downloads a `.txt` with token state and password names; passwords are never printed. |
| **Reset-Auth.bat** | Deletes `auth-config.json` in the runtime and source folders; both locks return to off immediately (mtime check), no ComfyUI restart. |
| **Forgot password / lost token** | `#recovery-dialog` opens from the unlock screen: use loopback on this PC or run `Reset-Auth.bat`. |

Rate limits (12/30/240 per minute), the brute-force lock, `Origin`/`Host` checks and `data/audit.log` apply whenever a lock is on. Loopback remains exempt by default (`LCIM_AUTH_ALLOW_LOCALHOST=0` to require a token there too).

### 10. Privacy

- **Do not write prompts to the journal** — prompt text becomes `[hidden]`.
- **Delete uploaded inputs after a run** — only the editor's own copies.
- **Offline mode** — blocks requests that leave the device.
- **Network audit** — the last 80 requests.
- **Purge all** — journal, reports, temp uploads, mask drafts and saved tabs.
- The service worker does not cache images, prompts or responses.

### 11. Hardware and speed

| Speed | Steps | Model | Time on 6 GB |
|---|---:|---|---|
| Fast | 8 | Turbo | ~1–2 min at 768 |
| Balanced | 12 | Turbo | Default |
| Maximum | 25 | Base | 10–15 min |

The app reads VRAM from `/system_stats` and applies a tier once. Before a render it releases Ollama VRAM with `keep_alive: 0`.

### 12. Audit and limits

- **ControlNet Canny locked** (`controlnet_ready: false`) because ComfyUI 0.45.0 broadcasts a 5D `Wan21` mean/std over a 4D latent (`RuntimeError: expanded size ... 1 vs 16`). Structure lock uses `VAEEncode` + low denoise + prompt.
- **No PuLID/InstantID** for Qwen Image 2.1; identity is prompt/reference based.
- **AI is not pixel-identical**; compare Before/After and review.
- **Notifications** are local, not server push.
- **Maximum mode** is slow; use it only for final images.

### 13. Benchmarks (RTX 3050 6 GB)

Measured end-to-end through `/prompt`, warm cache. Reference rows are estimates. Full table and Before/After images: [`../README.md#benchmarks-on-a-real-rtx-3050-6-gb`](../README.md#benchmarks-on-a-real-rtx-3050-6-gb).

| Workload | 6 GB measured | 8–12 GB reference | 16+ GB reference |
|---|---:|---:|---:|
| I2I 512 px · Fast / Balanced / Max | 78.5 / 112.2 / 150.9 s | ~45–110 s | ~30–75 s |
| I2I 768 px · Fast / Balanced / Max | 96.6 / 133.8 / 223.6 s | ~55–160 s | ~40–120 s |
| Mask inpaint 768 px · Balanced | 148.8 s | ~85–110 s | ~55–75 s |
| SAM 3.1 / BiRefNet | 9.0 / 4.6 s | ~4–6 / ~2–3 s | ~2–4 / ~1–2 s |

---

## Tiếng Việt

Dịch vụ cốt lõi của Echapic Art là **chỉnh sửa image-to-image cục bộ, riêng tư**: giữ danh tính và chi tiết ảnh gốc, tô vùng để inpaint, mở rộng khung để outpaint, và khớp màu trong CIELAB để kết quả hòa vào ảnh. SAM 3.1, BiRefNet, Tạo ảnh từ văn bản và VLM là công cụ hỗ trợ, mô tả bên dưới.

### 1. Bốn chế độ chỉnh sửa

| Chế độ | Huy hiệu | Pipeline | Dùng khi |
|---|---|---|---|
| **Thủ công** | M | Mask, SAM, outpaint, nền, dự đoán, VLM, duyệt | Cần kiểm soát và đọc được lý do |
| **Trực tiếp** | D | Chỉ ảnh + prompt + thiết lập | Đã biết prompt, cần nhanh |
| **Tự động** | A | `/mobile/vlm-autotune` chọn denoise, độ phân giải, tốc độ, khóa, preset | Muốn điểm khởi đầu tốt |
| **Tạo từ văn bản** | T | Canvas trống → `LcimEmptyQwenLatent` → nháp Qwen → Thủ công | Không có ảnh gốc |

Chọn từ huy hiệu `M / D / A / T` phía trên form. Tạo từ văn bản nằm trong danh sách này.

### 2. Cách xử lý

- **Xử lý theo lượt** — mỗi ảnh một job trong **album** của tab. Album Engine chạy cửa sổ trượt (mặc định 16) hoặc từng đợt, tải ảnh theo từng job và dọn file tạm sau mỗi ảnh. Kết quả hiện dần; một chạm **Bỏ qua ảnh này** hoặc hai chạm **Dừng tất cả**. Có từ 2 kết quả thì hiện **Tải tất cả ảnh (ZIP)**; trên 20 kết quả máy chủ tự stream ZIP.
- **Ghép ảnh** — mọi ảnh và nhóm tham chiếu vào một job; ảnh đầu quyết định tỷ lệ. Mask/outpaint chỉ chạy ở chế độ này.

### 2b. Album Engine

| Điều khiển | Hành vi |
|---|---|
| Chiến lược | `sliding` giữ đầy cửa sổ; `wave` chạy một khối rồi khối kế |
| Cửa sổ | 4 / 8 / 16 ảnh chạy cùng lúc; mặc định 16 |
| Tiến độ | `xong/tổng` kèm số ảnh đang trong cửa sổ |
| Lưới | 60 ảnh mỗi trang, bảy trạng thái: waiting / queued / drawing / done / skipped / stopped / error |
| Bỏ qua | Một chạm hủy upload/VLM của ảnh này hoặc ngắt job GPU của nó |
| Dừng tất cả | Hai chạm trong hai giây dọn queue, ngắt GPU, đóng socket VLM và dọn file tạm; ảnh đã xong được giữ |
| Reload | File gốc nằm trong IndexedDB; trên 400 ảnh bản lưu reload chỉ cảnh báo thay vì lưu |
| Nhịp | Upload ≥2400 ms, nặng ≥5600 ms; tự bật khi truy cập từ xa, tắt trên loopback |

### 3. Ảnh gốc và tham chiếu

| Điều khiển | Hành vi |
|---|---|
| Thêm ảnh | Một hoặc nhiều tệp; ảnh đầu là ảnh chính |
| Dán ảnh | Dán clipboard, có trợ giúp chạm giữ trên Android |
| Sắp xếp | ↑ / ↓ đổi thứ tự tham chiếu |
| Nhóm tham chiếu | Ảnh phụ kèm positive/negative prompt riêng |
| Viewer | Chạm ảnh thu nhỏ để xem toàn màn hình |
| Giới hạn | 16 slot ảnh; vượt quá dùng contact sheet, giảm chi tiết |

### 4. Vùng chọn và mask

| Công cụ | Hành vi |
|---|---|
| Cọ / Tẩy | Tô hoặc xóa vùng chỉnh sửa |
| Chạm vùng | Flood-fill màu cục bộ; chỉnh độ nhạy |
| **Vật thể (SAM)** | Point prompt SAM 3.1 → mask segmentation thật |
| Bàn tay | Kéo ảnh khi zoom |
| Bám biên | Hút nét về biên mạnh gần nhất |
| Co / Giãn | Chỉnh vùng tô; hiện phần trăm |
| Bảo vệ vùng tô | Chỉ sửa ngoài mask |
| Bù con trỏ | Vẽ cao hơn ngón tay (mặc định 34 px) |
| Zoom | Chụm, `+ / −`, reset; nhấn đúp reset |
| Hoàn tác / Làm lại / Xóa | Lịch sử đầy đủ; Ctrl+Z / Ctrl+Y |

**SAM 3.1** là model thật (`sam3.1_multiplex_fp16.safetensors`, 1,67 GB), chọn bằng một điểm: chạm vật thể, chờ mask, chạm thêm nếu thiếu, tẩy phần thừa. Thiếu model thì nút ẩn và vẫn dùng **Chạm vùng**.

**Nháp mask** lưu IndexedDB theo tab + fingerprint ảnh (debounce 0,7 s) khi bật *Lưu nháp mask*. Xóa khi đổi ảnh, xóa mask hoặc tắt setting.

### 5. Mức độ và màu

| Điều khiển | Khoảng | Ghi chú |
|---|---|---|
| Denoise | 20–100% | Thanh kéo, ô số, preset 35/55/75/100 |
| Khóa cấu trúc | bật/tắt | Giữ dáng, silhouette, bố cục |
| Khóa chủ thể | bật/tắt | Giữ mặt, nhãn, logo |
| Để VLM chọn | bật/tắt | Áp denoise đề xuất |
| Giữ bảng màu gốc | bật/tắt | Pixel ngoài mask + CIELAB Reinhard |
| Hòa trộn sắc độ | tắt / màu / sáng | Trộn màu hoặc sáng từ ảnh gốc |
| Mức ControlNet | 10–120% | Chỉ khi khóa cấu trúc + model Canny dùng được |

Sàn hiệu dụng: 0,35 không mask; 0,20 có mask/outpaint. Dưới 50% không mask, app cảnh báo ảnh gần như không đổi.

### 6. Khung hình, nền và tạo từ văn bản

- **Outpaint** auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3. Ảnh gốc giữ nguyên; chỉ viền mới bị mask.
- **Thay nền** bằng prompt; ưu tiên viền chủ thể và hướng sáng.
- **Tách nền AI (BiRefNet)** — xóa nền cục bộ (3,0 s đã kiểm chứng); vùng nền thành mask.
- **Tạo từ văn bản** — `LcimEmptyQwenLatent` dùng Qwen đã cài; không tải thêm. 512 px đã kiểm chứng 69,7 s.

### 7. VLM, dự đoán, đánh giá và công thức

| Tính năng | Tác dụng |
|---|---|
| Ba vai | Analyst → planner → critic; đọc được từng vai |
| Dự đoán | Một call VLM nhẹ sau 1,6 giây ngừng chỉnh |
| Duyệt | Dừng sau tranh luận; sửa prompt cuối |
| Đánh giá | anatomy/fidelity/artifact: verdict, điểm, lỗi |
| Báo cáo | 15 nhóm, có trạng thái xử lý |
| Công thức | Lượt chạy điểm cao, áp dụng một chạm |
| Nhật ký | queued → executing → completed, có giới hạn, cục bộ |

Dự đoán chỉ là ước lượng, không phải render. Đánh giá chạy 3 lượt VLM và mặc định tắt.

### 8. Cài đặt

| Nhóm | Nội dung |
|---|---|
| **Chung** | Ngôn ngữ (mặc định Anh), sáng/tối, 28 theme, avatar, tips, **hình nền ứng dụng** |
| **Tạo ảnh** | Độ phân giải, tốc độ, định dạng xuất, chất lượng JPG/WebP, credit |
| **VLM** | Bật VLM, 3 vai, dịch, dự đoán, preset, duyệt, rung, thẻ gọn, tự đánh giá |
| **Vùng chọn** | Hiện mask/outpaint, cỡ cọ, bù con trỏ, bám biên, độ nhạy, tỷ lệ, denoise |
| **Hướng dẫn** | Tìm kiếm hướng dẫn và kho tips |
| **Chạy ngầm** | Nhớ job, thông báo, quyền |
| **Dữ liệu** | Phần cứng, server/VRAM, quyền riêng tư, kiểm tra mạng, **dọn dẹp dữ liệu & tối ưu dung lượng**, xóa tab, đặt lại |

**Hình nền ứng dụng** nhận PNG, JPEG, WebP, GIF (tối đa khoảng 12 MB). Điều khiển: hiện/ẩn, độ mờ, làm mờ, lớp phủ, cách khớp (phủ kín/vừa khung/kéo giãn/lặp), vị trí (giữa/trên/dưới/trái/phải), cuộn. Tệp là Blob trong IndexedDB, không upload.

### 8b. Dọn dẹp dữ liệu & tối ưu dung lượng

Mở **Cài đặt → Dữ liệu**. Khu **Dọn dẹp dữ liệu & Tối ưu dung lượng** đọc `GET /mobile/storage/stats`, liệt kê từng mục kèm số file, dung lượng thực tế và nút **Xóa vĩnh viễn**. Nút **↻ Làm mới** đo lại mọi mục; thanh trên cùng hiện tổng dung lượng đang dùng.

| Mục | Đường dẫn / nguồn |
|---|---|
| Ảnh tạm đầu vào & Mask xử lý | `input/editor-*`, `prepared-*`, `mask-*`, `sam-*`, `bgcut-*`, `control-*`, `t2i-*` · `temp/` |
| Ảnh kết quả đã render | `output/Qwen_Image_2.1/` · `output/lcim-*` (có cảnh báo xóa vĩnh viễn) |
| Nhật ký chạy, suy luận VLM & công thức | `data/run-journal.jsonl` |
| Báo cáo lỗi & nhật ký bảo mật | `data/reports.jsonl` · `data/audit.log` · `logs/*.log` |
| Ảnh tham chiếu & module tự tạo | `data/library-refs/` (giữ 6 danh mục mặc định) |
| Cache hệ thống & dữ liệu kiểm thử | `__pycache__` · `test-output/` · bản sao `data/` trong source |

Bốn mục bộ nhớ trình duyệt được xóa ngay trên máy: hàng đợi Album (`album-files`), nháp mask, hình nền + cache xem trước, và tab/lịch sử/tùy chỉnh giao diện — token đăng nhập được giữ lại để không bị văng phiên.

**Xóa vĩnh viễn** từng mục hỏi xác nhận ngắn, xóa xong cập nhật dòng đó về `0 B` và hiện toast dung lượng đã giải phóng. **Dọn sạch tất cả dữ liệu (Từ trước tới nay)** hiện tổng dung lượng sẽ giải phóng, mở hộp xác nhận 2 bước liệt kê đủ 10 mục, rồi xóa 6 mục trên ổ đĩa + 4 kho trình duyệt, tải lại về một tab trống và báo tổng dung lượng. **Model AI, ComfyUI lõi và `auth-config.json`/`auth-token.txt` không bao giờ bị xóa.** Server còn tự dọn file tạm editor cũ hơn 6 giờ, làm sạch `temp/` khi khởi động, và trả **409** nếu GPU đang chạy khi purge.

### 9. Khóa bảo mật

Cả hai khóa **mặc định tắt**, editor mở thẳng và chip header bị ẩn. Bật một trong hai trong **Cài đặt → Dữ liệu → Bảo mật**; trúng token hoặc password đang bật là vào, client từ xa không có sẽ nhận 401/403.

| Mục | Hành vi |
|---|---|
| **Khóa Token** | Khi bật, mở `#token-info-dialog`: token hiện tại, tệp lưu, route được bảo vệ và link `#token=` để sao chép. Token lấy từ `LCIM_AUTH_TOKEN` hoặc `data/auth-token.txt`. Tắt sẽ hiện cảnh báo rủi ro. |
| **Khóa Password** | Thêm bao nhiêu password cũng được, độ dài tự do (từ 1 ký tự); chỉ lưu hash PBKDF2-SHA256 kèm salt. Nhiều password mở khóa song song; phiên nằm trong `sessionStorage` (reload giữ, đóng tab xóa). |
| **Thẻ khôi phục** | Tải `.txt` ghi trạng thái token và tên password; không bao giờ in password. |
| **Reset-Auth.bat** | Xóa `auth-config.json` trong runtime và source; cả hai khóa về tắt ngay (kiểm tra mtime), không cần khởi động lại ComfyUI. |
| **Quên password / mất token** | `#recovery-dialog` mở từ màn hình mở khóa: dùng loopback trên PC này hoặc chạy `Reset-Auth.bat`. |

Rate-limit (12/30/240 mỗi phút), khoá chống dò, kiểm tra `Origin`/`Host` và `data/audit.log` áp dụng khi có khóa. Loopback vẫn được miễn mặc định (`LCIM_AUTH_ALLOW_LOCALHOST=0` để bắt buộc token cả trên loopback).

### 10. Quyền riêng tư

- **Không ghi prompt vào nhật ký** — nội dung thành `[hidden]`.
- **Tự xóa ảnh đầu vào sau khi chạy** — chỉ bản sao editor.
- **Chế độ ngoại tuyến** — chặn request rời thiết bị.
- **Kiểm tra mạng** — 80 request gần nhất.
- **Xóa toàn bộ** — nhật ký, báo cáo, file tạm, nháp mask, tab đã lưu.
- Service worker không cache ảnh, prompt hay phản hồi.

### 11. Phần cứng và tốc độ

| Tốc độ | Bước | Model | Thời gian trên 6 GB |
|---|---:|---|---|
| Nhanh | 8 | Turbo | ~1–2 phút ở 768 |
| Cân bằng | 12 | Turbo | Mặc định |
| Tối đa | 25 | Base | 10–15 phút |

App đọc VRAM từ `/system_stats`, áp hồ sơ một lần. Trước khi vẽ, giải phóng VRAM Ollama bằng `keep_alive: 0`.

### 12. Audit và giới hạn

- **ControlNet Canny khóa** (`controlnet_ready: false`) vì ComfyUI 0.45.0 broadcast mean/std 5D `Wan21` lên latent 4D (`RuntimeError: expanded size ... 1 vs 16`). Khóa cấu trúc dùng `VAEEncode` + denoise thấp + prompt.
- **Không có PuLID/InstantID** cho Qwen Image 2.1; giữ chủ thể bằng prompt/ảnh tham chiếu.
- **AI không giữ pixel tuyệt đối**; so sánh Trước/Sau và đánh giá.
- **Thông báo** là cục bộ, không phải push server.
- **Chế độ Tối đa** rất chậm; chỉ dùng cho ảnh cuối.

### 13. Benchmark (RTX 3050 6 GB)

Đo end-to-end qua `/prompt`, cache nóng. Dòng tham chiếu là ước tính. Bảng đầy đủ và ảnh Trước/Sau: [`../README.md#benchmark-thực-tế-trên-rtx-3050-6-gb`](../README.md#benchmark-thực-tế-trên-rtx-3050-6-gb).

| Tác vụ | 6 GB đo được | Tham chiếu 8–12 GB | Tham chiếu 16+ GB |
|---|---:|---:|---:|
| I2I 512 px · Fast / Balanced / Max | 78,5 / 112,2 / 150,9 s | ~45–110 s | ~30–75 s |
| I2I 768 px · Fast / Balanced / Max | 96,6 / 133,8 / 223,6 s | ~55–160 s | ~40–120 s |
| Mask inpaint 768 px · Balanced | 148,8 s | ~85–110 s | ~55–75 s |
| SAM 3.1 / BiRefNet | 9,0 / 4,6 s | ~4–6 / ~2–3 s | ~2–4 / ~1–2 s |

---

## 中文

Echapic Art 的核心服务是**本机私密图像到图像**编辑：保留原图身份与细节，涂抹区域局部重绘，扩展画幅扩图，并在 CIELAB 中匹配颜色让结果融入原图。SAM 3.1、BiRefNet、文字生成图片与 VLM 是辅助工具，详见下文。

### 1. 四种编辑模式

| 模式 | 徽标 | 流程 | 适用 |
|---|---|---|---|
| **手动** | M | 遮罩、SAM、扩图、背景、预测、VLM、审批 | 需要完整控制与可读推理 |
| **直接** | D | 仅图片 + 提示词 + 设置 | 已明确提示词，追求速度 |
| **自动** | A | `/mobile/vlm-autotune` 选择 denoise、分辨率、速度、锁定、预设 | 需要良好起点 |
| **文字生成** | T | 空白画布 → `LcimEmptyQwenLatent` → Qwen 初稿 → 手动 | 没有原图 |

在表单上方的 `M / D / A / T` 徽标中选择。文字生成刻意放在此列表中。

### 2. 处理方式

- **逐张处理** — 每张图是标签页**相册**中的一个任务。相册引擎运行滑动窗口（默认 16）或分波，按任务上传并在每张后清理临时文件。结果逐个出现；一次点击**跳过此图**或两次点击**全部停止**。两个以上结果时出现**下载全部（ZIP）**；超过 20 个结果时由服务器流式打包。
- **合成图片** — 所有图片与参考组进入一个任务；第一张决定比例。遮罩/扩图只在此模式运行。

### 2b. 相册引擎

| 控件 | 行为 |
|---|---|
| 策略 | `sliding` 保持窗口满载；`wave` 先跑完一组再跑下一组 |
| 窗口 | 4 / 8 / 16 张同时运行；默认 16 |
| 进度 | `完成/总数` 以及窗口内的张数 |
| 网格 | 每页 60 张，七种状态：waiting / queued / drawing / done / skipped / stopped / error |
| 跳过 | 一次点击取消该图的上传/VLM，或中断它的 GPU 任务 |
| 全部停止 | 两秒内点两次清空队列、中断 GPU、关闭 VLM 套接字并清理临时文件；已完成的保留 |
| 刷新 | 原始文件存入 IndexedDB；超过 400 张只标记刷新快照而不存储 |
| 限速 | 上传 ≥2400 ms、重型 ≥5600 ms；远程访问自动开启，回环关闭 |

### 3. 原图与参考

| 控件 | 行为 |
|---|---|
| 添加图片 | 一个或多个文件；第一张为主图 |
| 粘贴图片 | 剪贴板粘贴，Android 有长按辅助 |
| 排序 | ↑ / ↓ 调整参考顺序 |
| 参考组 | 附带独立正/负提示词的图片 |
| 查看器 | 点缩略图全屏预览 |
| 限制 | 16 个原生图片槽；超出后使用联系表，细节会丢失 |

### 4. 区域与遮罩

| 工具 | 行为 |
|---|---|
| 画笔 / 橡皮 | 涂抹或移除可编辑区域 |
| 点选区域 | 局部颜色 flood-fill；可调容差 |
| **对象（SAM）** | SAM 3.1 点提示 → 真实分割遮罩 |
| 抓手 | 缩放后平移 |
| 吸附边缘 | 笔画吸附到附近强边缘 |
| 收缩 / 扩张 | 调整涂抹区域并显示覆盖率 |
| 保护涂抹区 | 只修改遮罩外 |
| 光标偏移 | 在手指上方绘制（默认 34 px） |
| 缩放 | 双指、`+ / −`、复位；双击复位 |
| 撤销 / 重做 / 清除 | 完整历史；Ctrl+Z / Ctrl+Y |

**SAM 3.1** 是真实模型（`sam3.1_multiplex_fp16.safetensors`，1.67 GB），单点选择：点对象、等遮罩、补充点击、擦除多余。缺少模型时按钮隐藏，仍可用**点选区域**。

**遮罩草稿**在开启*保留遮罩草稿*时按标签 + 图片指纹存入 IndexedDB（0.7 秒防抖）。换图、清除遮罩或关闭设置时删除。

### 5. 强度与颜色

| 控件 | 范围 | 说明 |
|---|---|---|
| Denoise | 20–100% | 滑杆、数字输入、35/55/75/100 预设 |
| 结构锁定 | 开/关 | 保持姿态、轮廓、构图 |
| 主体锁定 | 开/关 | 保持面部、标签、Logo |
| 让 VLM 选择 | 开/关 | 应用建议的 denoise |
| 保留原配色 | 开/关 | 遮罩外原始像素 + CIELAB Reinhard |
| 色度混合 | 关 / 颜色 / 亮度 | 混合原图颜色或亮度 |
| ControlNet 强度 | 10–120% | 仅在结构锁定 + Canny 可用时 |

有效下限：无遮罩 0.35；有遮罩/扩图 0.20。无遮罩低于 50% 时应用会提示几乎不会变化。

### 6. 构图、背景与文字生成

- **扩图**支持 auto、16:9、9:16、1:1、4:3、3:4、3:2、2:3。原图保持完整，仅新边框被遮罩。
- **换背景**用提示词；优先主体边缘与光照方向。
- **AI 抠图（BiRefNet）** — 本地移除背景（已验证 3.0 秒）；背景成为可编辑遮罩。
- **文字生成** — `LcimEmptyQwenLatent` 使用已安装的 Qwen；无需额外下载或显存。512 px 已验证 69.7 秒。

### 7. VLM、预测、评估与配方

| 功能 | 作用 |
|---|---|
| 三个角色 | Analyst → planner → critic，可逐条阅读 |
| 预测 | 停止编辑 1.6 秒后一次轻量 VLM 调用 |
| 审批 | 讨论后暂停；编辑最终提示词 |
| 评估 | anatomy/fidelity/artifact 结论、分数与问题 |
| 报告 | 15 类，带处理状态 |
| 配方 | 日志中的高分运行，一键应用 |
| 日志 | queued → executing → completed，有限且本地 |

预测只是估计，不是渲染。评估运行三次 VLM，默认关闭。

### 8. 设置

| 分组 | 内容 |
|---|---|
| **通用** | 语言（默认英语）、明/暗、28 套主题、头像、提示、**应用背景** |
| **生成** | 默认分辨率、速度、导出格式、JPG/WebP 质量、积分显示 |
| **VLM** | VLM 开关、三角色、翻译、预测、评审预设、审批、振动、紧凑卡片、自动评估 |
| **区域** | 显示遮罩/扩图、画笔大小、光标偏移、吸附边缘、点选容差、扩图比例、默认 denoise |
| **指南** | 可搜索指南与提示库 |
| **后台** | 记住运行任务、通知、权限 |
| **数据** | 硬件档位、服务器/显存、隐私开关、网络审计、**存储清理与永久删除**、清除标签、重置 |

**应用背景**支持 PNG、JPEG、WebP、GIF（约 12 MB 上限）。控件：显示/隐藏、透明度、模糊、可读性遮罩、适配（铺满/完整/拉伸/平铺）、位置（居中/顶部/底部/左侧/右侧）、滚动。文件是 IndexedDB 中的 Blob，从不上传。

### 8b. 存储清理与永久删除

打开 **设置 → 数据**。**存储清理与永久删除** 面板读取 `GET /mobile/storage/stats`，列出每项的文件数、真实大小与 **永久删除** 按钮。**↻ 刷新** 重新测量所有项，顶部进度条显示总占用。

| 项目 | 路径 / 来源 |
|---|---|
| 临时输入与处理遮罩 | `input/editor-*`、`prepared-*`、`mask-*`、`sam-*`、`bgcut-*`、`control-*`、`t2i-*` · `temp/` |
| 已渲染结果图 | `output/Qwen_Image_2.1/` · `output/lcim-*`（标记为永久删除） |
| 运行日志、VLM 推理与配方 | `data/run-journal.jsonl` |
| 错误报告与安全审计日志 | `data/reports.jsonl` · `data/audit.log` · `logs/*.log` |
| 下载的参考图与自定义模块 | `data/library-refs/`（保留 6 个内置类别） |
| 系统缓存与测试数据 | `__pycache__` · `test-output/` · 源码 `data/` 副本 |

四个浏览器存储项在本地清除：相册队列（`album-files`）、遮罩草稿、应用背景 + 预览缓存，以及工作标签/任务历史/界面自定义 — 登录令牌会保留，不会退出登录。

单项 **永久删除** 会弹出简短确认，完成后该行更新为 `0 B` 并提示释放的大小。**清除全部数据（至今为止）** 会显示将释放的总量，打开两步确认并列出全部十项，确认后清除 6 个磁盘目标与 4 个浏览器存储，重载为一个空标签并报告总量。**AI 模型、ComfyUI 核心与 `auth-config.json`/`auth-token.txt` 永不删除。** 服务器启动时还会清理超过 6 小时的编辑器临时文件并清空 `temp/`；GPU 运行时 purge 返回 **409**。

### 9. 安全锁

两个锁**默认关闭**，编辑器直接打开且顶部芯片隐藏。在**设置 → 数据 → 安全**中开启任一锁；任一已启用的令牌或密码均可进入，否则远程客户端会收到 401/403。

| 项目 | 行为 |
|---|---|
| **令牌锁** | 开启时打开 `#token-info-dialog`：当前令牌、保存文件、受保护路由与可复制的 `#token=` 链接。令牌来自 `LCIM_AUTH_TOKEN` 或 `data/auth-token.txt`。关闭时显示风险警告。 |
| **密码锁** | 可添加任意数量、任意长度（至少 1 字符）的密码，仅以加盐 PBKDF2-SHA256 哈希保存。多个密码并行解锁；会话保存在 `sessionStorage`（刷新保留，关闭标签页清除）。 |
| **恢复卡** | 下载 `.txt`，含令牌状态与密码名称；从不打印密码。 |
| **Reset-Auth.bat** | 删除运行时与源码中的 `auth-config.json`；两个锁立即恢复关闭（mtime 检查），无需重启 ComfyUI。 |
| **忘记密码 / 丢失令牌** | 从解锁界面打开 `#recovery-dialog`：在本机使用回环，或运行 `Reset-Auth.bat`。 |

有锁时启用限流（12/30/240 每分钟）、防爆破锁定、`Origin`/`Host` 校验与 `data/audit.log`。回环默认免令牌（`LCIM_AUTH_ALLOW_LOCALHOST=0` 可要求回环也带令牌）。

### 10. 隐私

- **不把提示词写入日志** — 文本变为 `[hidden]`。
- **运行后删除上传输入** — 只删编辑器自己的副本。
- **离线模式** — 阻止离开设备的请求。
- **网络审计** — 最近 80 条请求。
- **全部清除** — 日志、报告、临时上传、遮罩草稿与已保存标签。
- Service Worker 不缓存图片、提示词或响应。

### 11. 硬件与速度

| 速度 | 步数 | 模型 | 6 GB 耗时 |
|---|---:|---|---|
| 快速 | 8 | Turbo | 768 下约 1–2 分钟 |
| 平衡 | 12 | Turbo | 默认 |
| 最大 | 25 | Base | 10–15 分钟 |

应用从 `/system_stats` 读取显存并一次性应用档位。渲染前用 `keep_alive: 0` 释放 Ollama 显存。

### 12. 审计与限制

- **ControlNet Canny 锁定**（`controlnet_ready: false`），因为 ComfyUI 0.45.0 把 5D `Wan21` mean/std 广播到 4D latent（`RuntimeError: expanded size ... 1 vs 16`）。结构锁定用 `VAEEncode` + 低 denoise + 提示词。
- **Qwen Image 2.1 没有 PuLID/InstantID**；用提示词/参考图保持一致性。
- **AI 不保证像素完全一致**；查看前后对比并评估。
- **通知**是本地通知，不是服务器推送。
- **最大模式**很慢；只用于最终图片。

### 13. 基准（RTX 3050 6 GB）

通过 `/prompt` 端到端测量，热缓存。参考行为估计值。完整表格与前后对比图：[`../README.md#rtx-3050-6-gb-实测基准`](../README.md#rtx-3050-6-gb-实测基准)。

| 任务 | 6 GB 实测 | 参考 8–12 GB | 参考 16+ GB |
|---|---:|---:|---:|
| I2I 512 px · Fast / Balanced / Max | 78.5 / 112.2 / 150.9 s | ~45–110 s | ~30–75 s |
| I2I 768 px · Fast / Balanced / Max | 96.6 / 133.8 / 223.6 s | ~55–160 s | ~40–120 s |
| 遮罩局部重绘 768 px · Balanced | 148.8 s | ~85–110 s | ~55–75 s |
| SAM 3.1 / BiRefNet | 9.0 / 4.6 s | ~4–6 / ~2–3 s | ~2–4 / ~1–2 s |

# Echapic Art — local Qwen Image 2.1 editor

> Version 1.0.2 · released 2026-12-06. Previous public release 1.0.1 on 2026-12-06.
> Echapic Art = **E**dit **Cha**nge **Pic**ture **Art**.

The same responsive editor is served at `/mobile` (including the installed Android app, private Tailscale link, and PC launcher). `/editor` is an optional alias after the next ComfyUI restart. Each workspace tab keeps its own original images, main positive/negative prompts, optional image groups with optional positive/negative prompts, progress and output. Add images to a group in one selection or incrementally; add an optional group with the `+` button only when needed. The first original image sets the output aspect ratio. Close buttons are disabled while a tab has a running job. Tabs and uploaded images/results are restored on page reload within the browser tab's session; images selected but not yet uploaded by a run must be selected again after reload.

Qwen Image 2.1 exposes 16 image inputs. The editor does not impose a file count limit: beyond 16 total images, it uploads labeled contact sheets for the additional images. Very large collections lose fine visual detail; split work into separate tabs or use fewer images when detail is important. Resolution defaults to 768 for new tabs, with a slider and a numeric input from 32 to 4096 under the collapsible **Tùy chọn nâng cao / Advanced options** section together with the optional negative prompt and the render-speed choice (Fast turbo 8 steps, Balanced turbo 12 steps, Maximum base 25 steps). High settings can exhaust RAM/VRAM. Group negative text is appended as avoidance instructions to the positive text, with negative conditioning empty and CFG 1 for memory stability. All jobs share ComfyUI's queue, so multiple tabs do not mean parallel GPU execution.

On phones the editor uses grouped cards, a compact header, larger touch targets, a fixed run bar and a single-line mode selector. The source empty state opens the image picker directly. The result card follows the edit form and scrolls into view on mobile when a job completes. Language, theme, app avatar and every optional default live in the **Cài đặt / Settings** dialog at the top right; hold a tab for 550 ms or double-click it to rename it.

## Intent-driven tools, guide, tips and themes

The region card no longer puts every control on screen. Four compact buttons open bottom sheets: **Công cụ / Tools** (brush, eraser, tap-select, hand, brush size, cursor offset, magnetic edge, shrink/expand, protect), **Mức độ / Strength** (denoise slider plus numeric entry, quick 35/55/75/100 presets, structure lock, identity lock, VLM strength), **Khung hình / Framing** (outpainting and ratio) and **Nền / Background** (prompt-based background replacement). Every slider also has a numeric field, so a phone keyboard can set exact values. **Hand is the default tool.** Once **Brush** is chosen, a compact **Brush / Eraser / Hand** row appears at the top-left of the canvas; **Undo / Redo / Clear paint** sit at the top-right with `Ctrl+Z`, `Ctrl+Y` and `Ctrl+Shift+Z` shortcuts. Clear paint uses a trash-plus-pencil icon so it reads as “remove the paint”, not “delete the photo”. Shrink/Expand show the painted coverage and a toast/pulse on each click. The three editing modes are selected from one **M / D / A** badge that opens a panel with each mode's description. Separate-edit tabs keep up to five image jobs queued at once; when two or more results exist, **Download all images (ZIP)** appears under the single download.

The mask view supports pinch zoom, +/− buttons, a Hand tool for panning and a reset button. The overlay canvas and pointer mapping stay aligned with the scaled image. A small **i** button beside features opens a centred, scrollable explanation sheet with a blurred backdrop; the X is top-left and tapping outside closes it. Settings → **Hướng dẫn / Guide** lists all 19 explanations with search. A tips strip at the bottom rotates 25 tips every 30 seconds; the tips library and the strip can be turned off in Settings.

The **Kho theme / Themes** sheet ships 28 popular palettes, each with a light and a dark variant, search, colour dots and a check mark. **Nhập theme / Import JSON** accepts a 6-colour light/dark palette; the current theme can be copied as JSON. The app never downloads a theme by itself: the sheet links to GitHub theme repositories and the user pastes the JSON. A theme only changes interface tokens, never the image being edited.

## Preflight forecast before running

A **Dự đoán kết quả / Result forecast** card sits directly above the prompt. After the user stops changing the prompt, image, mask, denoise, locks, framing, background, resolution or speed for 1.6 seconds, the editor sends one lightweight VLM call to `POST /mobile/vlm-forecast`. The forecast describes the likely result, expected changes, risks (barely changed, edge bleed, wrong light, lost detail) and a confidence score. The card shows `idle`, `loading` (with elapsed and ~20 s estimate), `done`, `stale`, `error` and `running` states; the `↻` button refreshes it. It is paused during a real render and cancelled when the tab closes or VLM/forecast is turned off. This is an estimate, not a render.

## Mask, inpainting and outpainting

In **Ghép ảnh / Combine** mode the **Vùng chỉnh sửa / Region and framing** card paints a mask directly over the first source image. **Cọ / Brush** and **Tẩy / Erase** draw and remove; **Chạm vùng / Tap region** flood-fills a locally similar colour region (a SAM model is not installed, so this is the one-tap replacement); **Hoàn tác / Undo** and **Làm lại / Redo** step through paint history, and **Xóa nét tô / Clear paint** resets. **Bảo vệ vùng tô / Protect painted area** inverts the meaning so only pixels outside the painted region may change. With **Bù con trỏ / Offset cursor** on, touch strokes land about 34 px above the finger so the brush stays visible. Clicking a source thumbnail opens a full-screen preview; clicking the backdrop or × closes it.

The client prepares a correctly sized image and a red-channel mask, uploads both, and adds `LoadImageMask` (20), `VAEEncode` (21) and `SetLatentNoiseMask` (22) to the execution copy of the graph. The sampler node `11` becomes a `KSampler` whose `latent_image` is the masked latent and whose `denoise` is the tab's strength. Node `5` gets `resolution = 0` only on this prepared path so its reference latent matches the prepared image; normal Combine runs keep the tab resolution. **Mở rộng khung hình / Extend canvas** pads the image to a new ratio (auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3) and masks the new border, so the AI continues the scene. Mask/outpaint runs only in Combine mode; a running mask job switches there automatically. The mask lives in browser memory and is lost on reload. A large ratio change shrinks the original image because the pixel budget stays at `resolution²`.

**Mức độ biến đổi / Strength** is the second tool sheet: a 20–100% slider with a numeric field, quick 35/55/75/100 presets, and the three locks. Lower values keep more of the source; the VLM can propose a value when **Để VLM chọn mức độ** is on, and that value is applied even without the approval gate. Without a mask, the client keeps an effective floor of 35% and warns below 50% because the result will barely change.

## Settings, approval gate and background sync

`localStorage["qwen-editor-settings-v1"]` stores: language, theme mode + theme id + optional custom theme, app avatar and tips (General); default resolution, render speed, export format and JPG/WebP quality (Create); VLM on/off, multi-role debate, auto-translate, **preflight forecast**, critic preset, approval gate, vibration and compact debate cards (VLM); mask/outpaint visibility, brush size, cursor offset + distance, tap tolerance, outpaint ratio and default strength (Region); the feature guide (Guide); remember running jobs and notifications (Background); server/VRAM status, clear tabs and reset settings (Data). The avatar is stored as a data URL and updates the header mark, favicon and manifest icon where the browser allows it.

With **Dừng để duyệt trước khi vẽ / Stop to approve before drawing** on, the editor calls `POST /mobile/vlm-analyze` first, shows the analyst/planner/critic cards, lets you edit the final prompt, and only then queues Qwen with `lcim_skip_vlm`. **Phân tích lại** runs the debate again. A Vietnamese request is detected and translated to English before the debate. Critic presets are `balanced`, `anatomy`, `lighting`, `strict` and `clean`.

Running jobs are also written to `localStorage["qwen-editor-pending-jobs-v1"]`. On the next launch the editor asks `/history/{prompt_id}` (and `/queue` while still running); a finished job is restored into its tab and a still-running one continues tracking. A local notification with the result thumbnail is shown only while the page is hidden and only when the browser grants notification permission. This is not a push service: if the OS suspends the page completely, the notification arrives when the app is opened again. Results can be exported as PNG, JPG or WebP with a quality setting.


Open `/mobile` on the same ComfyUI server, or use the private Tailscale URL ending in `/mobile`. The page provides upload/paste, prompts, 512/768 resolution, before/after view and PNG download. It submits a copy of `workflow.json` to the local ComfyUI API. The full ComfyUI node graph and its saved workflow are unchanged. True negative conditioning at CFG 2 caused repeated memory-pressure crashes on this 6 GB VRAM, 16 GB RAM machine.

The page has an installable web app manifest and bundled icons. With Tailscale connected, open the private HTTPS `/mobile` URL in Android Chrome and select Install app from the browser menu. It launches in standalone mode from the home screen/app drawer, but still needs the laptop and Tailscale online. No service worker caches private images, prompts, or responses; offline editing is not supported. Regenerate the icons with `generate_icons.py` (Pillow required). Restart ComfyUI after changing this node's Python routes.

During a job, the page reads ComfyUI's same-origin WebSocket progress events for the sampler's actual step percentage. It shows total elapsed time and an estimate for remaining sampling steps after at least two steps. Model loading, image decoding and saving have no reliable percentage or ETA; those phases are shown by name. History polling still finds the final image if the socket disconnects.

No cloud API is used. Uploaded images and generated PNGs remain in ComfyUI `input/` and `output/Qwen_Image_2.1/`. The mobile browser can download a copy. The prompt ID of a running job is kept in tab session storage and in the pending-job list so a page reload, including a lost WebSocket, can find the result through `/history`.

## VLM prompt analysis (optional, on by default)

Before the Qwen sampler runs, the backend asks a local vision-language model to read the request and the first source image. In the default thinking mode three roles run locally: an **analyst** maps the visible target and preservation details, a **planner** writes the edit plan, and a **critic** removes overreach and hallucinations. The detailed visual description stays internal; Qwen receives a concise, surgical instruction with the user's exact request, the localized editing plan and the preserve/avoid constraints. This is the `LcimSmartQwenImage21` node: the queued graph's `TextEncodeQwenImage21` node is replaced only in the execution copy, so the mobile page, API payloads, response schemas and WebSocket progress formats stay unchanged.

For 2D results the node also extracts a lineart reference and appends it to the existing reference images. The prompt tells Qwen to use it only for line placement, silhouettes and contours, which keeps original lineart without turning the result photorealistic. Photorealistic results use the original single-image pipeline. No extra LoRA, ControlNet or checkpoint is required; if an existing native workflow already has one, it stays connected and unchanged.

The VLM call uses a local OpenAI-compatible endpoint. Start Ollama and pull a small vision model once:

```powershell
ollama pull qwen2.5vl:3b
```

The endpoint and model are optional settings; defaults work with Ollama on the same machine:

| Variable | Default | Meaning |
|---|---|---|
| `LCIM_VLM_ENABLED` | `1` | `0` disables analysis and uses the original prompt path. |
| `LCIM_VLM_BASE_URL` | `http://127.0.0.1:11434/v1` | OpenAI-compatible base URL. |
| `LCIM_VLM_MODEL` | auto | Model name; when empty, the best vision model in `/api/tags` or `/models` is used. |
| `LCIM_VLM_API_KEY` | empty | Bearer token for a non-local compatible server. |
| `LCIM_VLM_TIMEOUT` | `45` | Seconds per VLM request before falling back to the original prompt. |
| `LCIM_VLM_RETRY_SECONDS` | `60` | Wait after a failure before trying the VLM again. |
| `LCIM_VLM_THINKING` | `1` | `1` runs three local roles: analyst → planner → critic. This improves target/preserve accuracy at roughly three times the VLM latency. `0` uses a single planner. |
| `LCIM_VLM_KEEP_ALIVE` | `0s` | Ollama unloads the model immediately after the call, freeing VRAM for Qwen. Set `5m` to keep it warm for batches when VRAM allows, or `off` for a strict OpenAI-compatible server that rejects this field. |
| `LCIM_VLM_IMAGE_SIZE` | `1024` | Longest side of the image sent to the VLM. |
| `LCIM_2D_LINEART` | `1` | Adds the lineart reference for 2D results. |
| `LCIM_2D_LINEART_MAX_IMAGES` | `6` | Skips lineart when more references are already in use, to protect low-VRAM machines. |
| `LCIM_2D_LINEART_MAX_RESOLUTION` | `1024` | Skips lineart above this resolution, or when resolution is 0 (source size), to protect low-VRAM machines. Set `0` to always add it. |
| `LCIM_EDIT_PROFILE` | `auto` | `auto` follows the per-tab speed profile (`fast`, `balanced`, `max`); `base`/`max` forces the base model at 25 steps; `turbo`/`fast` forces the 8-step Turbo path; `balanced` uses Turbo at 12 steps. |
| `LCIM_FORECAST_KEEP_ALIVE` | `30s` | How long Ollama keeps the forecast model warm between debounced previews; the forecast timeout is `min(LCIM_VLM_TIMEOUT, 30)`. |

If the endpoint is down, slow or returns unusable JSON, the node logs one warning and runs the original prompt and images exactly as before. Text-to-image graphs without an image reference are left untouched.

## VLM reasoning view

The `/mobile` editor (and the installed app that opens it) has a **Xem suy luận / View reasoning** button beside the VLM note. It opens a role-by-role transcript: the analyst scene, target, attributes, preserve list, ambiguities and risk; the planner draft; the critic's corrected plan with a compact comparison against the draft; and the final prompt sent to Qwen. Each role exposes its input, raw reasoning when the endpoint returns `reasoning_content`/`thinking`, and the raw response. The **Original request** starts collapsed and sits inside the same scroll container as the roles, so a long prompt never covers the analysis. In separate-edit mode a row of image buttons switches between the traces of the queued runs. Post-render review asks the three roles to write in the language selected in Settings (Vietnamese or English), independent of the prompt's language.

The node records each role to a small in-memory store keyed by ComfyUI prompt id and exposes it read-only at `GET /mobile/vlm-trace?prompt_id=<id>`. Nothing is written to disk and no image is stored again; only the last 32 prompt traces stay in memory, and they disappear when ComfyUI restarts. The page polls the endpoint while a job runs and falls back to a clear “no trace” message for VLM-disabled, failed or pre-restart runs. Because the route is registered in Python, restart ComfyUI after updating this node.

## High-quality edit profile

The mobile **Advanced options** section has a **High quality** checkbox, on for new tabs. It sends `extra_data.lcim_profile = "quality"` with the existing `/prompt` request. The backend swaps `UNETLoader` to `qwen_image_2.1_int8_convrot.safetensors` and replaces the `SamplerCustomAdvanced` node with a `KSampler` using the official base-model settings: 25 steps, CFG 1, euler, simple, denoise 1.0. The node id stays `11`, so the existing WebSocket progress and result flow are unchanged.

The base model must be present in `models/diffusion_models/`; otherwise the request falls back to the 8-step Turbo workflow. Quality mode is about 3× slower than Turbo on this machine, but keeps more source detail. The Turbo path remains the official 8-step schedule with CFG 1; do not lower its starting sigma or raise CFG for normal edits because the reference-conditioned edit will under-apply or over-sharpen.

Web search and automatic image lookup are intentionally not enabled. The source image is already the authoritative visual reference; searching the web would add a network dependency, latency, privacy exposure and a risk of style drift or unrelated references. For complex prompts, a thinking-capable local VLM (for example a Qwen3-VL model) or `LCIM_VLM_THINKING=1` gives better reasoning without leaving the machine.

Phân tích prompt bằng VLM: backend tự thay node mã hóa trong bản graph gửi vào hàng đợi, không đổi giao diện, endpoint hay định dạng tiến độ. Với ảnh 2D, node thêm ảnh lineart tham chiếu để giữ nét vẽ; ảnh thực tế giữ nguyên đường xử lý cũ. Nếu Ollama không chạy hoặc quá thời gian, yêu cầu chạy lại bằng prompt gốc. Có thể tắt bằng `LCIM_VLM_ENABLED=0`.

Tested on ComfyUI 0.45.0 with Edge mobile emulation (393 and 320 px, no horizontal overflow). Two dependency-free CDP suites drive headless Edge against a running server: `test-ui.cjs` mocks VLM/prompt/history/forecast and covers settings, rename, approval gate, the masked graph, long-press before/after and 320 px overflow; `test-editor.cjs` covers language/theme persistence, mask/protect/outpaint, the forecast card, reference groups, combine and separate-edit graphs, the reasoning dialog at 1280/393/320 px, reload recovery and lost-job errors. Run them with the embedded Node:

```powershell
node custom_nodes\local_mobile_editor\test-ui.cjs
node custom_nodes\local_mobile_editor\test-editor.cjs
node custom_nodes\local_mobile_editor\test-gpu-mask.cjs
```

The UI tests read `test-fixtures/ui-fixture.png` and write screenshots to
`test-output/`. Both folders stay out of Git except for the fixture.

`test-gpu-mask.cjs` submits one real 256×256 masked job through `VAEEncode + SetLatentNoiseMask + KSampler` and confirms `/history` returns an image; the latest run finished in 72 s on the RTX 3050 6 GB. A public room photo at 512 produced `mobile_00001_.png` (448x576); a second run with an optional reference produced `mobile_00002_.png`. A CFG 2 negative-conditioning test saved `mobile_00008_.png`, but a later run aborted Python during cache cleanup after repeated unpin errors, so the mobile path now uses instruction-based avoidance at CFG 1. The revised path was tested through the private Tailscale HTTPS URL and saved `mobile_00013_.png` (448x576) in 1m01s without terminating the server. The live display reports sampling progress, elapsed time and remaining sampling estimate. Serve remained tailnet-only. Actual Cốc Cốc Android rendering and image clipboard behavior still need a device check.


Chế độ Xử lý theo lượt là mặc định: mỗi ảnh gốc là một job độc lập, dùng cùng prompt, độ phân giải và seed trong một batch. Giao diện xếp tối đa ba job cùng lúc, tự gửi job tiếp theo khi có chỗ; ComfyUI vẫn chạy trên một GPU theo hàng đợi. Kết quả xuất hiện ngay khi từng job hoàn tất, giữ vị trí ảnh gốc và có thể chọn xem/tải riêng trong cùng tab. Job đang chờ được phục hồi khi tải lại trang sau khi ảnh đã upload xong. Chế độ Ghép ảnh vẫn phối hợp nhiều ảnh và nhóm ảnh phụ trong một job.

Độ phân giải mặc định 768; thanh kéo và ô số nằm sau nút `+` để tránh thay đổi vô ý. Nút **Cài đặt** góc phải gom lựa chọn tiếng Việt/English, sáng/tối, ảnh đại diện app và các mặc định ít dùng (tạo ảnh, VLM, vùng chọn, chạy ngầm, dữ liệu); cài đặt lưu trên trình duyệt thiết bị. Giữ tab 550 ms hoặc nhấp đúp để đổi tên tab. Các lựa chọn giao diện không dịch hoặc sửa prompt đã nhập. Upload tối đa ba ảnh song song; workflow được nạp một lần mỗi phiên trang. Mask, outpaint, thanh trượt mức thay đổi, cổng duyệt VLM, dịch tiếng Việt, xuất PNG/JPG/WebP và khôi phục job sau khi tải lại đều chạy cục bộ; xem mục tiếng Anh ở trên để biết chi tiết và giới hạn.

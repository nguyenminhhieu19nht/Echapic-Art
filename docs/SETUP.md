# Setup, connection and troubleshooting

**Echapic Art v1.0.5.** Tested on Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge. Other GPUs/drivers may need a lower resolution.

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文)

---

## English

### 1. Requirements

| Item | Minimum | Recommended |
|---|---|---|
| OS | Windows 10/11 64-bit | Windows 11 |
| GPU | NVIDIA, CUDA 12.6 driver | RTX 3060 12 GB or better |
| VRAM | 6 GB (tested) | 8–12 GB |
| RAM | 16 GB | 32 GB |
| Free disk | 40 GB | 50 GB+ (models are ~25 GB) |
| Browser | Edge or Chrome | Edge |
| Internet | For the first install and model download | Not needed after setup |

### 2. Quick install (Windows)

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1                 # ComfyUI + Qwen turbo/base + VAE + text encoder
.\prepare-runtime.ps1               # extract the portable runtime and verify CUDA
.\scripts\fetch-models.ps1 -Model all   # SAM 3.1 + BiRefNet + ControlNet
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
.\Start-ComfyUI.bat
```

Open `http://127.0.0.1:8188/mobile`. The native ComfyUI graph is at `http://127.0.0.1:8188/`.

**Verified installer.** `Setup-Echapic-Art.bat` runs `Install-Echapic-Art.ps1`, which detects the GPU/VRAM/RAM and writes `editor-config.json`. If a token already exists in the runtime at `custom_nodes/local_mobile_editor/data/auth-token.txt`, the installer reuses it so `editor-config.json` matches the token the server is actually using. The Windows installer is the tested path; the macOS/Linux `launcher.py` and `install.sh` are only syntax-checked (see section 7).

If PowerShell blocks the scripts:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

### 3. Models

| File | Size | Folder | Source |
|---|---:|---|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 6.76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_int8_convrot.safetensors` (optional) | 6.76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen3vl_8b_int8_convrot.safetensors` | 8.71 GiB | `models/text_encoders` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_vae_bf16.safetensors` | 0.63 GiB | `models/vae` | Comfy-Org/Qwen-Image-2.1 |
| `sam3.1_multiplex_fp16.safetensors` | 1.67 GB | `models/diffusion_models` | Comfy-Org/sam3.1 |
| `birefnet.safetensors` | 424 MB | `models/background_removal` | Comfy-Org/BiRefNet |
| `qwen_image_canny_diffsynth_controlnet.safetensors` | 2.16 GB | `models/model_patches` | Comfy-Org/Qwen-Image-DiffSynth-ControlNets |

`scripts/fetch-models.ps1` supports `-Model sam|birefnet|controlnet|all`, checks the expected byte size, resumes with `.part` files and moves them into place. SAM is placed in `models/diffusion_models` because the editor loads it with `UNETLoader`; the official Hugging Face file lives under `checkpoints/`.

ControlNet is installed but **disabled** (`controlnet_ready: false`) because of the ComfyUI 0.45.0 `Wan21` 5D/4D bug. Keep the file for the next ComfyUI release.

### 4. Optional Ollama VLM

```powershell
ollama pull qwen2.5vl:3b
```

The default endpoint is `http://127.0.0.1:11434/v1`. If Ollama is not running, the editor still works but skips VLM analysis. Before a render the editor asks Ollama to release VRAM (`keep_alive: 0`).

### 5. Run and stop

```powershell
.\Start-ComfyUI.bat            # background + open Edge
.\Start-ComfyUI-Console.bat    # visible log window for debugging
```

Stop the server by closing its window or pressing `Ctrl+C`. Closing the browser tab does not stop it.

### 6. Security locks and phone access with Tailscale — read this first

**Since v1.0.5 the editor has two independent, opt-in locks: Token Lock and Password Lock. Both are off by default**, so the editor opens directly and the header chip stays hidden. Turn either one on in **Settings → Data → Security**. ComfyUI core still has **no login**; Echapic Art puts an application-level guard in front of `/mobile/*` and the ComfyUI routes the editor uses (`/prompt`, `/history`, `/queue`, `/upload/*`, `/view`, `/interrupt`, `/ws`) whenever a lock is on.

- **Token Lock** accepts the startup token from `LCIM_AUTH_TOKEN` or `custom_nodes/local_mobile_editor/data/auth-token.txt` (printed once on startup). Enabling it first shows the token, its file, a copyable `#token=` link and the protected routes.
- **Password Lock** accepts any saved password. Add any number of passwords of any length (1 character or more); each is stored only as a salted PBKDF2-SHA256 hash. Several passwords unlock in parallel, and the session lives in `sessionStorage` (reload keeps it, closing the tab clears it).
- **Either lock opens the editor.** With both off, remote clients are not asked; with one or both on, an unauthenticated remote client gets a 401/403 and the app shows the Unlock dialog.
- **Loopback is exempt by default** (`127.0.0.1`), so the desktop app and the tests need no token. Set `LCIM_AUTH_ALLOW_LOCALHOST=0` to require it everywhere.
- **Rate limits** per client: 12/min for heavy GPU/VLM routes, 30/min for uploads, 240/min for other reads. Exceeding them returns `429`. 20 bad tokens within 5 minutes lock the client out for 5 minutes.
- **Origin** mismatch is rejected with `403`; oversized payloads get `413`. Failures are written to `data/audit.log` (local, ignored by git).
- **Recovery.** Open `/mobile` on this PC and turn both locks off, or run `Reset-Auth.bat` in the repo root. It deletes `auth-config.json` (runtime and source) and both locks return to off immediately through the mtime check, with no ComfyUI restart. The recovery card in Settings lists token state and password names; passwords are never printed.

**Safe steps**

1. Install Tailscale on the PC and phone and sign in to the **same account**.
2. Start ComfyUI, open `/mobile` on the PC and, if you want remote access gated, turn on Token Lock or Password Lock in **Settings → Data → Security**. Copy the token from that dialog or from `data/auth-token.txt`.
3. In PowerShell:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```
4. On the phone, open the HTTPS address from `serve status`, adding `/mobile#token=<token>` when Token Lock is on, or unlock with the saved password when Password Lock is on.
5. Turn it off when finished:

   ```powershell
   tailscale serve --https=443 off
   ```

**Hard rules**

- Never use `--listen 0.0.0.0`, never forward a router port, never run `tailscale funnel`. Keep device approval/ACLs on and run `Remote-Access-Off.bat` when finished.
- Use Tailscale ACLs so only your devices can reach port 443; revoke unknown devices.
- Do not install custom nodes from untrusted sources.
- For an untrusted device, use a separate Windows user or a VM.
- Tailscale encrypts the transport; the token layer authenticates the editor, but neither replaces the other. The raw ComfyUI node UI and routes outside the guard are still unauthenticated.

### 7. macOS / Linux

`launcher.py` and `install.sh` are provided as helpers for non-Windows systems. **They are not verified on macOS or Linux in this release.** The tested path is Windows Portable + `python_embeded`. On macOS/Linux, install ComfyUI and PyTorch yourself, then copy `custom_nodes/local_mobile_editor` into the ComfyUI custom nodes folder and run:

```bash
python3 launcher.py --check
```

Treat the scripts as a starting point, not a supported installer.

### 8. Troubleshooting

| Symptom | Check |
|---|---|
| `Cannot reach the server` | Is ComfyUI running? Is port 8188 listening? Only one process? |
| Model not listed | Correct folder? Restart the server; `/object_info` reads `folder_paths` each time |
| Out of VRAM | Lower resolution to 512/768; close other tabs; stop other GPU apps |
| Very slow run | Speed is Maximum (base 25); switch to Balanced |
| Result barely changes | Denoise too low, or no mask; see the denoise guide |
| SAM button hidden | `models/diffusion_models/sam3.1_multiplex_fp16.safetensors` missing |
| Background cutout fails | `models/background_removal/birefnet.safetensors` missing |
| ControlNet error in logs | Expected on ComfyUI 0.45.0; `controlnet_ready` is false |
| Phone cannot connect | Tailscale connected? Same tailnet? Serve still on? |
| Tests fail to connect | Close stale headless Edge; change `CDP_PORT`; sync the runtime |

### 9. Verification commands

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check custom_nodes\local_mobile_editor\app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile custom_nodes\local_mobile_editor\__init__.py custom_nodes\local_mobile_editor\tools.py custom_nodes\local_mobile_editor\records.py
Get-NetTCPConnection -LocalPort 8188 -State Listen
```

### 10. CI note

The repository token has `repo`, `gist`, `read:org` but not `workflow`, so no `.github/workflows/verify.yml` is added in v1.0.5. The commands in section 9 are the manual equivalent (`node --check` + `py_compile`), plus `custom_nodes/local_mobile_editor/test-comfy-compat.py` and `scripts/verify-workflow.ps1` for the ComfyUI compatibility check.

---

## Tiếng Việt

### 1. Yêu cầu

| Mục | Tối thiểu | Khuyến nghị |
|---|---|---|
| Hệ điều hành | Windows 10/11 64-bit | Windows 11 |
| GPU | NVIDIA, driver CUDA 12.6 | RTX 3060 12 GB trở lên |
| VRAM | 6 GB (đã test) | 8–12 GB |
| RAM | 16 GB | 32 GB |
| Trống đĩa | 40 GB | 50 GB+ (model ~25 GB) |
| Trình duyệt | Edge/Chrome | Edge |
| Internet | Lần cài và tải model đầu tiên | Không cần sau khi cài |

### 2. Cài nhanh (Windows)

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
.\scripts\fetch-models.ps1 -Model all
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
.\Start-ComfyUI.bat
```

Mở `http://127.0.0.1:8188/mobile`. Giao diện node gốc: `http://127.0.0.1:8188/`.

**Bộ cài đã kiểm chứng.** `Setup-Echapic-Art.bat` chạy `Install-Echapic-Art.ps1`, dò GPU/VRAM/RAM và ghi `editor-config.json`. Nếu runtime đã có token ở `custom_nodes/local_mobile_editor/data/auth-token.txt`, bộ cài tái sử dụng token đó để `editor-config.json` khớp với token server đang dùng. Bộ cài Windows là đường đã kiểm chứng thực tế; `launcher.py` và `install.sh` cho macOS/Linux mới chỉ được kiểm tra cú pháp (xem mục 7).

Nếu PowerShell chặn script:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

### 3. Model

| Tệp | Dung lượng | Thư mục | Nguồn |
|---|---:|---|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 6,76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_int8_convrot.safetensors` (tùy chọn) | 6,76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen3vl_8b_int8_convrot.safetensors` | 8,71 GiB | `models/text_encoders` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_vae_bf16.safetensors` | 0,63 GiB | `models/vae` | Comfy-Org/Qwen-Image-2.1 |
| `sam3.1_multiplex_fp16.safetensors` | 1,67 GB | `models/diffusion_models` | Comfy-Org/sam3.1 |
| `birefnet.safetensors` | 424 MB | `models/background_removal` | Comfy-Org/BiRefNet |
| `qwen_image_canny_diffsynth_controlnet.safetensors` | 2,16 GB | `models/model_patches` | Comfy-Org/Qwen-Image-DiffSynth-ControlNets |

`scripts/fetch-models.ps1` hỗ trợ `-Model sam|birefnet|controlnet|all`, kiểm tra dung lượng, tải tiếp bằng `.part` rồi chuyển vào đúng chỗ. SAM đặt trong `models/diffusion_models` vì editor nạp bằng `UNETLoader`; file chính thức trên Hugging Face nằm dưới `checkpoints/`.

ControlNet đã cài nhưng **tắt** (`controlnet_ready: false`) do lỗi `Wan21` 5D/4D của ComfyUI 0.45.0. Giữ file cho bản ComfyUI sau.

### 4. Ollama VLM (tùy chọn)

```powershell
ollama pull qwen2.5vl:3b
```

Endpoint mặc định `http://127.0.0.1:11434/v1`. Nếu Ollama không chạy, editor vẫn hoạt động nhưng bỏ qua VLM. Trước khi vẽ, editor yêu cầu Ollama nhả VRAM (`keep_alive: 0`).

### 5. Chạy và dừng

```powershell
.\Start-ComfyUI.bat
.\Start-ComfyUI-Console.bat
```

Tắt bằng cách đóng cửa sổ server hoặc `Ctrl+C`. Đóng tab trình duyệt không tắt server.

### 6. Khóa bảo mật và truy cập điện thoại bằng Tailscale — đọc trước

**Từ v1.0.5, trình chỉnh sửa có hai khóa độc lập, tuỳ chọn: Khóa Token và Khóa Password. Cả hai mặc định tắt**, nên editor mở thẳng và chip header bị ẩn. Bật một trong hai trong **Cài đặt → Dữ liệu → Bảo mật**. ComfyUI lõi vẫn **không có đăng nhập**; Echapic Art đặt lớp bảo vệ ở tầng ứng dụng phía trước `/mobile/*` và các route ComfyUI mà editor dùng (`/prompt`, `/history`, `/queue`, `/upload/*`, `/view`, `/interrupt`, `/ws`) khi có khóa.

- **Khóa Token** nhận token lúc khởi động từ `LCIM_AUTH_TOKEN` hoặc `custom_nodes/local_mobile_editor/data/auth-token.txt` (in một lần lúc khởi động). Khi bật, hộp thoại hiện token, tệp lưu, link `#token=` để sao chép và các route được bảo vệ.
- **Khóa Password** nhận bất kỳ password đã lưu. Thêm bao nhiêu cũng được, độ dài tự do (từ 1 ký tự); chỉ lưu hash PBKDF2-SHA256 kèm salt. Nhiều password mở khóa song song; phiên nằm trong `sessionStorage` (reload giữ, đóng tab xóa).
- **Trúng một khóa là vào.** Khi cả hai tắt, client từ xa không bị hỏi; khi bật một hoặc cả hai, client từ xa chưa xác thực nhận 401/403 và app hiện hộp thoại Mở khóa.
- **Loopback được miễn mặc định** (`127.0.0.1`), nên app desktop và test không cần token. Đặt `LCIM_AUTH_ALLOW_LOCALHOST=0` để bắt buộc mọi nơi.
- **Giới hạn tần suất** theo client: 12/phút cho route GPU/VLM nặng, 30/phút cho upload, 240/phút cho đọc khác. Vượt hạn mức trả `429`. 20 lần token sai trong 5 phút sẽ khoá client 5 phút.
- **Origin** không khớp bị từ chối `403`; payload quá lớn trả `413`. Lỗi ghi vào `data/audit.log` (cục bộ, git bỏ qua).
- **Khôi phục.** Mở `/mobile` trên PC này và tắt cả hai khóa, hoặc chạy `Reset-Auth.bat` ở thư mục gốc repo. Tệp `auth-config.json` (runtime và source) bị xóa và cả hai khóa về tắt ngay nhờ kiểm tra mtime, không cần khởi động lại ComfyUI. Thẻ khôi phục trong Cài đặt liệt kê trạng thái token và tên password; không bao giờ in password.

**Các bước an toàn**

1. Cài Tailscale trên PC và điện thoại, đăng nhập **cùng tài khoản**.
2. Bật ComfyUI, mở `/mobile` trên PC và nếu cần chặn truy cập từ xa, bật Khóa Token hoặc Khóa Password trong **Cài đặt → Dữ liệu → Bảo mật**. Chép token từ hộp thoại đó hoặc từ `data/auth-token.txt`.
3. Trong PowerShell:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```
4. Trên điện thoại, mở địa chỉ HTTPS trong `serve status`; thêm `/mobile#token=<token>` khi bật Khóa Token, hoặc mở khóa bằng password đã lưu khi bật Khóa Password.
5. Tắt khi xong:

   ```powershell
   tailscale serve --https=443 off
   ```

**Quy tắc bắt buộc**

- Không `--listen 0.0.0.0`, không mở cổng router, không Funnel. Bật phê duyệt thiết bị/ACL và chạy `Remote-Access-Off.bat` khi xong.
- Dùng ACL Tailscale để chỉ thiết bị của bạn vào cổng 443; thu hồi thiết bị lạ.
- Không cài custom node không rõ nguồn.
- Với thiết bị không tin cậy, dùng user Windows hoặc VM riêng.
- Tailscale mã hóa đường truyền; lớp khóa xác thực editor, nhưng cả hai không thay thế nhau. Giao diện node ComfyUI gốc và route ngoài phạm vi vẫn chưa xác thực.

### 7. macOS / Linux

`launcher.py` và `install.sh` là script hỗ trợ, **chưa kiểm chứng trên macOS/Linux** trong bản này. Đường đã test là Windows Portable + `python_embeded`. Trên macOS/Linux, tự cài ComfyUI/PyTorch, chép `custom_nodes/local_mobile_editor` vào thư mục custom nodes rồi chạy:

```bash
python3 launcher.py --check
```

Coi script là điểm khởi đầu, không phải installer được hỗ trợ.

### 8. Xử lý lỗi

| Hiện tượng | Kiểm tra |
|---|---|
| `Cannot reach the server` | ComfyUI chạy? Cổng 8188? Chỉ một process? |
| Không thấy model | Đúng thư mục? Khởi động lại; `/object_info` đọc `folder_paths` mỗi lần |
| Hết VRAM | Hạ 512/768; đóng tab khác; dừng app GPU khác |
| Chạy rất chậm | Đang ở Tối đa (base 25); chuyển Cân bằng |
| Ảnh gần như không đổi | Denoise quá thấp hoặc không mask |
| Nút SAM ẩn | Thiếu `models/diffusion_models/sam3.1_multiplex_fp16.safetensors` |
| Tách nền lỗi | Thiếu `models/background_removal/birefnet.safetensors` |
| Lỗi ControlNet trong log | Bình thường trên ComfyUI 0.45.0; `controlnet_ready` false |
| Điện thoại không vào | Tailscale Connected? Cùng tailnet? Serve còn bật? |
| Test không kết nối | Đóng Edge headless cũ; đổi `CDP_PORT`; sync runtime |

### 9. Lệnh kiểm chứng

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check custom_nodes\local_mobile_editor\app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile custom_nodes\local_mobile_editor\__init__.py custom_nodes\local_mobile_editor\tools.py custom_nodes\local_mobile_editor\records.py
Get-NetTCPConnection -LocalPort 8188 -State Listen
```

### 10. Ghi chú CI

Token repo có `repo`, `gist`, `read:org` nhưng không có `workflow`, nên v1.0.5 không thêm `.github/workflows/verify.yml`. Các lệnh ở mục 9 là bản thủ công tương đương (`node --check` + `py_compile`), thêm `custom_nodes/local_mobile_editor/test-comfy-compat.py` và `scripts/verify-workflow.ps1` cho kiểm tra tương thích ComfyUI.

---

## 中文

### 1. 要求

| 项目 | 最低 | 推荐 |
|---|---|---|
| 系统 | Windows 10/11 64-bit | Windows 11 |
| GPU | NVIDIA，CUDA 12.6 驱动 | RTX 3060 12 GB 或更好 |
| 显存 | 6 GB（已测试） | 8–12 GB |
| 内存 | 16 GB | 32 GB |
| 可用磁盘 | 40 GB | 50 GB+（模型约 25 GB） |
| 浏览器 | Edge/Chrome | Edge |
| 网络 | 首次安装与下载模型 | 安装后不需要 |

### 2. 快速安装（Windows）

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
.\scripts\fetch-models.ps1 -Model all
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
.\Start-ComfyUI.bat
```

打开 `http://127.0.0.1:8188/mobile`。原生 ComfyUI 界面：`http://127.0.0.1:8188/`。

**已验证安装器。** `Setup-Echapic-Art.bat` 运行 `Install-Echapic-Art.ps1`，检测 GPU/显存/内存并写入 `editor-config.json`。若运行时 `custom_nodes/local_mobile_editor/data/auth-token.txt` 已有 token，安装器会复用它，使 `editor-config.json` 与服务器实际 token 一致。Windows 安装器是实测路径；macOS/Linux 的 `launcher.py` 与 `install.sh` 仅做了语法检查（见第 7 节）。

若 PowerShell 阻止脚本：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
```

### 3. 模型

| 文件 | 大小 | 目录 | 来源 |
|---|---:|---|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 6.76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_int8_convrot.safetensors`（可选） | 6.76 GiB | `models/diffusion_models` | Comfy-Org/Qwen-Image-2.1 |
| `qwen3vl_8b_int8_convrot.safetensors` | 8.71 GiB | `models/text_encoders` | Comfy-Org/Qwen-Image-2.1 |
| `qwen_image_2.1_vae_bf16.safetensors` | 0.63 GiB | `models/vae` | Comfy-Org/Qwen-Image-2.1 |
| `sam3.1_multiplex_fp16.safetensors` | 1.67 GB | `models/diffusion_models` | Comfy-Org/sam3.1 |
| `birefnet.safetensors` | 424 MB | `models/background_removal` | Comfy-Org/BiRefNet |
| `qwen_image_canny_diffsynth_controlnet.safetensors` | 2.16 GB | `models/model_patches` | Comfy-Org/Qwen-Image-DiffSynth-ControlNets |

`scripts/fetch-models.ps1` 支持 `-Model sam|birefnet|controlnet|all`，校验字节数，用 `.part` 续传后移动到位。SAM 放在 `models/diffusion_models`，因为编辑器用 `UNETLoader` 加载；Hugging Face 官方文件位于 `checkpoints/`。

ControlNet 已安装但**禁用**（`controlnet_ready: false`），原因是 ComfyUI 0.45.0 的 `Wan21` 5D/4D 问题。保留文件等待更新。

### 4. 可选 Ollama VLM

```powershell
ollama pull qwen2.5vl:3b
```

默认端点 `http://127.0.0.1:11434/v1`。Ollama 未运行时不进行 VLM 分析，编辑器仍可用。渲染前会让 Ollama 释放显存（`keep_alive: 0`）。

### 5. 运行与停止

```powershell
.\Start-ComfyUI.bat
.\Start-ComfyUI-Console.bat
```

关闭服务器窗口或按 `Ctrl+C` 停止。关闭浏览器标签不会停止服务器。

### 6. 安全锁与 Tailscale 手机访问——先读

**自 v1.0.5 起，编辑器有两个独立的可选锁：令牌锁与密码锁。二者默认关闭**，因此编辑器直接打开且顶部芯片隐藏。在**设置 → 数据 → 安全**中开启任一锁。ComfyUI 核心仍然**没有登录**；有锁时 Echapic Art 在 `/mobile/*` 及编辑器使用的 ComfyUI 路由（`/prompt`、`/history`、`/queue`、`/upload/*`、`/view`、`/interrupt`、`/ws`）前增加应用级防护。

- **令牌锁**接受启动令牌，来自 `LCIM_AUTH_TOKEN` 或 `custom_nodes/local_mobile_editor/data/auth-token.txt`（启动时打印一次）。开启时会先显示令牌、保存文件、可复制的 `#token=` 链接与受保护路由。
- **密码锁**接受任意已保存密码。可添加任意数量、任意长度（至少 1 字符）的密码，仅以加盐 PBKDF2-SHA256 哈希保存。多个密码可并行解锁；会话保存在 `sessionStorage`（刷新保留，关闭标签页清除）。
- **任一锁均可进入。** 两者关闭时远程客户端不会被询问；开启一个或两个时，未认证的远程客户端收到 401/403，应用显示解锁对话框。
- **回环地址默认免令牌**（`127.0.0.1`），桌面应用与测试无需令牌。设置 `LCIM_AUTH_ALLOW_LOCALHOST=0` 可要求所有请求都带令牌。
- **按客户端限流**：GPU/VLM 重路由 12/分钟、上传 30/分钟、其他读取 240/分钟，超限返回 `429`。5 分钟内 20 次 token 失败将锁定该客户端 5 分钟。
- **Origin** 不符返回 `403`；超大载荷返回 `413`。失败写入 `data/audit.log`（本地，git 忽略）。
- **恢复。** 在本机打开 `/mobile` 并关闭两个锁，或在仓库根目录运行 `Reset-Auth.bat`。它删除 `auth-config.json`（运行时与源码），依靠 mtime 检查让两个锁立即恢复关闭，无需重启 ComfyUI。设置中的恢复卡列出令牌状态与密码名称，从不打印密码。

**安全步骤**

1. PC 与手机安装 Tailscale，登录**同一账号**。
2. 启动 ComfyUI，在 PC 上打开 `/mobile`；如需限制远程访问，在**设置 → 数据 → 安全**中开启令牌锁或密码锁。从该对话框或 `data/auth-token.txt` 复制令牌。
3. PowerShell：

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```
4. 在手机上打开 `serve status` 中的 HTTPS 地址；开启令牌锁时加 `/mobile#token=<token>`，开启密码锁时用已保存密码解锁。
5. 用完关闭：

   ```powershell
   tailscale serve --https=443 off
   ```

**硬性规则**

- 不要 `--listen 0.0.0.0`，不要路由器端口转发，不要 Funnel。保持设备审批/ACL，完成后运行 `Remote-Access-Off.bat`。
- 用 Tailscale ACL 限制只有自己的设备能访问 443；撤销陌生设备。
- 不要安装来源不明的自定义节点。
- 不可信设备请使用独立 Windows 用户或虚拟机。
- Tailscale 只加密传输；锁层认证编辑器，两者不能互相替代。原生 ComfyUI 节点界面和防护范围外的路由仍未认证。

### 7. macOS / Linux

`launcher.py` 和 `install.sh` 是辅助脚本，**本版本未在 macOS/Linux 实测**。已验证路径是 Windows Portable + `python_embeded`。在 macOS/Linux 上请自行安装 ComfyUI/PyTorch，把 `custom_nodes/local_mobile_editor` 复制到 custom nodes 目录后运行：

```bash
python3 launcher.py --check
```

把脚本视为起点，而不是官方安装器。

### 8. 故障排查

| 现象 | 检查 |
|---|---|
| `Cannot reach the server` | ComfyUI 在运行？8188 在监听？只有一个进程？ |
| 看不到模型 | 目录正确？重启服务器；`/object_info` 每次读取 `folder_paths` |
| 显存不足 | 降到 512/768；关闭其他标签；停止其他 GPU 应用 |
| 运行很慢 | 是否最大模式（base 25）；切到平衡 |
| 结果几乎不变 | denoise 太低，或没有遮罩 |
| SAM 按钮消失 | 缺少 `models/diffusion_models/sam3.1_multiplex_fp16.safetensors` |
| 抠图失败 | 缺少 `models/background_removal/birefnet.safetensors` |
| 日志出现 ControlNet 错误 | ComfyUI 0.45.0 上属预期；`controlnet_ready` 为 false |
| 手机连不上 | Tailscale 已连接？同一 tailnet？Serve 还开着？ |
| 测试连不上 | 关闭残留无头 Edge；修改 `CDP_PORT`；同步运行时 |

### 9. 验证命令

```powershell
C:\Users\doget\.lmstudio\.internal\utils\node.exe --check custom_nodes\local_mobile_editor\app.js
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-ui.cjs
C:\Users\doget\.lmstudio\.internal\utils\node.exe custom_nodes\local_mobile_editor\test-editor.cjs
.\ComfyUI_windows_portable\python_embeded\python.exe -m py_compile custom_nodes\local_mobile_editor\__init__.py custom_nodes\local_mobile_editor\tools.py custom_nodes\local_mobile_editor\records.py
Get-NetTCPConnection -LocalPort 8188 -State Listen
```

### 10. CI 说明

仓库 token 有 `repo`、`gist`、`read:org`，但没有 `workflow`，因此 v1.0.5 未添加 `.github/workflows/verify.yml`。第 9 节命令是等价的手动检查（`node --check` + `py_compile`），另有 `custom_nodes/local_mobile_editor/test-comfy-compat.py` 与 `scripts/verify-workflow.ps1` 用于 ComfyUI 兼容性检查。

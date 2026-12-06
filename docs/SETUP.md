# Setup, connection and troubleshooting

**Echapic Art v1.0.3.** Tested on Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge. Other GPUs/drivers may need a lower resolution.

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

### 6. Phone access with Tailscale — read this first

ComfyUI has **no login**. Anyone who can reach it can read images, submit jobs and run Python through custom nodes, which is **remote code execution** exposure.

**Safe steps**

1. Install Tailscale on the PC and phone and sign in to the **same account**.
2. Start ComfyUI.
3. In PowerShell:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. On the phone, open the HTTPS address from `serve status`, adding `/mobile`:

   ```text
   https://<machine>.<tailnet>.ts.net/mobile
   ```

5. Turn it off when finished:

   ```powershell
   tailscale serve --https=443 off
   ```

**Hard rules**

- Never use `--listen 0.0.0.0`, never forward a router port, never run `tailscale funnel`. Keep device approval/ACLs on and run `Remote-Access-Off.bat` when finished.
- Use Tailscale ACLs so only your devices can reach port 443; revoke unknown devices.
- Do not install custom nodes from untrusted sources.
- For an untrusted device, use a separate Windows user or a VM.
- Tailscale encrypts the transport; it does not authenticate ComfyUI.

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

The repository token has `repo`, `gist`, `read:org` but not `workflow`, so no `.github/workflows/verify.yml` is added in v1.0.3. The commands in section 9 are the manual equivalent (`node --check` + `py_compile`).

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

### 6. Truy cập điện thoại bằng Tailscale — đọc trước

ComfyUI **không có đăng nhập**. Ai vào được có thể đọc ảnh, gửi job và chạy Python qua custom node — nguy cơ **RCE**.

**Các bước an toàn**

1. Cài Tailscale trên PC và điện thoại, đăng nhập **cùng tài khoản**.
2. Bật ComfyUI.
3. Trong PowerShell:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. Trên điện thoại, mở địa chỉ HTTPS trong `serve status`, thêm `/mobile`:

   ```text
   https://<may>.<tailnet>.ts.net/mobile
   ```

5. Tắt khi xong:

   ```powershell
   tailscale serve --https=443 off
   ```

**Quy tắc bắt buộc**

- Không `--listen 0.0.0.0`, không mở cổng router, không Funnel.
- Dùng ACL Tailscale để chỉ thiết bị của bạn vào cổng 443; thu hồi thiết bị lạ.
- Không cài custom node không rõ nguồn.
- Với thiết bị không tin cậy, dùng user Windows hoặc VM riêng.
- Tailscale mã hóa đường truyền, không xác thực ComfyUI.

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

Token repo có `repo`, `gist`, `read:org` nhưng không có `workflow`, nên v1.0.3 không thêm `.github/workflows/verify.yml`. Các lệnh ở mục 9 là bản thủ công tương đương (`node --check` + `py_compile`).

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

### 6. 用 Tailscale 手机访问——先读

ComfyUI **没有登录**。能访问的人可以读取图片、提交任务并通过自定义节点执行 Python，等同 **RCE** 风险。

**安全步骤**

1. PC 与手机安装 Tailscale，登录**同一账号**。
2. 启动 ComfyUI。
3. PowerShell：

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. 手机上打开 `serve status` 中的 HTTPS 地址，加上 `/mobile`：

   ```text
   https://<machine>.<tailnet>.ts.net/mobile
   ```

5. 用完关闭：

   ```powershell
   tailscale serve --https=443 off
   ```

**硬性规则**

- 不要 `--listen 0.0.0.0`，不要路由器端口转发，不要 Funnel。
- 用 Tailscale ACL 限制只有自己的设备能访问 443；撤销陌生设备。
- 不要安装来源不明的自定义节点。
- 不可信设备请使用独立 Windows 用户或虚拟机。
- Tailscale 只加密传输，不给 ComfyUI 增加身份验证。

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

仓库 token 有 `repo`、`gist`、`read:org`，但没有 `workflow`，因此 v1.0.3 未添加 `.github/workflows/verify.yml`。第 9 节命令是等价的手动检查（`node --check` + `py_compile`）。

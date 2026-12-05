# Cài đặt, kết nối và xử lý lỗi / Setup, connection and troubleshooting

Tài liệu này đi kèm **Echapic Art v1.0.2**. Đọc [`../README.md`](../README.md) trước để hiểu sản phẩm và tính năng.

> **Mẹo:** nếu bạn không quen PowerShell/ComfyUI, hãy mở thư mục repo bằng một AI agent (OpenCode, Claude Code, Cursor…) và dán mục 10 của `UPGRADE-PLAN.md`. Agent có thể đọc repo, chạy script và kiểm tra log; bạn vẫn nên tự xác nhận lệnh xóa hoặc tải model.

---

## 1. Yêu cầu hệ thống

| Mục | Tối thiểu | Khuyến nghị |
|---|---|---|
| Hệ điều hành | Windows 10/11 64-bit | Windows 11 |
| GPU | NVIDIA, driver hỗ trợ CUDA 12.6 | RTX 3060 12 GB trở lên |
| VRAM | 6 GB (đã kiểm thử) | 8–12 GB |
| RAM | 16 GB | 32 GB |
| Ổ trống | 40 GB | 50 GB trở lên |
| Trình duyệt | Edge/Chrome | Edge |
| Internet | Cần khi tải model | Không cần sau khi tải đủ |

**Đã kiểm thử thực tế:** Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge. Cấu hình khác có thể cần giảm độ phân giải hoặc số ảnh tham chiếu.

---

## 2. Cài đặt nhanh

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
.\Mo-ComfyUI.bat
```

Nếu PowerShell chặn script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Không chạy `install-local.ps1` bằng quyền Administrator trừ khi thư mục yêu cầu. Không cài Python hệ thống, không `pip install torch` từ môi trường khác.

---

## 3. Tải ComfyUI và model

### 3.1 Chạy installer

```powershell
.\install-local.ps1
```

Script thực hiện:

1. Tải metadata release ComfyUI v0.45.0.
2. Tải `ComfyUI_windows_portable_nvidia_cu126.7z` (~1,96 GB).
3. Tải ba model bắt buộc từ Hugging Face.
4. Kiểm tra kích thước và SHA256.
5. Ghi log vào `logs/install.log`.

Tải lại gián đoạn: chạy lại cùng lệnh. `curl` tiếp tục từ file dở. Không chạy hai installer cùng lúc.

### 3.2 Thêm model base (tùy chọn)

Chế độ **Tối đa / Maximum** cần model base:

```powershell
.\install-local.ps1 -WithBaseModel
```

File: `qwen_image_2.1_int8_convrot.safetensors` (~6,76 GiB). Không có file này, editor tự quay về Turbo 12 bước.

### 3.3 Kiểm tra model

```powershell
Get-ChildItem ComfyUI_windows_portable\ComfyUI\models\diffusion_models
Get-ChildItem ComfyUI_windows_portable\ComfyUI\models\text_encoders
Get-ChildItem ComfyUI_windows_portable\ComfyUI\models\vae
```

Kích thước đúng:

| File | Byte |
|---|---:|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 7.256.787.829 |
| `qwen_image_2.1_int8_convrot.safetensors` | 7.256.783.064 |
| `qwen3vl_8b_int8_convrot.safetensors` | 9.350.798.360 |
| `qwen_image_2.1_vae_bf16.safetensors` | 675.509.688 |

File đang tải dở không dùng được. Chỉ tiếp tục khi SHA256 khớp.

---

## 4. Giải nén runtime

```powershell
.\prepare-runtime.ps1
```

Script:

1. Kiểm tra SHA256 của `downloads/7zr.exe`.
2. Chờ file 7z đủ dung lượng.
3. Giải nén vào `ComfyUI_windows_portable/`.
4. Chạy Python nhúng để kiểm tra PyTorch/CUDA và GPU.

Kết quả mong đợi có `TORCH ... CUDA ... AVAILABLE True` và tên GPU.

Nếu lỗi CUDA:

- Kiểm tra `nvidia-smi`.
- Cập nhật driver NVIDIA (CUDA 12.6 vẫn dùng driver mới hơn).
- Không cài lại torch từ Python hệ thống.
- Không đổi sang CUDA 13 nếu chưa có driver R580+.

---

## 5. Chép custom node

```powershell
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output

robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
```

Sau khi sửa code trong repo, luôn chép lại và khởi động lại ComfyUI. Nếu không, server vẫn chạy bản cũ.

Kiểm tra node đã nạp:

```powershell
Invoke-WebRequest -UseBasicParsing http://127.0.0.1:8188/mobile/config |
  Select-Object -ExpandProperty Content
```

Kỳ vọng có `vlm_enabled`, `forecast`, `mask`, `journal`, `report_categories`.

---

## 6. Ollama và VLM (tùy chọn)

VLM giúp phân tích ảnh, lập kế hoạch, dự đoán và đánh giá kết quả. Không có VLM, editor vẫn chạy nhưng bỏ qua các bước này.

1. Cài [Ollama](https://ollama.com/).
2. Tải model vision:

   ```powershell
   ollama pull qwen2.5vl:3b
   ```

3. Kiểm tra:

   ```powershell
   Invoke-RestMethod http://127.0.0.1:11434/api/tags
   ```

4. Nếu dùng model/endpoint khác:

   ```powershell
   $env:LCIM_VLM_BASE_URL = "http://127.0.0.1:11434/v1"
   $env:LCIM_VLM_MODEL = "qwen2.5vl:3b"
   $env:LCIM_VLM_API_KEY = ""
   ```

5. Tắt VLM:

   ```powershell
   $env:LCIM_VLM_ENABLED = "0"
   ```

Lưu ý VRAM: VLM và Qwen dùng chung GPU. Trên 6 GB, để `LCIM_VLM_KEEP_ALIVE=0s` (mặc định) để Ollama nhả VRAM sau mỗi lần gọi. Nếu đủ VRAM, đặt `5m` để giảm thời gian nạp.

---

## 7. Khởi động

### 7.1 Một nút

```powershell
.\Mo-ComfyUI.bat
```

- Nếu server chưa chạy: khởi động nền, ghi log vào `logs/server-*.log`, đợi tối đa 180 giây.
- Nếu server đã chạy: mở Edge ngay.
- Nếu cổng 8188 bị chiếm bởi chương trình khác: báo lỗi, không mở server thứ hai.

### 7.2 Hai bước

```powershell
.\Start-ComfyUI.bat
```

Giữ cửa sổ này mở. Sau đó:

```powershell
.\Open-ComfyUI-Edge.bat
```

### 7.3 Địa chỉ

| Trang | URL |
|---|---|
| Editor | `http://127.0.0.1:8188/mobile` |
| Editor alias | `http://127.0.0.1:8188/editor` |
| ComfyUI gốc | `http://127.0.0.1:8188/` |

Tắt server: đóng cửa sổ hoặc `Ctrl+C`. Đóng tab trình duyệt không tắt server.

---

## 8. Kết nối máy tính với máy chủ

### 8.1 Cùng máy

```text
http://127.0.0.1:8188/mobile
```

Server chỉ nghe `127.0.0.1`. Đây là mặc định an toàn.

### 8.2 Điện thoại / máy khác qua Tailscale

Không dùng `--listen 0.0.0.0`, không mở port router, không bật Funnel.

1. Cài Tailscale trên máy tính và điện thoại.
2. Đăng nhập cùng một tài khoản/tailnet.
3. Trên máy tính:

   ```powershell
   tailscale status
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. Trên điện thoại, bật Tailscale, mở URL HTTPS trong `serve status` + `/mobile`.
5. Tắt khi không dùng:

   ```powershell
   tailscale serve --https=443 off
   ```

Kiểm tra an toàn:

```powershell
tailscale serve status --json
```

Không được có `AllowFunnel` bật. Nếu có dịch vụ khác dùng cổng 443, script `remote-access/remote-control.py` sẽ dừng để tránh ghi đè.

### 8.3 Vì sao không dùng LAN IP?

Server bind `127.0.0.1` để tránh lộ ComfyUI (có quyền đọc/ghi file và dùng GPU) ra mạng LAN. Tailscale cung cấp HTTPS, xác thực thiết bị và mã hóa mà không cần mở firewall.

---

## 9. Cài như app (PWA)

1. Mở link `/mobile` bằng Chrome/Edge trên điện thoại.
2. Menu → **Cài đặt ứng dụng** / **Install app**.
3. Mở app từ màn hình chính.
4. App vẫn cần máy chủ và Tailscale; không có chế độ offline.

Nếu app đã cài báo 403 trong khi trình duyệt vẫn mở được: tải lại app sau khi cập nhật ComfyUI; kiểm tra Tailscale Android có giới hạn ứng dụng đi qua VPN không. Không tắt kiểm tra Origin/CSP.

---

## 10. Xử lý lỗi

| Hiện tượng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `Port 8188 is occupied` | Có server khác đang chạy | Kiểm tra `Get-NetTCPConnection -LocalPort 8188 -State Listen`, dừng đúng PID rồi mở lại |
| Trang trắng / 404 | Custom node chưa chép hoặc chưa restart | Chép lại bằng robocopy, khởi động lại ComfyUI |
| `Missing node` | Sai runtime hoặc workflow cũ | Dùng ComfyUI 0.45.0 và workflow trong `workflows/` |
| Thiếu VRAM | Độ phân giải/ảnh tham chiếu quá lớn | Giảm resolution, bớt ảnh, dùng Turbo, đóng app khác |
| RAM thấp / máy chậm | 16 GB không đủ cho ảnh lớn | Giảm resolution, batch 1, đóng ứng dụng nền |
| VLM không chạy | Ollama chưa bật hoặc sai model | `ollama serve`, `ollama pull qwen2.5vl:3b`, kiểm tra `/api/tags` |
| VLM chậm | Lần đầu nạp model | Đợi 10–25 giây; đặt `LCIM_VLM_KEEP_ALIVE=5m` nếu đủ VRAM |
| Ảnh gần như không đổi | Denoise quá thấp, không mask | Tăng denoise ≥ 55–70%, dùng mask, bật VLM strength |
| Ảnh bị đổi quá nhiều | Denoise cao, prompt rộng | Giảm denoise, bật khóa cấu trúc/chủ thể, mô tả rõ cần giữ |
| Mask lệch | Ảnh đang zoom/pan | Dùng công cụ Bàn tay, nhấn đúp trả 100%, tô lại |
| Không tải được ảnh | Mất WebSocket hoặc server lỗi | Xem `logs/server-*.stderr.log`, tải lại trang, kiểm tra `/history` |
| Tailscale không mở | Điện thoại chưa Connected / khác tailnet | Kiểm tra `tailscale status`, đăng nhập đúng tài khoản |
| HTTPS 403 | Proxy/app cài đặt chặn | Dùng đúng link `/mobile`, tải lại app, không tắt bảo mật |
| CUDA lỗi | Driver cũ / CUDA 13 | Cập nhật driver; không tự thay torch |

Log hữu ích:

```powershell
Get-ChildItem logs\server-*.stderr.log | Sort-Object LastWriteTime -Descending | Select-Object -First 1
Get-Content (Get-ChildItem logs\server-*.stderr.log | Sort-Object LastWriteTime -Descending | Select-Object -First 1)
```

---

## 11. Cập nhật

```powershell
git pull
.\prepare-runtime.ps1   # chỉ khi runtime thay đổi
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
```

Khởi động lại ComfyUI. Không chép đè thư mục `data/` (nhật ký/báo cáo cá nhân).

---

## 12. Gỡ cài đặt

- Dừng ComfyUI và watchdog.
- Xóa thư mục repo (bao gồm runtime và model) nếu không cần nữa.
- Gỡ Tailscale/Ollama nếu không dùng cho việc khác.
- Xóa dữ liệu trình duyệt của `/mobile` nếu muốn xóa cài đặt/tab đã lưu.

Không xóa `ComfyUI_windows_portable/ComfyUI/output/` nếu còn ảnh muốn giữ.

---

## English quick setup

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
.\install-local.ps1
.\prepare-runtime.ps1
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
.\Mo-ComfyUI.bat
```

Open `http://127.0.0.1:8188/mobile`. For phone access, install Tailscale on both devices and run:

```powershell
tailscale serve --bg --https=443 http://127.0.0.1:8188
tailscale serve status
```

Then open `https://<machine>.<tailnet>.ts.net/mobile` on the phone. Do not use `--listen 0.0.0.0`, port forwarding or Funnel.

Optional local VLM:

```powershell
ollama pull qwen2.5vl:3b
```

See the troubleshooting table above and the main [README](../README.md).

# Echapic Art

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Privacy: local by default](https://img.shields.io/badge/privacy-local%20by%20default-2fb7a6.svg)](#9-dữ-liệu-quyền-riêng-tư-và-bảo-mật)

**E**dit · **Cha**nge · **Pic**ture · **Art** — a local AI photo editor for Windows, built on ComfyUI and Qwen Image 2.1.

Trình chỉnh sửa ảnh bằng AI chạy cục bộ trên Windows, xây dựng trên ComfyUI và Qwen Image 2.1.

**Latest published version: v1.0.2** · [Release notes / Lịch sử phiên bản](CHANGELOG.md)

[Tiếng Việt](#tiếng-việt) · [English](#english) · [Setup](docs/SETUP.md) · [Features](docs/FEATURES.md) · [UI tour](docs/UI.md) · [Security / Bảo mật](SECURITY.md) · [Landing page / Trang giới thiệu](https://nguyenminhhieu19nht.github.io/Echapic-Art/)

> Edit offline on your PC after setup. If you connect by phone, your phone sends edit requests and selected images to your PC; the PC processes the edits and saves the results locally. The default setup does not use a cloud image API.

![Echapic Art on a phone](docs/screenshots/main-mobile.png)

---

# Tiếng Việt

## 1. Echapic Art là gì?

Echapic Art là một **trình chỉnh sửa ảnh bằng AI chạy cục bộ**, giao diện web/PWA tối ưu cho điện thoại và máy tính. Tên gọi ghép từ **Edit + Change + Picture + Art**: chỉnh sửa, thay đổi, hình ảnh và sáng tạo.

Sản phẩm gồm ba phần:

1. **Máy chủ ComfyUI** chạy trên máy tính của bạn, nạp model Qwen Image 2.1 và xử lý ảnh bằng GPU.
2. **Custom node `local_mobile_editor`** mở giao diện `/mobile`, thêm các tuyến API cho phân tích VLM, dự đoán, đánh giá ảnh, báo cáo lỗi và nhật ký chạy.
3. **Giao diện PWA** dùng được trên trình duyệt máy tính, điện thoại Android/iOS, có thể "Cài đặt ứng dụng" để mở như app riêng.

Sau khi cài môi trường chạy và tải đủ mô hình, bạn có thể chỉnh ảnh ngoại tuyến trên PC. Nếu dùng điện thoại, trình duyệt gửi yêu cầu chỉnh sửa và ảnh đã chọn đến PC qua Tailscale riêng; PC xử lý và lưu kết quả cục bộ. Điện thoại phải kết nối được với PC và không tự chạy mô hình. Cấu hình mặc định không dùng API tạo ảnh đám mây và không tính phí theo lượt.

## 2. Khác biệt so với các cách chỉnh sửa ảnh khác

| Tiêu chí | Chỉnh ảnh truyền thống (Photoshop, Lightroom, GIMP…) | Chỉnh ảnh bằng AI đám mây (Midjourney, DALL·E, Firefly, app AI…) | **Echapic Art** |
|---|---|---|---|
| Cách làm | Tự chọn vùng, kéo màu, blend, clone, retouch từng pixel | Gõ prompt, gửi ảnh lên dịch vụ, nhận kết quả | Gõ yêu cầu bằng ngôn ngữ tự nhiên, khoanh vùng nếu cần; AI hiểu ảnh và lập kế hoạch chỉnh sửa |
| Nơi xử lý | Máy của bạn | Máy chủ của nhà cung cấp | **Máy của bạn** (GPU local) |
| Quyền riêng tư | Tùy công cụ và cấu hình | Ảnh được gửi đến dịch vụ | **Xử lý trên PC theo mặc định**; điện thoại gửi ảnh đến PC nếu dùng truy cập từ xa |
| Chi phí | Mua license / thuê bao phần mềm | Credit hoặc thuê bao theo tháng, tính theo lượt | **Không phí theo lượt**; chỉ tốn điện và phần cứng của bạn |
| Giữ chi tiết gốc | Rất tốt nếu làm kỹ, nhưng tốn thời gian | Hạn chế; AI dễ đổi mặt, chữ, logo, bố cục | Kiểm soát bằng mask, denoise, khóa cấu trúc, khóa chủ thể, ảnh tham chiếu và VLM |
| Điều khiển vùng | Chính xác tuyệt đối bằng tay | Thường chỉ prompt, ít khi khoanh vùng chính xác | **Mask + cọ + tẩy + chạm vùng + bảo vệ vùng tô + mở rộng khung** |
| Hiểu yêu cầu | Không có AI hiểu ngữ nghĩa | Có, nhưng là hộp đen | Có **VLM 3 vai** (analyst → planner → critic) đọc ảnh, lập kế hoạch và phản biện trước khi vẽ |
| Dự đoán trước khi chạy | Không | Không hoặc rất hạn chế | **Dự đoán kết quả** bằng VLM trước khi tốn thời gian render |
| Duyệt trước khi vẽ | Không áp dụng | Không | **Cổng duyệt**: xem kế hoạch, sửa prompt cuối rồi mới chạy Qwen |
| Lịch sử và báo cáo | Tự quản lý file | Lưu trên cloud của dịch vụ | **Nhật ký cục bộ** + đánh giá ảnh + báo cáo lỗi 15 nhóm |
| Kết nối | Cài trên máy | Internet bắt buộc | Local: chỉ cần máy tính. Từ xa: Tailscale riêng, không mở cổng ra Internet |
| Tốc độ | Nhanh với thao tác nhỏ, chậm với retouch lớn | Vài giây đến vài chục giây | Tùy GPU: khoảng 1–3 phút ở chế độ Turbo trên GPU 6 GB; chậm hơn ở chế độ chất lượng cao |
| Kiểm soát phiên bản | File PSD/layered | Phụ thuộc dịch vụ, model có thể đổi | **Bạn giữ code, model, workflow và dữ liệu** |

**Tóm lại:** công cụ truyền thống mạnh về kiểm soát pixel nhưng chậm và đòi kỹ năng; AI đám mây nhanh và dễ nhưng phải đánh đổi quyền riêng tư, chi phí và độ ổn định. Echapic Art lấy thế mạnh **hiểu ngôn ngữ** của AI, thêm **kiểm soát vùng** của công cụ truyền thống, và mặc định xử lý ảnh **trên máy của bạn**.

## 3. Tính năng chính

### 3.1 Ba chế độ chỉnh sửa

- **Thủ công (Manual)** — đầy đủ công cụ: mask, mở rộng khung, nền, VLM, dự đoán, duyệt trước khi vẽ. Phù hợp khi cần kiểm soát cao.
- **Trực tiếp (Direct)** — bỏ qua VLM/duyệt/dự đoán, chỉ gửi ảnh, prompt và thông số. Phù hợp khi đã biết rõ mình muốn gì và cần chạy nhanh.
- **Tự động (Automatic)** — VLM tự chọn denoise, độ phân giải, tốc độ, khóa cấu trúc, khóa chủ thể và preset phù hợp, sau đó hiển thị lý do. Bạn vẫn có thể sửa lại.

### 3.2 Hai cách xử lý ảnh

- **Xử lý theo lượt (Separate edits)** — mỗi ảnh gốc là một job riêng, dùng chung prompt/thiết lập. Tối đa 5 job xếp hàng cùng lúc; ảnh thứ 6 trở đi chờ tới khi có chỗ trống, kết quả hiện ngay khi từng ảnh xong. Khi đã có từ 2 ảnh, nút **Tải tất cả ảnh về (ZIP)** xuất hiện dưới nút tải từng ảnh.
- **Ghép ảnh (Combine images)** — nhiều ảnh và nhóm ảnh tham chiếu được đưa vào cùng một job. Ảnh đầu tiên quyết định tỷ lệ kết quả.

### 3.3 Vùng chỉnh sửa và mask

- Cọ, tẩy, chạm vùng (flood-fill màu cục bộ), bàn tay, hoàn tác, xóa nét tô (biểu tượng thùng rác + bút, chỉ xóa nét tô chứ không xóa ảnh).
- Cỡ cọ, bù con trỏ (vẽ lệch lên trên ngón tay), cọ bám mép, co/giãn vùng tô. Nút Co/Giãn hiện phần trăm vùng đã tô ngay bên dưới, nhấn xong có thông báo và hiệu ứng để biết đã chạy.
- Ảnh gốc đã tải lên có ảnh thu nhỏ bên phải; chạm để mở ảnh lớn, chạm ra ngoài hoặc nút × để đóng.
- Phóng to bằng chụm hai ngón hoặc `+ / −`, kéo ảnh bằng công cụ Bàn tay, nhấn đúp để trả về 100%.
- **Bảo vệ vùng tô**: chỉ cho phép AI sửa bên ngoài vùng đã tô.
- Mask được làm mềm viền trước khi gửi, giảm đường ghép cứng.

### 3.4 Mức độ biến đổi

- Denoise 20–100%, có thanh kéo, ô nhập số và mức nhanh 35/55/75/100%.
- **Khóa cấu trúc**: giữ dáng, bố cục, đường nét chủ thể.
- **Giữ đồng nhất chủ thể**: ưu tiên giữ mặt, nhãn chai, logo.
- **Để VLM chọn mức độ**: VLM đề xuất mức thay đổi theo yêu cầu và ảnh.

### 3.5 Khung hình, nền và ảnh tham chiếu

- **Mở rộng khung (outpainting)**: tự động, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3. Ảnh gốc giữ nguyên, chỉ phần viền mới được vẽ tiếp.
- **Tách và thay nền** theo mô tả (prompt), giữ hướng sáng và viền chủ thể.
- **Nhóm ảnh phụ**: thêm ảnh tham chiếu kèm positive/negative prompt riêng cho từng nhóm.

### 3.6 VLM và chất lượng

- **VLM 3 vai**: analyst đọc ảnh và xác định mục tiêu/chi tiết cần giữ; planner viết kế hoạch; critic loại bỏ thay đổi quá đà và ảo giác.
- **Xem suy luận**: đọc lại từng vai, prompt cuối gửi Qwen, độ trễ và mô hình đã dùng. **Yêu cầu gốc** mặc định thu gọn và nằm chung vùng cuộn với suy luận, nên không còn che nội dung khi prompt dài.
- **Dự đoán kết quả**: VLM đọc ảnh + prompt + thiết lập và mô tả kết quả khả thi, thay đổi dự kiến, rủi ro, độ tin cậy. Tự cập nhật sau 1,6 giây ngừng chỉnh.
- **Dừng để duyệt trước khi vẽ**: xem kế hoạch, sửa prompt cuối, rồi mới chạy Qwen.
- **Đánh giá ảnh sau khi vẽ**: 3 vai anatomy/fidelity/artifact trả verdict, điểm và lỗi cụ thể. Kết quả viết đúng ngôn ngữ đang chọn trong Cài đặt (Tiếng Việt/English), kể cả khi prompt gốc viết bằng ngôn ngữ khác.
- **Báo cáo lỗi**: 15 nhóm lỗi (tay, mặt, quần áo, ánh sáng, viền ghép, chữ/logo…), lưu kèm ảnh tham chiếu và trạng thái xử lý.
- **Nhật ký chạy**: lưu cục bộ các mốc queued → executing → completed, thời lượng, prompt cuối, kết quả và đánh giá. Có giới hạn dung lượng, không gửi lên cloud.

### 3.7 Tốc độ và xuất ảnh

- **Nhanh** — Turbo 8 bước.
- **Cân bằng** — Turbo 12 bước (mặc định).
- **Tối đa** — base 25 bước, chậm hơn khoảng 3 lần nhưng giữ chi tiết tốt hơn; cần model base.
- Xuất **PNG / JPG / WebP**, chỉnh chất lượng JPG/WebP.
- So sánh **Trước / Sau**, tải ảnh về thiết bị. Với 2 ảnh trở lên trong một tab, **Tải tất cả ảnh về (ZIP)** gói toàn bộ kết quả vào một tệp, không cần thư viện ngoài và vẫn chạy ngoại tuyến.
- Hiển thị **credit ước tính** và thời gian dự kiến (chỉ là ước tính nội bộ, không phải chi phí API).

### 3.8 Giao diện và trải nghiệm

- **28 theme sáng/tối** phổ biến, tìm kiếm, nhập theme JSON, sao chép theme hiện tại.
- **19 mục hướng dẫn** trong Cài đặt, có tìm kiếm; mỗi tính năng có nút `i` giải thích ngay.
- **25 tips** tự đổi mỗi 30 giây, có thể tắt.
- **Tab đa phiên**: mỗi tab giữ ảnh, prompt, tiến độ và kết quả riêng; giữ tab 550 ms hoặc nhấp đúp để đổi tên.
- **Chạy ngầm**: nhớ job đang chạy, khôi phục qua `/history` sau khi tải lại; thông báo cục bộ khi xong (không phải push server).
- **Trạng thái máy chủ**: online/offline, VRAM, nút **Dừng** gửi `/interrupt`.
- **PWA**: cài lên màn hình chính Android/iOS; vẫn cần máy chủ và Tailscale khi dùng từ xa.
- Song ngữ **Tiếng Việt / English**, lưu lựa chọn trên trình duyệt.

## 4. Giới thiệu giao diện

![Giao diện chính trên máy tính](docs/screenshots/main-desktop.png)

Giao diện được chia thành bốn bước:

1. **Ảnh gốc** — chọn nhiều ảnh, dán từ clipboard, sắp xếp thứ tự, xóa ảnh.
2. **Vùng chỉnh sửa** — bốn nút gọn mở bảng công cụ: Công cụ, Mức độ, Khung hình, Nền.
3. **Yêu cầu chỉnh sửa** — thẻ dự đoán kết quả, positive/negative prompt, tùy chọn nâng cao (độ phân giải, tốc độ), nhóm ảnh phụ.
4. **Kết quả** — xem Trước/Sau, đánh giá ảnh, báo cáo lỗi, tải ảnh.

Các nút trên header: **Máy chủ** (trạng thái + VRAM), **ComfyUI gốc** (mở giao diện node), **Cài đặt**.

### 4.1 Cài đặt (Settings)

![Cài đặt](docs/screenshots/settings.png)

Bảy nhóm cài đặt:

| Nhóm | Nội dung |
|---|---|
| **Chung** | Ngôn ngữ Việt/Anh, sáng/tối, kho theme, ảnh đại diện app, nhớ lựa chọn lặp lại, tips |
| **Tạo ảnh** | Độ phân giải mặc định, tốc độ vẽ, định dạng xuất, chất lượng JPG/WebP, hiện credit ước tính |
| **VLM** | Bật VLM, 3 vai, dịch tiếng Việt, dự đoán kết quả, preset phản biện, cổng duyệt, rung, thẻ gọn |
| **Vùng chọn** | Hiện mask/outpaint, cỡ cọ mặc định, bù con trỏ, cọ bám mép, độ nhạy chạm vùng, tỷ lệ mở rộng, denoise mặc định |
| **Hướng dẫn** | Tìm kiếm 19 mục giải thích, mở kho tips |
| **Chạy ngầm** | Nhớ job đang chạy, thông báo khi xong, xin quyền thông báo |
| **Dữ liệu** | Trạng thái máy chủ/VRAM, xóa tab đã lưu, đặt lại cài đặt |

![Cài đặt tạo ảnh](docs/screenshots/settings-create.png)

### 4.2 Công cụ mask, mức độ, theme và hướng dẫn

| | |
|---|---|
| ![Công cụ tô vùng](docs/screenshots/mask-tools.png) | ![Mức độ biến đổi](docs/screenshots/strength.png) |
| Cọ, tẩy, chạm vùng, bàn tay, bù con trỏ, bảo vệ vùng tô | Denoise, khóa cấu trúc, giữ chủ thể, để VLM chọn mức |
| ![Kho theme](docs/screenshots/themes.png) | ![Hướng dẫn](docs/screenshots/guide.png) |
| 28 theme sáng/tối, nhập JSON | 19 mục hướng dẫn có tìm kiếm |

![Vẽ mask](docs/screenshots/mask-paint.png)

![Trước và sau](docs/screenshots/before-after.png)

## 5. Hướng dẫn tải và cài đặt

Chi tiết đầy đủ và xử lý lỗi: [`docs/SETUP.md`](docs/SETUP.md).

> **Mẹo cho người mới:** nếu bạn không quen PowerShell, ComfyUI hoặc Tailscale, hãy mở thư mục repo này bằng một **AI agent** (OpenCode, Claude Code, Cursor…) và dán mục 10 của `UPGRADE-PLAN.md`. Agent có thể đọc repo, chạy script, kiểm tra log và hướng dẫn từng bước. Bạn vẫn nên tự xác nhận các lệnh xóa/tải model trước khi chạy.

### 5.1 Yêu cầu

- Windows 10/11 64-bit.
- GPU NVIDIA (đã kiểm thử RTX 3050 Laptop 6 GB VRAM), driver hỗ trợ CUDA 12.6.
- RAM khuyến nghị 16 GB; ổ trống khoảng 40–50 GB.
- Microsoft Edge (hoặc Chrome) để mở giao diện.
- Sau khi cài đặt và tải đủ mô hình, chỉnh ảnh trực tiếp trên PC không cần Internet. Ollama là tùy chọn cho VLM.

### 5.2 Tải repo

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
```

Hoặc vào GitHub → **Code** → **Download ZIP** rồi giải nén.

### 5.3 Tải ComfyUI và model

Mở PowerShell tại thư mục repo:

```powershell
.\install-local.ps1
# Tùy chọn: tải thêm model base cho chế độ Tối đa
.\install-local.ps1 -WithBaseModel
```

Script tải ComfyUI Portable NVIDIA CUDA 12.6 v0.45.0 và ba file model bắt buộc, kiểm tra kích thước/SHA256:

| File | Dung lượng | Thư mục |
|---|---:|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 6,76 GiB | `models/diffusion_models` |
| `qwen3vl_8b_int8_convrot.safetensors` | 8,71 GiB | `models/text_encoders` |
| `qwen_image_2.1_vae_bf16.safetensors` | 0,63 GiB | `models/vae` |

Model base tùy chọn: `qwen_image_2.1_int8_convrot.safetensors` (6,76 GiB).

### 5.4 Giải nén runtime

```powershell
.\prepare-runtime.ps1
```

Script giải nén `downloads/ComfyUI_windows_portable_nvidia_cu126.7z` và kiểm tra CUDA/PyTorch bằng Python nhúng. Không dùng Python hệ thống, không tự `pip install torch`.

### 5.5 Chép custom node vào runtime

```powershell
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
```

### 5.6 Cài Ollama và model vision (tùy chọn, cho VLM)

```powershell
ollama pull qwen2.5vl:3b
```

Mặc định Echapic Art gọi `http://127.0.0.1:11434/v1`. Nếu Ollama không chạy, editor vẫn hoạt động nhưng bỏ qua phân tích VLM và dùng prompt gốc.

### 5.7 Chạy

```powershell
.\Mo-ComfyUI.bat
```

Nút này tự khởi động ComfyUI nền nếu chưa chạy, đợi máy chủ sẵn sàng rồi mở Edge tại `http://127.0.0.1:8188/mobile`.

Cách khác:

```powershell
.\Start-ComfyUI.bat
.\Open-ComfyUI-Edge.bat
```

Giao diện node gốc: `http://127.0.0.1:8188/`.
Giao diện điện thoại/máy tính: `http://127.0.0.1:8188/mobile` (alias `/editor`).
Tắt server: đóng cửa sổ server hoặc `Ctrl+C`. Đóng tab trình duyệt không tắt server.

## 6. Kết nối máy tính với máy chủ

### 6.1 Cùng một máy

Máy chủ ComfyUI và trình duyệt chạy trên cùng máy tính. Mở:

```text
http://127.0.0.1:8188/mobile
```

Đây là cách an toàn nhất. Server chỉ lắng nghe `127.0.0.1`, không mở ra mạng LAN/Internet.

### 6.2 Từ điện thoại hoặc máy khác bằng Tailscale

Không dùng `--listen 0.0.0.0` và không mở cổng router. Dùng Tailscale Serve để tạo HTTPS riêng trong tailnet:

1. Cài Tailscale trên máy tính và điện thoại, đăng nhập **cùng một tài khoản**.
2. Trên máy tính, bật ComfyUI (`Mo-ComfyUI.bat`).
3. Mở PowerShell và chạy:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. Trên điện thoại, bật Tailscale và mở địa chỉ HTTPS hiện trong `tailscale serve status`, thêm `/mobile`:

   ```text
   https://<ten-may>.<tailnet>.ts.net/mobile
   ```

5. Tắt proxy từ xa khi không cần:

   ```powershell
   tailscale serve --https=443 off
   ```

Lưu ý:

- Điện thoại phải **Connected** trong Tailscale và cùng tailnet.
- Không bật Funnel; Echapic Art chỉ dùng Serve nội bộ tailnet.
- Máy tính phải bật, không ngủ, ComfyUI đang chạy.
- Tailscale có thể dùng relay mã hóa khi không kết nối trực tiếp được; đây không phải cloud AI nhưng vẫn có hạ tầng mạng trung gian.
- Chỉ cấp quyền trong tailnet cho người dùng và thiết bị đáng tin cậy. Người truy cập được ComfyUI có thể đọc ảnh đầu vào, kết quả, nhật ký hoặc gửi tác vụ dùng GPU.

### 6.3 Cài như app trên điện thoại

Mở link `/mobile` bằng Chrome/Edge → menu → **Cài đặt ứng dụng** (hoặc **Thêm vào màn hình chính**). App mở standalone nhưng vẫn cần máy chủ và Tailscale.

## 7. Sử dụng nhanh

1. Mở `/mobile`, chọn **Thêm ảnh** hoặc **Dán ảnh**.
2. Chọn chế độ **Xử lý theo lượt** hoặc **Ghép ảnh**.
3. Tô mask nếu chỉ muốn sửa một vùng; bật **Bảo vệ vùng tô** nếu muốn giữ vùng đó.
4. Nhập prompt. Ví dụ:

   ```text
   Đổi màu tường thành trắng. Giữ nguyên đồ đạc, ánh sáng, góc chụp và bố cục.
   ```

5. Chọn độ phân giải (mặc định 768) và tốc độ (Cân bằng 12 bước).
6. Xem **Dự đoán kết quả**; bật **Dừng để duyệt** nếu muốn sửa prompt cuối.
7. Nhấn **Chạy chỉnh sửa**. Theo dõi tiến độ, thời gian còn lại và VRAM.
8. Xem **Trước / Sau**, đánh giá ảnh, tải PNG/JPG/WebP.

Mẹo prompt: nêu rõ **đổi gì**, **giữ gì**, **phong cách/ánh sáng**, và tránh liệt kê quá nhiều thứ không liên quan. Với ảnh có chữ/logo/mặt người, bật khóa chủ thể và mô tả rõ cần giữ.

## 8. Cấu hình nâng cao

Các biến môi trường của custom node (giữ tiền tố `LCIM_` để tương thích bản cũ):

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `LCIM_VLM_ENABLED` | `1` | `0` tắt VLM, dùng prompt gốc |
| `LCIM_VLM_BASE_URL` | `http://127.0.0.1:11434/v1` | Endpoint tương thích OpenAI |
| `LCIM_VLM_MODEL` | tự dò | Tên model vision; để trống để tự chọn |
| `LCIM_VLM_API_KEY` | trống | Bearer token nếu dùng server khác |
| `LCIM_VLM_TIMEOUT` | `45` | Giây trước khi quay về prompt gốc |
| `LCIM_VLM_THINKING` | `1` | `1` bật 3 vai analyst → planner → critic |
| `LCIM_VLM_KEEP_ALIVE` | `0s` | Giữ model VLM trong VRAM; `5m` nếu đủ VRAM |
| `LCIM_VLM_IMAGE_SIZE` | `1024` | Cạnh dài ảnh gửi VLM |
| `LCIM_2D_LINEART` | `1` | Thêm lineart tham chiếu cho ảnh 2D/anime |
| `LCIM_EDIT_PROFILE` | `auto` | `fast` / `balanced` / `max` / `auto` |
| `LCIM_FORECAST_KEEP_ALIVE` | `30s` | Giữ model dự đoán giữa các lần chỉnh |
| `LCIM_REPORT_PROMOTE_THRESHOLD` | `3` | Ngưỡng gợi ý nhóm lỗi trong báo cáo |

Đặt biến trong PowerShell trước khi chạy, ví dụ:

```powershell
$env:LCIM_VLM_THINKING = "0"
.\Mo-ComfyUI.bat
```

## 9. Dữ liệu, quyền riêng tư và bảo mật

- **Chỉnh ảnh ngoại tuyến trên PC:** quá trình tải runtime và mô hình ban đầu cần Internet. Sau khi cài đặt, ComfyUI xử lý trên PC; nếu bật VLM (mô hình ngôn ngữ thị giác), hãy dùng Ollama và một mô hình đã tải về trên cùng máy.
- **Dùng điện thoại:** điện thoại gửi ảnh và yêu cầu qua Tailscale Serve và nhận kết quả từ PC để hiển thị. PC lưu kết quả cục bộ; nếu bạn tải ảnh xuống điện thoại, điện thoại cũng có một bản sao. Giới hạn quyền trong tailnet, không bật Funnel và không mở cổng router.
- **Tệp trên PC:** với bản cài mặc định, trong `ComfyUI_windows_portable/ComfyUI/`, ảnh tải lên nằm ở `input/`, kết quả ở `output/Qwen_Image_2.1/`, nhật ký và báo cáo ở `custom_nodes/local_mobile_editor/data/`. Nhật ký có thể chứa prompt và tham chiếu ảnh. Các thư mục dữ liệu này không được đưa vào Git.
- **Dữ liệu trình duyệt:** tùy chọn và thông tin khôi phục tác vụ lưu trong `localStorage`. Trạng thái tab, có thể gồm prompt và tham chiếu ảnh đã tải lên hoặc ảnh kết quả, lưu trong `sessionStorage`. Service worker không lưu ảnh, prompt hay phản hồi vào bộ nhớ đệm.
- **VLM từ xa:** mặc định VLM dùng điểm cuối trên cùng PC. Nếu bật VLM và đặt `LCIM_VLM_BASE_URL` trỏ sang máy chủ khác, ảnh và prompt có thể được gửi đến máy chủ đó.
- Xem [chính sách bảo mật](SECURITY.md) để báo cáo lỗ hổng qua kênh riêng. Không đính kèm dữ liệu thật vào báo cáo.

## 10. Cấu trúc repo

```text
Echapic Art/
├─ README.md                     Tổng quan song ngữ
├─ CHANGELOG.md                  Lịch sử phiên bản
├─ SECURITY.md                   Chính sách báo cáo bảo mật
├─ docs/
│  ├─ index.html                 Trang giới thiệu tĩnh cho tài liệu công khai
│  ├─ SETUP.md                   Cài đặt, kết nối, xử lý lỗi chi tiết
│  ├─ FEATURES.md                Tham chiếu tính năng và cài đặt
│  ├─ UI.md                      Tour giao diện kèm ảnh
│  └─ screenshots/               Ảnh giao diện (không chứa ảnh cá nhân)
├─ custom_nodes/
│  ├─ local_mobile_editor/       PWA /mobile, backend VLM, records, tests
│  └─ local_clipboard/           Dán ảnh từ clipboard
├─ workflows/                    Workflow ComfyUI chính thức và bản Local
├─ install-local.ps1             Tải ComfyUI + model, kiểm tra SHA256
├─ prepare-runtime.ps1           Giải nén runtime, kiểm tra CUDA
├─ Mo-ComfyUI.bat                Khởi động server + mở Edge
├─ Start-ComfyUI.bat             Chỉ khởi động server
├─ Open-ComfyUI-Edge.bat         Mở giao diện /mobile
├─ watch-comfyui.py              Watchdog tự khởi động lại server
└─ remote-access/                Script Tailscale Serve (không kèm dữ liệu máy)
```

## 11. Giới hạn đã biết

- **Chưa cài SAM**: chạm vùng là flood-fill màu cục bộ, không phải segmentation vật thể phức tạp.
- **Chưa cài ControlNet**: khóa cấu trúc dùng latent + denoise thấp + prompt, không phải ControlNet thật.
- **Chưa cài rembg/U2Net**: thay nền dựa trên prompt + giữ chủ thể.
- **Chưa có face-lock/PuLID/InstantID**: giữ mặt dựa trên prompt, ảnh tham chiếu và khóa chủ thể.
- **Mask mất khi tải lại trang** (lưu trong bộ nhớ trình duyệt).
- **Nhiều tab dùng chung một GPU**: xếp hàng, không chạy song song thật.
- **Độ phân giải cao / nhiều ảnh tham chiếu** có thể thiếu VRAM/RAM.
- **Chế độ Tối đa** (base 25 bước) có thể mất 10–15 phút trên GPU 6 GB.
- **Credit chỉ là ước tính nội bộ**, không phải chi phí API.
- **Thông báo không phải push server**: nếu OS treo trang, thông báo đến khi mở lại.
- **AI không đảm bảo giữ nguyên pixel**; luôn xem Trước/Sau và đánh giá ảnh.
- Chưa kiểm thử đầy đủ trên mọi GPU, driver, điện thoại và trình duyệt.

## 12. Phiên bản 1.0.2

- **Phiên bản:** 1.0.2
- **Ngày phát hành:** 2026-12-06
- **Trạng thái:** bản public thứ ba; thêm tải tất cả ảnh dạng ZIP, xem ảnh gốc phóng to, nâng giới hạn xếp hàng lên 5, gộp yêu cầu gốc vào khung suy luận, sửa ngôn ngữ đánh giá ảnh và phản hồi Co/Giãn vùng tô.
- **Nền tảng đã kiểm thử:** Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge.
- **Báo lỗi thông thường:** mở issue kèm các bước và ví dụ giả lập; chỉ chia sẻ trích đoạn log đã loại bỏ thông tin riêng tư. Báo lỗ hổng theo [chính sách bảo mật](SECURITY.md).

Xem [`CHANGELOG.md`](CHANGELOG.md).

---

# English

## 1. What is Echapic Art?

Echapic Art is a **local AI photo editor** with a mobile-first web/PWA interface. The name combines **Edit + Change + Picture + Art**.

It has three parts:

1. A **ComfyUI server** on your own computer, running Qwen Image 2.1 on your GPU.
2. The **`local_mobile_editor` custom node**, which serves `/mobile` and adds VLM analysis, forecasting, image review, issue reports and run records.
3. A **PWA** that works in a desktop browser or on Android/iOS and can be installed like an app.

After installing the runtime and models, you can edit offline on the PC. If you use a phone, its browser sends edit requests and selected images to the PC over private Tailscale access. The PC processes the edits and saves results locally. The phone must be able to reach the PC and does not run the model. The default setup does not use a cloud image API or charge per edit.

## 2. How it differs from other editors

| | Traditional editing (Photoshop, Lightroom, GIMP…) | Cloud AI editing (Midjourney, DALL·E, Firefly, AI apps…) | **Echapic Art** |
|---|---|---|---|
| Method | Manual selections, masks, cloning, pixel retouching | Prompt, upload, wait for a cloud result | Natural-language request plus optional mask; AI reads the image and plans the edit |
| Processing | Your computer | Vendor servers | **Your computer** (local GPU) |
| Privacy | Depends on the tool and setup | Images are sent to the service | **Processed on the PC by default**; phone access sends images to the PC |
| Cost | License or subscription | Credits/subscription per generation | **No per-image fee**; only your electricity and hardware |
| Preserving detail | Excellent with skill and time | Limited; faces, text, logos and layout often drift | Masks, denoise, structure/identity locks, reference images and VLM planning |
| Regional control | Pixel-perfect by hand | Mostly prompt-only | **Mask, brush, eraser, tap region, protect area, outpainting** |
| Understanding intent | No semantic AI | Yes, but a black box | **Three VLM roles** (analyst → planner → critic) before sampling |
| Preflight preview | No | Rarely | **Result forecast** from a lightweight VLM |
| Approval gate | Not applicable | No | **Stop to approve**: edit the final prompt before Qwen runs |
| History and reports | You manage files | Vendor cloud | **Local run journal** + quality review + 15-category issue reports |
| Connectivity | Installed locally | Internet required | Local by default; remote through your private Tailscale network |
| Speed | Fast for small edits, slow for large retouching | Seconds to a minute | GPU-dependent: roughly 1–3 minutes on Turbo with a 6 GB GPU; slower in Maximum mode |
| Version control | PSD/layered files | Vendor-controlled, models change | **You keep code, models, workflows and data** |

**In short:** traditional tools win on pixel control but require time and skill; cloud AI is easy but trades privacy, cost and stability. Echapic Art combines AI **language understanding** with traditional **regional control**, and processes images **on your PC** by default.

## 3. Main features

### 3.1 Three editing modes

- **Manual** — full toolset: masks, outpainting, background replacement, VLM, forecast and the approval gate. Best for precise work.
- **Direct** — skips VLM, approval and forecast; sends only images, prompt and settings. Best when you already know exactly what you want.
- **Automatic** — the VLM chooses denoise, resolution, speed, structure/identity locks and a critic preset, then explains why. You can override everything.

### 3.2 Two processing layouts

- **Separate edits** — each source image is an independent job sharing one prompt and settings. Up to five jobs are queued at a time; the sixth and later wait for a free slot, and each result appears as soon as it finishes. With two or more images, **Download all images (ZIP)** appears under the single-image download.
- **Combine images** — multiple images and reference groups go into one job. The first image sets the output aspect ratio.

### 3.3 Region and mask tools

- Brush, eraser, tap region (local colour flood fill), hand, undo, clear paint (trash + pencil icon: it removes the paint, not the photo).
- Brush size, cursor offset (draw above your finger), magnetic edge brush, shrink/expand mask. The coverage percentage sits under the buttons, and each click shows a toast plus a pulse so you can see it worked.
- Source thumbnails open a full-screen viewer on tap; tap the backdrop or × to close.
- Pinch zoom or `+ / −`, pan with the Hand tool, double-tap to reset.
- **Protect painted area**: only edit outside the painted region.
- The mask edge is softened before upload to reduce hard seams.

### 3.4 Change strength

- Denoise 20–100% with slider, numeric input and 35/55/75/100% presets.
- **Lock structure**: keep pose, layout and silhouette.
- **Keep subject identity**: prioritise faces, product labels and logos.
- **Let VLM choose strength**: the VLM proposes a value from the image and request.

### 3.5 Framing, background and references

- **Outpainting**: auto, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3. The original stays intact; only the new border is repainted.
- **Background replacement** from a prompt, preserving subject edges and light direction.
- **Reference groups** with optional positive/negative prompts per group.

### 3.6 VLM and quality

- **Three VLM roles**: analyst maps the target and what must be preserved; planner writes the edit plan; critic removes overreach and hallucinations.
- **View reasoning**: read each role, the final prompt sent to Qwen, latency and model. **Original request** starts collapsed and scrolls together with the reasoning, so a long prompt no longer hides the analysis.
- **Result forecast**: a lightweight VLM reads the image, prompt and settings and describes the likely result, expected changes, risks and confidence. Updates 1.6 s after you stop editing.
- **Stop to approve before drawing**: review the plan, edit the final prompt, then run Qwen.
- **Post-render review**: anatomy/fidelity/artifact roles return a verdict, score and specific findings, written in the language selected in Settings (Vietnamese/English) even when the prompt is in another language.
- **Issue reports**: 15 categories (hands, face, clothing, lighting, seams, text/logo…), stored with image references and a triage status.
- **Run journal**: local queued → executing → completed timeline, duration, final prompt, results and review. Bounded, never uploaded.

### 3.7 Speed and export

- **Fast** — Turbo 8 steps.
- **Balanced** — Turbo 12 steps (default).
- **Maximum** — base model 25 steps, about 3× slower but keeps more detail; requires the base model.
- Export **PNG / JPG / WebP** with quality control.
- **Before / After** comparison and download. With two or more images in a tab, **Download all images (ZIP)** packs every result into one file, with no extra library and while offline.
- **Estimated credits** and time (an internal estimate, not an API cost).

### 3.8 Interface and experience

- **28 popular light/dark themes**, search, custom JSON import and copy.
- **19 guide entries** in Settings with search; every feature has an `i` explanation.
- **25 tips** rotating every 30 seconds, optional.
- **Multiple tabs**, each with its own images, prompt, progress and results; hold 550 ms or double-click to rename.
- **Background sync**: remembers running jobs, restores through `/history`, local notification when done (not server push).
- **Server status**: online/offline, VRAM and a **Stop** button that calls `/interrupt`.
- **PWA install** on Android/iOS; the server and Tailscale are still required for remote use.
- **Vietnamese / English**, stored per browser.

## 4. Interface tour

![Desktop interface](docs/screenshots/main-desktop.png)

The editor is organised in four steps:

1. **Source images** — add several images, paste from clipboard, reorder or remove.
2. **Region and framing** — four compact buttons open sheets: Tools, Strength, Framing, Background.
3. **Edit request** — forecast card, positive/negative prompt, advanced options (resolution, speed), reference groups.
4. **Results** — Before/After, quality review, issue report and download.

The header has **Server** status/VRAM, **ComfyUI** (the native node graph) and **Settings**.

### 4.1 Settings

![Settings](docs/screenshots/settings.png)

Seven groups:

| Group | Contents |
|---|---|
| **General** | Vietnamese/English, light/dark, theme library, app avatar, remember repeated choices, tips |
| **Create** | Default resolution, render speed, export format, JPG/WebP quality, estimated credit display |
| **VLM** | VLM on/off, three roles, Vietnamese translation, forecast, critic preset, approval gate, vibration, compact cards |
| **Region** | Show mask/outpaint, default brush size, cursor offset, magnetic brush, tap tolerance, outpaint ratio, default denoise |
| **Guide** | Search 19 explanations, open the tips library |
| **Background** | Remember running jobs, notification when done, request permission |
| **Data** | Server/VRAM status, clear saved tabs, reset settings |

![Create settings](docs/screenshots/settings-create.png)

### 4.2 Mask, strength, themes and guide

| | |
|---|---|
| ![Mask tools](docs/screenshots/mask-tools.png) | ![Change strength](docs/screenshots/strength.png) |
| Brush, eraser, tap region, hand, cursor offset, protect area | Denoise, structure lock, identity lock, VLM strength |
| ![Theme library](docs/screenshots/themes.png) | ![Guide](docs/screenshots/guide.png) |
| 28 light/dark themes, JSON import | 19 searchable guide entries |

![Painting a mask](docs/screenshots/mask-paint.png)

![Before and after](docs/screenshots/before-after.png)

## 5. Download and install

Full details and troubleshooting: [`docs/SETUP.md`](docs/SETUP.md).

> **Tip for newcomers:** if PowerShell, ComfyUI or Tailscale feel unfamiliar, open this repository folder with an **AI agent** (OpenCode, Claude Code, Cursor…) and paste section 10 of `UPGRADE-PLAN.md`. The agent can read the repo, run scripts, inspect logs and walk you through setup. Still approve any delete or model-download command yourself.

### 5.1 Requirements

- Windows 10/11 64-bit.
- NVIDIA GPU (tested on an RTX 3050 Laptop, 6 GB VRAM) with a CUDA 12.6-capable driver.
- 16 GB RAM recommended; about 40–50 GB free disk.
- Microsoft Edge or Chrome.
- Once setup and model downloads are complete, editing directly on the PC does not require Internet access. Ollama is optional and only for VLM.

### 5.2 Clone the repository

```powershell
git clone https://github.com/nguyenminhhieu19nht/Echapic-Art.git
cd Echapic-Art
```

Or use GitHub → **Code** → **Download ZIP**.

### 5.3 Download ComfyUI and models

```powershell
.\install-local.ps1
# Optional: also download the base model for Maximum mode
.\install-local.ps1 -WithBaseModel
```

The script downloads ComfyUI Portable NVIDIA CUDA 12.6 v0.45.0 and the three required model files, checking size and SHA256:

| File | Size | Folder |
|---|---:|---|
| `qwen_image_2.1_turbo_int8_convrot.safetensors` | 6.76 GiB | `models/diffusion_models` |
| `qwen3vl_8b_int8_convrot.safetensors` | 8.71 GiB | `models/text_encoders` |
| `qwen_image_2.1_vae_bf16.safetensors` | 0.63 GiB | `models/vae` |

Optional base model: `qwen_image_2.1_int8_convrot.safetensors` (6.76 GiB).

### 5.4 Extract the runtime

```powershell
.\prepare-runtime.ps1
```

The script extracts the portable 7z archive and verifies CUDA/PyTorch with the embedded Python. Do not use the system Python or `pip install torch` from another environment.

### 5.5 Copy the custom nodes

```powershell
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output
robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
```

### 5.6 Install Ollama and a vision model (optional)

```powershell
ollama pull qwen2.5vl:3b
```

Echapic Art calls `http://127.0.0.1:11434/v1` by default. If Ollama is down, the editor still works and falls back to the original prompt.

### 5.7 Run

```powershell
.\Mo-ComfyUI.bat
```

This starts ComfyUI in the background if needed, waits for the server, then opens Edge at `http://127.0.0.1:8188/mobile`.

Alternatives:

```powershell
.\Start-ComfyUI.bat
.\Open-ComfyUI-Edge.bat
```

Native ComfyUI graph: `http://127.0.0.1:8188/`.
Editor: `http://127.0.0.1:8188/mobile` (alias `/editor`).
Stop the server by closing its window or pressing `Ctrl+C`. Closing the browser tab does not stop it.

## 6. Connecting the client to the server

### 6.1 Same machine

The ComfyUI server and the browser run on the same computer:

```text
http://127.0.0.1:8188/mobile
```

This is the safest setup. The server listens only on `127.0.0.1` and is not exposed to the LAN or Internet.

### 6.2 Phone or another computer with Tailscale

Do not use `--listen 0.0.0.0` and do not forward ports. Use Tailscale Serve for a private HTTPS URL inside your tailnet:

1. Install Tailscale on the PC and the phone, and sign in to the **same account**.
2. Start ComfyUI on the PC (`Mo-ComfyUI.bat`).
3. In PowerShell:

   ```powershell
   tailscale serve --bg --https=443 http://127.0.0.1:8188
   tailscale serve status
   ```

4. On the phone, connect Tailscale and open the HTTPS address from `serve status`, adding `/mobile`:

   ```text
   https://<machine>.<tailnet>.ts.net/mobile
   ```

5. Turn the remote proxy off when not needed:

   ```powershell
   tailscale serve --https=443 off
   ```

Notes:

- The phone must be **Connected** in Tailscale and in the same tailnet.
- Do not enable Funnel; Echapic Art uses tailnet-only Serve.
- The PC must stay awake and ComfyUI must be running.
- Tailscale may use an encrypted relay when a direct connection is impossible. It is not an AI cloud, but it is still network infrastructure.
- Use tailnet access rules to grant access only to trusted users and devices. Anyone with access to ComfyUI may be able to read inputs, results and records or submit jobs that use your GPU.

### 6.3 Install as a phone app

Open `/mobile` in Chrome/Edge → menu → **Install app** (or **Add to Home screen**). It opens standalone but still needs the server and Tailscale.

## 7. Quick usage

1. Open `/mobile`, choose **Add images** or **Paste image**.
2. Pick **Separate edits** or **Combine images**.
3. Paint a mask if you only want a region changed; enable **Protect painted area** to keep a region untouched.
4. Write the prompt, for example:

   ```text
   Change the wall to pure white. Preserve the furniture, lighting, camera angle and layout.
   ```

5. Choose resolution (default 768) and speed (Balanced 12 steps).
6. Read the **Result forecast**; enable **Stop to approve** if you want to edit the final prompt.
7. Press **Run edit**. Watch progress, remaining time and VRAM.
8. Compare **Before / After**, review the image, and download PNG/JPG/WebP.

Prompt tips: state **what to change**, **what to preserve**, **style/lighting**, and avoid unrelated details. For faces, text and logos, enable the identity lock and describe what must stay.

## 8. Advanced configuration

Custom-node environment variables (the `LCIM_` prefix is kept for backward compatibility):

| Variable | Default | Meaning |
|---|---|---|
| `LCIM_VLM_ENABLED` | `1` | `0` disables VLM and uses the original prompt |
| `LCIM_VLM_BASE_URL` | `http://127.0.0.1:11434/v1` | OpenAI-compatible endpoint |
| `LCIM_VLM_MODEL` | auto | Vision model name; empty means auto-discover |
| `LCIM_VLM_API_KEY` | empty | Bearer token for a non-local server |
| `LCIM_VLM_TIMEOUT` | `45` | Seconds before falling back to the original prompt |
| `LCIM_VLM_THINKING` | `1` | `1` enables analyst → planner → critic |
| `LCIM_VLM_KEEP_ALIVE` | `0s` | Keep the VLM in VRAM; `5m` when VRAM allows |
| `LCIM_VLM_IMAGE_SIZE` | `1024` | Longest side of the image sent to the VLM |
| `LCIM_2D_LINEART` | `1` | Add a lineart reference for 2D/anime results |
| `LCIM_EDIT_PROFILE` | `auto` | `fast` / `balanced` / `max` / `auto` |
| `LCIM_FORECAST_KEEP_ALIVE` | `30s` | Keep the forecast model warm between edits |
| `LCIM_REPORT_PROMOTE_THRESHOLD` | `3` | Threshold for report category suggestions |

Set a variable before launching, for example:

```powershell
$env:LCIM_VLM_THINKING = "0"
.\Mo-ComfyUI.bat
```

## 9. Data, privacy and security

- **Offline editing on the PC:** the initial runtime and model downloads require Internet access. After setup, ComfyUI processes edits on the PC; if VLM (vision-language model) features are enabled, use Ollama with a model already downloaded on the same PC.
- **Phone access:** the phone sends images and requests over Tailscale Serve and receives results from the PC for display. The PC saves results locally; downloading a result to the phone creates a copy there. Restrict access in the tailnet, and do not enable Funnel or forward router ports.
- **PC files:** under `ComfyUI_windows_portable/ComfyUI/` in the default setup, uploads go in `input/`, results in `output/Qwen_Image_2.1/`, and the journal and reports in `custom_nodes/local_mobile_editor/data/`. Records can include prompts and image references. These data directories are not tracked in Git.
- **Browser data:** preferences and job-recovery information live in `localStorage`. Tab state, which can include prompts and uploaded image or result references, lives in `sessionStorage`. The service worker does not cache images, prompts or responses.
- **Remote VLM:** the default endpoint is on the PC. If you enable VLM features and point `LCIM_VLM_BASE_URL` at a different server, images and prompts may be sent to that server.
- See the [security policy](SECURITY.md) to report vulnerabilities privately. Do not attach real user data.

## 10. Repository layout

```text
Echapic Art/
├─ README.md                     Bilingual overview
├─ CHANGELOG.md                  Release history
├─ SECURITY.md                   Security reporting policy
├─ docs/
│  ├─ index.html                 Static landing page for public documentation
│  ├─ SETUP.md                   Detailed setup, connection and troubleshooting
│  ├─ FEATURES.md                Feature and settings reference
│  ├─ UI.md                      Interface tour with screenshots
│  └─ screenshots/               UI images (no personal photos)
├─ custom_nodes/
│  ├─ local_mobile_editor/       /mobile PWA, VLM backend, records, tests
│  └─ local_clipboard/           Clipboard image paste
├─ workflows/                    Official and Local ComfyUI workflows
├─ install-local.ps1             Download ComfyUI + models, verify SHA256
├─ prepare-runtime.ps1           Extract runtime, verify CUDA
├─ Mo-ComfyUI.bat                Start server and open Edge
├─ Start-ComfyUI.bat             Start the server only
├─ Open-ComfyUI-Edge.bat         Open /mobile
├─ watch-comfyui.py              Watchdog that restarts the server
└─ remote-access/                Tailscale Serve scripts (no machine data)
```

## 11. Known limitations

- **No SAM** is installed: tap region is a local colour flood fill, not complex object segmentation.
- **No ControlNet**: structure lock uses latent + low denoise + prompt, not a ControlNet model.
- **No rembg/U2Net**: background replacement is prompt-based.
- **No face-lock/PuLID/InstantID**: identity is preserved through prompt, references and locks.
- **Masks are lost on page reload** (kept in browser memory).
- **Tabs share one GPU**: jobs queue, they do not run in parallel.
- **High resolution or many references** may exhaust VRAM/RAM.
- **Maximum mode** (base 25 steps) can take 10–15 minutes on a 6 GB GPU.
- **Credits are an internal estimate**, not an API cost.
- **Notifications are not server push**: if the OS suspends the page, they arrive when the app is reopened.
- **AI cannot guarantee pixel-identical preservation**; always compare Before/After and review the result.
- Not every GPU, driver, phone and browser has been tested.

## 12. Version 1.0.2

- **Version:** 1.0.2
- **Release date:** 2026-12-06
- **Status:** third public release; adds ZIP download for all results, full-screen source previews, a five-job queue limit, a single-scroll VLM reasoning panel, language-correct image review and visible Shrink/Expand feedback.
- **Tested on:** Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge.
- **Regular bug reports:** open an issue with steps and synthetic examples; share only log excerpts with private details removed. Report vulnerabilities through the [security policy](SECURITY.md).

See [`CHANGELOG.md`](CHANGELOG.md).

---

## Credits and third-party components

Echapic Art is the editor layer around these excellent open projects:

- [ComfyUI](https://github.com/Comfy-Org/ComfyUI) — local inference engine.
- [Qwen Image 2.1](https://github.com/QwenLM/Qwen-Image-2.1) and [Comfy-Org/Qwen-Image-2.1](https://huggingface.co/Comfy-Org/Qwen-Image-2.1) — image editing models.
- [Ollama](https://ollama.com/) — optional local VLM server.
- [Tailscale](https://tailscale.com/) — optional private remote access.

Model weights are **not** included in this repository; they are downloaded from their official sources under their own licenses. ComfyUI and the models keep their original licenses.

The Echapic Art editor code in this repository is released under the [MIT license](LICENSE).

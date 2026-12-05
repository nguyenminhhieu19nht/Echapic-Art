# Changelog / Lịch sử phiên bản

## v1.0.1 — 2026-12-06

### Tiếng Việt

- **Công cụ mặc định là Bàn tay:** mở ảnh ra có thể kéo/phóng trước, không vô tình tô khi chưa chọn cọ.
- **Thanh công cụ nhanh trên khung ảnh:** chỉ xuất hiện sau khi chọn **Cọ** trong Công cụ; đổi qua lại Cọ / Tẩy / Bàn tay bằng một chạm. Thông số chi tiết vẫn nằm trong Công cụ.
- **Hoàn tác / Làm lại / Xóa mask ra ngoài Công cụ:** ba nút nằm phía trên bên phải khung tô, có phím tắt **Ctrl+Z**, **Ctrl+Y** (và **Ctrl+Shift+Z**).
- **Sửa lỗi Co / Giãn vùng tô:** nút không còn bị khóa, phép co/giãn tính đúng theo tỉ lệ ảnh đang hiển thị và có thể hoàn tác.
- **Chế độ chỉnh sửa gọn:** select ba mục thay bằng một biểu tượng **M / D / A**; chạm vào mới mở bảng mô tả chi tiết từng chế độ.
- Làm rõ mô hình quyền riêng tư trong README: xử lý trên PC, dùng ngoại tuyến sau khi cài, điện thoại chỉ gửi yêu cầu đến PC và kết quả lưu cục bộ. Thêm [chính sách bảo mật](SECURITY.md), [giấy phép MIT](LICENSE) và [trang giới thiệu tĩnh](docs/index.html).
- Sửa lỗi chuẩn bị runtime: `prepare-runtime.ps1` dừng sớm và hướng dẫn chạy trình cài đặt nếu thiếu gói ComfyUI Portable.
- Cập nhật tên tiếng Việt của ứng dụng web cài đặt được (PWA): **Echapic Art - Chỉnh sửa ảnh AI**.

### English

- **Hand is now the default tool:** pan/zoom an image first without accidentally painting before picking a brush.
- **Quick toolbar above the canvas:** appears only after **Brush** is chosen in Tools; switch Brush / Eraser / Hand with one tap. Detailed settings stay inside Tools.
- **Undo / Redo / Clear mask moved out of Tools:** three buttons at the top-right of the paint area, with **Ctrl+Z**, **Ctrl+Y** (and **Ctrl+Shift+Z**) shortcuts.
- **Fixed Shrink / Expand mask:** buttons are no longer stuck disabled, the radius follows the displayed image scale, and the result can be undone.
- **Compact editing mode:** the three-item select is now an **M / D / A** badge; tap it to open a panel with a detailed description of each mode.
- Clarified the privacy model in the README: process on the PC, work offline after setup, phone access only sends requests to the PC, and results stay local. Added a [security policy](SECURITY.md), an [MIT license](LICENSE) and a [static landing page](docs/index.html).
- Fixed runtime preparation: `prepare-runtime.ps1` now stops early and points to the installer if the ComfyUI Portable archive is missing.
- Updated the Vietnamese name of the installable web app (PWA) to **Echapic Art - Chỉnh sửa ảnh AI**.

## 1.0.0 — 2026-12-04 (12/4/2026)

Bản public đầu tiên của **Echapic Art** (Edit + Change + Picture + Art).

### Sản phẩm

- Giao diện PWA `/mobile` (alias `/editor`) chạy trên ComfyUI local, tối ưu cho điện thoại và máy tính.
- Ba chế độ: **Thủ công / Manual**, **Trực tiếp / Direct**, **Tự động / Automatic**.
- Hai cách xử lý: **Xử lý theo lượt / Separate edits** và **Ghép ảnh / Combine images**.
- Tab đa phiên, đổi tên tab, khôi phục job qua `/history`.
- Song ngữ Việt/Anh, 28 theme sáng/tối, nhập theme JSON.
- 19 mục hướng dẫn có tìm kiếm, 25 tips, nút `i` giải thích từng tính năng.

### Chỉnh sửa ảnh

- Mask: cọ, tẩy, chạm vùng, bàn tay, hoàn tác, xóa mask, cỡ cọ, bù con trỏ, bám biên, co/giãn, bảo vệ vùng tô.
- Zoom/pan mask, nhấn đúp reset, mask làm mềm viền.
- Denoise 20–100%, mức nhanh, khóa cấu trúc, giữ chủ thể, để VLM chọn mức.
- Outpainting: tự động, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3.
- Thay nền theo prompt.
- Nhóm ảnh tham chiếu với positive/negative prompt riêng.
- Tốc độ: Turbo 8 bước, Turbo 12 bước (mặc định), Base 25 bước.
- Xuất PNG/JPG/WebP, so sánh Trước/Sau.

### VLM và chất lượng

- VLM 3 vai analyst → planner → critic, xem suy luận từng vai.
- Dự đoán kết quả trước khi chạy, tự cập nhật sau 1,6 giây.
- Cổng duyệt trước khi vẽ.
- Đánh giá ảnh sau khi vẽ (anatomy/fidelity/artifact).
- Báo cáo lỗi 15 nhóm + trạng thái xử lý.
- Nhật ký chạy cục bộ có giới hạn dung lượng.

### Hạ tầng và an toàn

- ComfyUI 0.45.0 Portable NVIDIA CUDA 12.6, Python nhúng.
- Script tải model, kiểm tra kích thước/SHA256, giải nén runtime, kiểm tra CUDA.
- Watchdog tự khởi động lại server; launcher một nút mở Edge.
- Tailscale Serve hướng dẫn kết nối điện thoại, không mở cổng Internet, không Funnel.
- Repo công khai không chứa model, runtime, ảnh cá nhân, log máy, lịch sử chỉnh sửa hay dữ liệu tài khoản.
- Test UI tự động (CDP) cho 1280/393/320 px; test GPU mask tùy chọn.

### Đã kiểm thử

- Windows 11, Intel i5-12450H, RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0, Edge.
- `test-ui.cjs` PASS; `test-editor.cjs` PASS 1280/393/320.
- `test-gpu-mask.cjs` PASS trên GPU thật (256×256).

### Ghi chú

- Chưa có SAM, ControlNet, rembg hoặc face-lock; các tính năng tương ứng dùng heuristic/prompt.
- Mask mất khi tải lại trang.
- Credit chỉ là ước tính nội bộ.
- Chưa có file license cho phần code editor; thêm trước khi phân phối lại.

---

## English summary — 1.0.0

First public release of **Echapic Art**, a local AI photo editor built on ComfyUI and Qwen Image 2.1.

Highlights: Manual/Direct/Automatic modes, separate or combined edits, mask and outpainting tools, structure/identity locks, VLM analyst/planner/critic, result forecast, approval gate, post-render review, 15-category issue reports, local run journal, 28 themes, 19 guide entries, 25 tips, Vietnamese/English UI, PNG/JPG/WebP export, PWA install and optional private Tailscale access.

Tested on Windows 11 with an RTX 3050 Laptop 6 GB, 16 GB RAM, ComfyUI 0.45.0 and Edge. No model weights, runtime, personal images, machine logs or edit history are included in the repository.

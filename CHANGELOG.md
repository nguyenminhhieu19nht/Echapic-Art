# Changelog / Lịch sử phiên bản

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

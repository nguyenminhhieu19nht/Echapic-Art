# Tour giao diện / Interface tour

Ảnh chụp từ **Echapic Art v1.0.2** trên server local, dùng theme **Material bản tối**. Các ảnh chỉ dùng fixture/ảnh công khai, không chứa ảnh cá nhân.

---

## 1. Màn hình chính

### Máy tính / Desktop

![Desktop](screenshots/main-desktop.png)

- **Header**: tên app, trạng thái máy chủ + VRAM, nút mở ComfyUI gốc, Cài đặt.
- **Tab**: mỗi tab là một phiên chỉnh sửa độc lập.
- **Bước 01 — Ảnh gốc**: thêm ảnh, dán clipboard, sắp xếp.
- **Bước 02 — Vùng chỉnh sửa**: bốn nút Công cụ / Mức độ / Khung hình / Nền.
- **Bước 03 — Yêu cầu chỉnh sửa**: dự đoán kết quả, prompt, tùy chọn nâng cao, nhóm ảnh phụ.
- **Bước 04 — Kết quả**: Trước/Sau, đánh giá, báo cáo, tải ảnh.

### Điện thoại / Mobile

![Mobile](screenshots/main-mobile.png)

Trên điện thoại, các thẻ xếp dọc, nút chạm lớn hơn, thanh chạy cố định ở đáy và bộ chọn chế độ thu gọn. Giao diện không có cuộn ngang ở 320 px.

### Giao diện tối / Dark theme

![Dark](screenshots/main-dark.png)

28 theme đều có bản sáng và tối. Theme chỉ đổi màu giao diện, không đổi màu ảnh đang chỉnh.

---

## 2. Vùng chỉnh sửa

### Công cụ tô vùng

![Mask tools](screenshots/mask-tools.png)

Bốn nhóm công cụ trong sheet: **Cọ**, **Tẩy**, **Chạm vùng**, **Bàn tay** (mặc định); kèm cỡ cọ, bù con trỏ, bám biên, co/giãn và bảo vệ vùng tô. Sau khi chọn **Cọ**, một hàng biểu tượng **Cọ / Tẩy / Bàn tay** xuất hiện ngay trên khung ảnh để đổi nhanh. **Hoàn tác**, **Làm lại** và **Xóa mask** nằm phía trên bên phải khung ảnh, ngoài sheet Công cụ.

### Vẽ mask thực tế

![Mask paint](screenshots/mask-paint.png)

Mask hiển thị trên ảnh gốc; có thể zoom, pan và tô lại. Vùng đỏ là vùng được phép sửa (hoặc vùng bảo vệ nếu bật Protect).

### Mức độ biến đổi

![Strength](screenshots/strength.png)

Denoise, mức nhanh, khóa cấu trúc, giữ chủ thể, để VLM chọn mức.

---

## 3. Cài đặt

![Settings](screenshots/settings.png)

Bảy nhóm: Chung, Tạo ảnh, VLM, Vùng chọn, Hướng dẫn, Chạy ngầm, Dữ liệu. Cài đặt chỉ lưu trên trình duyệt hiện tại.

![Create settings](screenshots/settings-create.png)

Độ phân giải mặc định, tốc độ vẽ, định dạng xuất, chất lượng JPG/WebP, hiện credit ước tính.

---

## 4. Theme và hướng dẫn

![Themes](screenshots/themes.png)

Kho theme có tìm kiếm, chấm màu, dấu ✓, nhập JSON và sao chép theme hiện tại. App không tự tải theme từ Internet.

![Guide](screenshots/guide.png)

19 mục hướng dẫn có tìm kiếm; mỗi mục mở cùng khung giải thích như nút `i`.

---

## 5. Kết quả

![Before and after](screenshots/before-after.png)

So sánh **Trước / Sau** (ảnh minh họa từ workflow Qwen chính thức). Kết quả có thể tải PNG/JPG/WebP, đánh giá chất lượng và báo cáo lỗi.

---

## 6. Luồng sử dụng gợi ý

1. Thêm ảnh.
2. Chọn **Xử lý theo lượt** hoặc **Ghép ảnh**.
3. Tô mask (nếu cần) và chọn mức độ.
4. Viết prompt: đổi gì, giữ gì, phong cách.
5. Đọc **Dự đoán kết quả**.
6. (Tùy chọn) bật **Dừng để duyệt** và sửa prompt cuối.
7. Chạy, theo dõi tiến độ/VRAM.
8. So sánh Trước/Sau, đánh giá, tải ảnh.

---

## English captions

- **main-desktop.png** — desktop layout with tabs, source images, region tools, prompt and results.
- **main-mobile.png** — mobile-first layout with large touch targets and a fixed run bar.
- **main-dark.png** — dark theme; all 28 themes have light and dark variants.
- **mask-tools.png** — brush, eraser, tap region, hand, undo, cursor offset, edge snapping and protect mode.
- **mask-paint.png** — painting a mask over the source image with zoom/pan.
- **strength.png** — denoise, quick presets, structure lock, identity lock and VLM strength.
- **settings.png** — seven settings groups.
- **settings-create.png** — default resolution, speed, export format and quality.
- **themes.png** — 28 themes with search and JSON import.
- **guide.png** — 19 searchable guide entries.
- **before-after.png** — Before/After comparison. The example uses the official Qwen workflow sample.

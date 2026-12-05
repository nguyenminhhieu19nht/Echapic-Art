# Tính năng và cài đặt / Features and settings

Tài liệu tham chiếu cho **Echapic Art v1.0.2**. Giao diện có hai ngôn ngữ Việt/Anh; tên trong ngoặc là nhãn tiếng Anh.

---

## 1. Ba chế độ chỉnh sửa (Edit modes)

| Chế độ | Nhãn | Hành vi | Khi nào dùng |
|---|---|---|---|
| `manual` | **Thủ công / Manual** | Đầy đủ mask, outpaint, nền, VLM, dự đoán, duyệt, nhóm ảnh phụ | Cần kiểm soát cao, ảnh phức tạp |
| `direct` | **Trực tiếp / Direct** | Bỏ VLM, dự đoán, duyệt; gửi ảnh + prompt + thông số | Đã biết rõ prompt, cần chạy nhanh |
| `auto` | **Tự động / Automatic** | VLM chọn denoise, resolution, speed, khóa, preset; hiện lý do | Muốn AI đề xuất thiết lập |

Chế độ được chọn ở đầu form và có thể đặt mặc định cho tab mới trong **Cài đặt → Tạo ảnh**.

---

## 2. Hai cách xử lý (Processing layouts)

### Xử lý theo lượt / Separate edits

- Mỗi ảnh gốc là một job riêng.
- Dùng chung prompt, resolution, speed, seed trong một batch.
- Tối đa 3 job xếp hàng; kết quả hiện ngay khi từng ảnh xong.
- Phù hợp khi cần áp cùng một thay đổi cho nhiều ảnh.

### Ghép ảnh / Combine images

- Nhiều ảnh và nhóm ảnh tham chiếu trong **một** job.
- Ảnh đầu tiên quyết định tỷ lệ kết quả.
- Mask/outpaint chỉ chạy ở chế độ này; nếu đang ở Xử lý theo lượt, app tự chuyển.
- Phù hợp khi cần ghép, thay chất liệu, phối cảnh hoặc dùng ảnh tham chiếu.

---

## 3. Ảnh gốc và ảnh tham chiếu

| Tính năng | Mô tả |
|---|---|
| Thêm ảnh | Chọn một hoặc nhiều ảnh; ảnh đầu tiên là ảnh chính |
| Dán ảnh | Dán ảnh từ clipboard; trên Android có vùng chạm giữ → Dán nếu trình duyệt chặn |
| Sắp xếp | Mũi tên lên/xuống đổi thứ tự; ảnh đầu quyết định tỷ lệ |
| Xóa | Nút × trên từng ảnh |
| Nhóm ảnh phụ | Thêm nhóm ảnh tham chiếu với positive/negative prompt riêng |
| Giới hạn | Qwen Image 2.1 có 16 đầu vào ảnh; vượt 16 ảnh được gom thành contact sheet, giảm chi tiết nhỏ |

Mẹo: ảnh tham chiếu nên cùng loại (màu, chất liệu, bố cục) và có prompt phụ mô tả rõ vai trò của nó.

---

## 4. Vùng chỉnh sửa / Region and mask

### 4.1 Công cụ / Tools

| Công cụ | Chức năng |
|---|---|
| Cọ / Brush | Tô vùng muốn sửa |
| Tẩy / Erase | Xóa nét đã tô |
| Chạm vùng / Tap region | Lan vùng màu tương tự quanh điểm chạm (flood-fill; chưa phải SAM) |
| Bàn tay / Hand | Công cụ mặc định: kéo ảnh khi đang zoom |
| Hoàn tác / Undo | Lùi nét tô (nút ngoài Công cụ, Ctrl+Z) |
| Làm lại / Redo | Trả lại nét vừa hoàn tác (Ctrl+Y / Ctrl+Shift+Z) |
| Xóa mask / Clear | Xóa toàn bộ mask (nút ngoài Công cụ) |
| Cỡ cọ / Brush size | 6–160 px, có thanh kéo và ô nhập |
| Bù con trỏ / Offset cursor | Vẽ lệch lên trên ngón tay 0–80 px |
| Bám biên / Magnetic brush | Hút nét về biên màu/vật thể gần nhất |
| Co / giãn vùng tô | Shrink / Expand mask 2 px mỗi lần |
| Bảo vệ vùng tô / Protect | Đảo nghĩa mask: chỉ sửa ngoài vùng đã tô |

### 4.2 Zoom và pan

- Chụm hai ngón hoặc nút `+ / −`.
- Công cụ **Bàn tay** để kéo ảnh.
- `⤢` hoặc nhấn đúp để trả về 100%.
- Toạ độ vẽ được map theo ảnh đã scale, nên nét vẫn khớp.

### 4.3 Mask được xử lý thế nào?

- Client chuẩn bị ảnh và mask đúng kích thước latent.
- Mask được làm mềm viền (blur ~3 px) trước khi gửi.
- Graph gửi đi thêm `LoadImageMask`, `VAEEncode`, `SetLatentNoiseMask` và `KSampler`; workflow gốc không bị sửa.
- Mask lưu trong bộ nhớ trình duyệt và **mất khi tải lại trang**.

---

## 5. Mức độ biến đổi / Change strength

| Mục | Mô tả |
|---|---|
| Denoise | 20–100%; thấp giữ cấu trúc, cao vẽ lại nhiều |
| Mức nhanh | 35% / 55% / 75% / 100% |
| Khóa cấu trúc / Lock structure | Giữ dáng, bố cục, silhouette; chỉ đổi bề mặt |
| Giữ chủ thể / Keep identity | Ưu tiên mặt, nhãn chai, logo |
| Để VLM chọn / Let VLM choose | Dùng mức do VLM đề xuất |
| Cảnh báo | Không mask + denoise < 50% sẽ cảnh báo vì ảnh dễ gần như không đổi |
| Sàn | Có mask/outpaint: tối thiểu 20%; không mask: 35% |

Khuyến nghị:

- Xóa vật thể nhỏ: mask + denoise 75–100%.
- Đổi màu/ánh sáng nhẹ: 35–55% + khóa cấu trúc.
- Đổi chất liệu/quần áo: 55–75% + giữ chủ thể.
- Ảnh có mặt/chữ/logo: bật khóa chủ thể, mô tả rõ cần giữ.

---

## 6. Khung hình / Framing

- **Mở rộng khung / Extend canvas**: tạo viền mới và để AI vẽ tiếp.
- Tỷ lệ: Tự động, 16:9, 9:16, 1:1, 4:3, 3:4, 3:2, 2:3.
- Ảnh gốc giữ nguyên; chỉ phần viền mới được mask.
- Thay đổi tỷ lệ lớn làm ảnh gốc nhỏ đi vì ngân sách pixel giữ theo `resolution²`.

---

## 7. Nền / Background

- Bật **Tách và thay nền / Replace background**.
- Nhập bối cảnh mới, ví dụ: `bãi biển lúc hoàng hôn, ánh sáng ấm`.
- Chưa dùng rembg/U2Net; việc tách nền dựa trên prompt, giữ chủ thể và khóa chủ thể.
- Nên mô tả hướng sáng, nhiệt độ màu và bóng đổ để kết quả khớp.

---

## 8. VLM

### 8.1 Ba vai

| Vai | Nhiệm vụ |
|---|---|
| Analyst | Đọc ảnh, xác định mục tiêu, thuộc tính, chi tiết cần giữ, điểm mơ hồ, rủi ro |
| Planner | Viết kế hoạch chỉnh sửa và prompt ngắn |
| Critic | Loại bỏ thay đổi quá đà, ảo giác, lỗi giải phẫu/ánh sáng |

### 8.2 Tính năng VLM

| Tính năng | Mô tả |
|---|---|
| Xem suy luận / View reasoning | Đọc từng vai, prompt cuối, model, thời gian |
| Dự đoán kết quả / Result forecast | Mô tả kết quả khả thi, thay đổi, rủi ro, độ tin cậy; tự cập nhật sau 1,6 giây |
| Dừng để duyệt / Stop to approve | Xem kế hoạch, sửa prompt cuối rồi mới chạy Qwen |
| Đánh giá ảnh / Review | 3 vai anatomy/fidelity/artifact trả verdict, điểm, lỗi |
| Dịch tiếng Việt | Tự dịch yêu cầu tiếng Việt sang tiếng Anh trước khi phân tích |
| Preset phản biện | Cân bằng, giải phẫu & vật lý, ánh sáng điện ảnh, bám prompt, xóa sạch viền |
| 2D lineart | Thêm lineart tham chiếu cho ảnh anime/2D để giữ nét |

### 8.3 Khi VLM không chạy

- Kiểm tra Ollama và endpoint.
- Editor ghi một cảnh báo và chạy bằng prompt gốc.
- Tắt hẳn bằng `LCIM_VLM_ENABLED=0`.

---

## 9. Tốc độ, độ phân giải, xuất ảnh

| Mục | Giá trị |
|---|---|
| Độ phân giải | 32–4096 (ô nhập), thanh kéo 256–1536; mặc định 768 |
| Nhanh / Fast | Turbo 8 bước |
| Cân bằng / Balanced | Turbo 12 bước (mặc định) |
| Tối đa / Maximum | Base 25 bước; cần model base; chậm hơn ~3× |
| Xuất | PNG, JPG, WebP |
| Chất lượng | 60–100% cho JPG/WebP |
| So sánh | Trước / Sau |
| Credit | Ước tính nội bộ theo resolution, mask, outpaint, speed, VLM |

Độ phân giải là **ngân sách pixel**, không phải chiều dài cạnh. Tỷ lệ ảnh được giữ và làm tròn bội 32. Giá trị 0 chỉ dùng trong graph chuẩn bị đặc biệt; người dùng không cần chọn 0.

---

## 10. Cài đặt / Settings

### 10.1 Chung / General

- Ngôn ngữ Việt/Anh.
- Sáng/Tối.
- **Kho theme**: 28 bảng màu, tìm kiếm, chấm màu, dấu ✓.
- **Nhập theme JSON**: 6 màu cho bản sáng và tối; **Sao chép theme hiện tại**.
- **Ảnh đại diện app**: đổi biểu tượng header/tab/icon nếu trình duyệt cho phép.
- **Nhớ lựa chọn thường dùng**: áp dụng cho tab mới khi 3 lần gần nhất trùng nhau.
- **Tips**: bật/tắt dải tips; mở kho 25 tips.

Theme JSON mẫu:

```json
{
  "name": "My theme",
  "light": {"bg":"#ffffff","surface":"#ffffff","text":"#111111","muted":"#666666","border":"#dddddd","primary":"#087b70"},
  "dark":  {"bg":"#101719","surface":"#192325","text":"#e5eeee","muted":"#b4c6c5","border":"#39494a","primary":"#80d4c3"}
}
```

### 10.2 Tạo ảnh / Create

- Độ phân giải mặc định cho tab mới.
- Tốc độ vẽ mặc định.
- Định dạng xuất mặc định.
- Chất lượng JPG/WebP.
- Hiện credit ước tính.

### 10.3 VLM

- Dùng VLM trước khi vẽ.
- Mặc định bật 3 vai.
- Tranh luận nhiều vai (analyst → planner → critic).
- Tự dịch tiếng Việt.
- Dự đoán trước khi chạy.
- Preset phản biện.
- Dừng để duyệt.
- Rung khi sẵn sàng.
- Thẻ tranh luận gọn.
- Tự đánh giá ảnh đã vẽ (mặc định tắt).

### 10.4 Vùng chọn / Region

- Hiện mục vùng chọn.
- Hiện mở rộng khung.
- Cỡ cọ mặc định.
- Bù con trỏ + khoảng bù.
- Cọ bám mép mặc định.
- Độ nhạy chạm chọn.
- Tỷ lệ mở rộng mặc định.
- Denoise mặc định.
- Nút co/giãn vùng tô.

### 10.5 Hướng dẫn / Guide

- Tìm kiếm 19 mục: ảnh gốc, prompt, resolution, speed, mask, brush, offset, denoise, locks, outpaint, background, VLM, forecast, approval, result, export, server, theme, tips.
- Mỗi mục mở cùng khung giải thích như nút `i`.

### 10.6 Chạy ngầm / Background

- Nhớ job đang chạy; khôi phục qua `/history` khi mở lại.
- Thông báo khi xong kèm ảnh thu nhỏ.
- Xin quyền thông báo.

Đây không phải push server: nếu OS treo trang hoàn toàn, thông báo chỉ đến khi mở lại.

### 10.7 Dữ liệu / Data

- Trạng thái server, VRAM, số job đang chờ.
- Xóa các tab đã lưu.
- Đặt lại cài đặt.

---

## 11. Phím tắt và tương tác

| Thao tác | Kết quả |
|---|---|
| Ctrl+V trên canvas | Dán ảnh từ clipboard (máy tính) |
| Giữ tab 550 ms hoặc nhấp đúp | Đổi tên tab |
| Nhấn đúp khi công cụ Bàn tay | Trả zoom về 100% |
| `+ / −` | Zoom mask |
| `⤢` | Reset khung nhìn |
| Nút **Dừng** | Gửi `/interrupt` |
| Nút **Máy chủ** | Kiểm tra lại trạng thái/VRAM |

---

## 12. Nhật ký, báo cáo, đánh giá

- **Journal**: `custom_nodes/local_mobile_editor/data/run-journal.jsonl`, tối đa 4 MB / 800 bản ghi.
- **Reports**: `custom_nodes/local_mobile_editor/data/reports.jsonl`, tối đa 1,5 MB / 400 bản ghi.
- Dữ liệu ghi atomic, có header, tự bỏ bản cũ.
- Không gửi cloud, không tự huấn luyện, không tự sửa prompt/model.
- Báo cáo lỗi có 15 nhóm: thừa tay chân, cơ thể biến dạng, quần áo xuyên cơ thể, sai kiểu trang phục, đổi mặt, lỗi bàn tay, sai tư thế, nền đổi ngoài ý muốn, bỏ qua yêu cầu, mờ/mất chi tiết, lộ viền ghép, sai màu, ánh sáng không nhất quán, lỗi chữ/logo, khác.

---

## 13. Giới hạn và lưu ý

- Chưa có SAM/ControlNet/rembg/face-lock; các tính năng tương ứng là heuristic/prompt.
- Mask mất khi reload.
- Nhiều tab xếp hàng trên một GPU.
- Ảnh lớn/nhiều tham chiếu có thể OOM.
- Chế độ Tối đa rất chậm trên GPU 6 GB.
- Credit không phải chi phí thật.
- Thông báo không phải push.
- AI không đảm bảo giữ nguyên pixel.
- Kết quả phụ thuộc model, driver, GPU và prompt.

---

## English summary

- Three modes: Manual, Direct, Automatic.
- Two layouts: separate edits per image, or combine multiple images in one job.
- Mask tools: brush, eraser, tap region, hand (default), undo/redo outside Tools, clear, cursor offset, magnetic edge, shrink/expand, protect area.
- Strength: denoise 20–100%, structure lock, identity lock, VLM-chosen strength.
- Framing: outpainting to auto/16:9/9:16/1:1/4:3/3:4/3:2/2:3.
- Background: prompt-based replacement.
- VLM: analyst → planner → critic, reasoning view, result forecast, approval gate, post-render review.
- Settings: General, Create, VLM, Region, Guide, Background, Data.
- 28 themes, 19 guide entries, 25 tips, Vietnamese/English.
- Export PNG/JPG/WebP; Before/After; local run journal and 15-category issue reports.
- Limitations: no SAM, ControlNet, rembg or face-lock models; masks are lost on reload; one GPU queue; AI results are not pixel-guaranteed.

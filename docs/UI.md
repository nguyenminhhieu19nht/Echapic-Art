# Interface tour

Screenshots from **Echapic Art v1.0.3**, English UI, local server, Material Dark theme unless noted. All images use the public fixture, never personal photos.

[English](#english) · [Tiếng Việt](#tiếng-việt) · [中文](#中文)

---

## English

### Main screen

#### Desktop

![Desktop](screenshots/main-desktop.png)

- **Header**: app name, server/VRAM chip, native ComfyUI link, Settings.
- **Tabs**: each tab is an independent edit session.
- **Step 01 — Source images**: add images, paste from clipboard, reorder.
- **Step 02 — Region and framing**: four compact buttons open sheets: Tools, Strength, Framing, Background.
- **Step 03 — Edit request**: forecast card, positive/negative prompt, advanced options, reference groups.
- **Step 04 — Results**: Before/After/split, review, report, download.

#### Mobile

![Mobile](screenshots/main-mobile.png)

Cards stack vertically, touch targets are at least 44 px, the run bar is fixed and the mode badge is compact. No horizontal scroll at 320 px.

#### Dark theme

![Dark](screenshots/main-dark.png)

All 28 themes have a light and a dark palette. A theme changes only interface colours, never the image.

### Editing mode and tools

![Editing mode](screenshots/edit-mode.png)

The `M / D / A / T` badge opens the four modes: Manual, Direct, Automatic and Text-to-Image. T hides the source/mask cards and shows the ratio inline.

![Mask tools](screenshots/mask-tools.png)

Tools sheet: Brush, Eraser, Tap region, Object (SAM), Hand, brush size, magnetic edge, shrink/expand, cursor offset, protect area.

![Mask paint](screenshots/mask-paint.png)

Painted mask over the fixture. The Shrink/Expand buttons report coverage and pulse so you can see the change.

![Strength](screenshots/strength.png)

Denoise with slider and number, quick presets, structure/identity locks, colour fidelity and ControlNet strength.

### Settings

![Settings](screenshots/settings.png)

Seven groups: General, Create, VLM, Region, Guide, Background, Data.

![Create settings](screenshots/settings-create.png)

Default resolution, speed, export format and quality.

![App background](screenshots/app-background.png)

App background: image or GIF with opacity, blur, readability overlay, fit, X/Y offset, zoom/crop, position and scroll; Reset adjustments keeps the file. Stored in IndexedDB, never uploaded.

### Themes and guide

![Themes](screenshots/themes.png)

28 light/dark palettes, search, colour dots and JSON import. The app never downloads a theme by itself.

![Guide](screenshots/guide.png)

Searchable guide. Every feature also has an `i` button that opens the same explanation sheet.

### Results

![Before and after](screenshots/before-after.png)

Before/After, the split slider, quality review, issue report and download.

---

## Tiếng Việt

### Màn hình chính

#### Máy tính

![Desktop](screenshots/main-desktop.png)

- **Header**: tên app, máy chủ/VRAM, link ComfyUI gốc, Cài đặt.
- **Tab**: mỗi tab là một phiên chỉnh sửa độc lập.
- **Bước 01 — Ảnh gốc**: thêm ảnh, dán clipboard, sắp xếp.
- **Bước 02 — Vùng chỉnh sửa**: bốn nút mở sheet Công cụ, Mức độ, Khung hình, Nền.
- **Bước 03 — Yêu cầu chỉnh sửa**: dự đoán, prompt, tùy chọn nâng cao, nhóm tham chiếu.
- **Bước 04 — Kết quả**: Trước/Sau/chia đôi, đánh giá, báo cáo, tải về.

#### Điện thoại

![Mobile](screenshots/main-mobile.png)

Thẻ xếp dọc, nút chạm ≥ 44 px, thanh chạy cố định, huy hiệu chế độ gọn. Không cuộn ngang ở 320 px.

#### Giao diện tối

![Dark](screenshots/main-dark.png)

28 theme đều có bản sáng và tối. Theme chỉ đổi màu giao diện, không đổi ảnh.

### Chế độ chỉnh sửa và công cụ

![Editing mode](screenshots/edit-mode.png)

Huy hiệu `M / D / A / T` mở bốn chế độ: Thủ công, Trực tiếp, Tự động, Tạo từ văn bản. Chế độ T hiện tỷ lệ và prompt ngay trong form, không mở dialog riêng.

![Mask tools](screenshots/mask-tools.png)

Sheet Công cụ: Cọ, Tẩy, Chạm vùng, Vật thể (SAM), Bàn tay, cỡ cọ, bám biên, co/giãn, bù con trỏ, bảo vệ vùng tô.

![Mask paint](screenshots/mask-paint.png)

Mask tô trên fixture. Nút Co/Giãn hiện phần trăm và pulse để thấy thay đổi.

![Strength](screenshots/strength.png)

Denoise có thanh kéo và ô số, preset nhanh, khóa cấu trúc/chủ thể, giữ màu và mức ControlNet.

### Cài đặt

![Settings](screenshots/settings.png)

Bảy nhóm: Chung, Tạo ảnh, VLM, Vùng chọn, Hướng dẫn, Chạy ngầm, Dữ liệu.

![Create settings](screenshots/settings-create.png)

Độ phân giải, tốc độ, định dạng và chất lượng xuất.

![App background](screenshots/app-background.png)

Hình nền ứng dụng: ảnh hoặc GIF, độ mờ, làm mờ, lớp phủ, cách khớp, vị trí, cuộn. Lưu IndexedDB, không upload.

### Theme và hướng dẫn

![Themes](screenshots/themes.png)

28 bảng màu sáng/tối, tìm kiếm, chấm màu, nhập JSON. App không tự tải theme.

![Guide](screenshots/guide.png)

Hướng dẫn có tìm kiếm. Mỗi tính năng có nút `i` mở cùng khung giải thích.

### Kết quả

![Before and after](screenshots/before-after.png)

Trước/Sau, thanh chia đôi, đánh giá chất lượng, báo cáo lỗi và tải về.

---

## 中文

### 主界面

#### 桌面

![Desktop](screenshots/main-desktop.png)

- **顶部**：应用名、服务器/显存、原生 ComfyUI 链接、设置。
- **标签**：每个标签是独立编辑会话。
- **步骤 01 — 原图**：添加图片、剪贴板粘贴、排序。
- **步骤 02 — 区域与构图**：四个按钮打开工具、强度、构图、背景面板。
- **步骤 03 — 编辑请求**：预测卡片、正/负提示词、高级选项、参考组。
- **步骤 04 — 结果**：前后/分割、评估、报告、下载。

#### 手机

![Mobile](screenshots/main-mobile.png)

卡片纵向排列，触控目标 ≥ 44 px，运行栏固定，模式徽标紧凑。320 px 下无横向滚动。

#### 深色主题

![Dark](screenshots/main-dark.png)

28 套主题都有明/暗配色。主题只改变界面颜色，不改变图片。

### 编辑模式与工具

![Editing mode](screenshots/edit-mode.png)

`M / D / A / T` 徽标打开四种模式：手动、直接、自动、文字生成。`T` 直接在表单中显示比例与提示词，不打开单独对话框。

![Mask tools](screenshots/mask-tools.png)

工具面板：画笔、橡皮、点选区域、对象（SAM）、抓手、画笔大小、吸附边缘、收缩/扩张、光标偏移、保护涂抹区。

![Mask paint](screenshots/mask-paint.png)

在测试图上涂抹遮罩。收缩/扩张会显示覆盖率并脉冲提示。

![Strength](screenshots/strength.png)

Denoise 滑杆与数字输入、快捷预设、结构/主体锁定、颜色保真与 ControlNet 强度。

### 设置

![Settings](screenshots/settings.png)

七个分组：通用、生成、VLM、区域、指南、后台、数据。

![Create settings](screenshots/settings-create.png)

默认分辨率、速度、导出格式与质量。

![App background](screenshots/app-background.png)

应用背景：图片或 GIF，可调透明度、模糊、可读性遮罩、适配、位置、滚动。存入 IndexedDB，从不上传。

### 主题与指南

![Themes](screenshots/themes.png)

28 套明/暗配色、搜索、颜色圆点与 JSON 导入。应用不会自行下载主题。

![Guide](screenshots/guide.png)

可搜索指南。每个功能还有 `i` 按钮打开同一说明面板。

### 结果

![Before and after](screenshots/before-after.png)

前后对比、分割滑杆、质量评估、问题报告与下载。

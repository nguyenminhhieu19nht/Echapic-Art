# Security policy / Chính sách bảo mật

## Report a vulnerability privately

For a security issue in Echapic Art, use the repository's **Security → Advisories → Report a vulnerability** option if available. If it is not available, ask the maintainers for a private reporting channel in a public issue without describing the vulnerability. Do not post vulnerability details publicly before coordinating with the maintainers.

Include the release or commit, affected component, expected and observed behavior, and potential impact. If needed, use a minimal example with synthetic data on an instance you own. Do not include photos, prompts, full logs, account details, API keys, private device names or tailnet URLs. For issues specific to an upstream dependency, use that project's security reporting channel.

Report against the latest published Echapic Art release where possible. This policy does not promise security updates for older releases or a fixed response time.

## Keep the editor private

- Keep ComfyUI bound to `127.0.0.1`. Do not expose the runtime through router port forwarding, a public proxy or Tailscale Funnel.
- If you need phone access, use Tailscale **Serve** and restrict the service to trusted users and devices with your tailnet access rules. Anyone granted access to the ComfyUI service may be able to read inputs, results and records or submit jobs.
- Keep the optional vision-language model (VLM) endpoint on the PC if you want images and prompts to stay local to the editing setup. A remote VLM endpoint can receive them when VLM features are enabled.
- See [setup and troubleshooting](docs/SETUP.md) and the [README](README.md) for details.

## Báo cáo lỗ hổng qua kênh riêng

Nếu phát hiện lỗ hổng trong Echapic Art, dùng **Security → Advisories → Report a vulnerability** của kho mã nếu có. Nếu không có nút này, hãy mở issue chỉ để xin kênh liên hệ riêng, không mô tả lỗ hổng trong issue. Chỉ công bố chi tiết sau khi đã trao đổi với người bảo trì.

Cho biết bản phát hành hoặc commit, thành phần bị ảnh hưởng, hành vi dự kiến, hành vi quan sát được và tác động. Nếu cần ví dụ, dùng dữ liệu giả lập trên bản cài đặt do bạn quản lý. Không gửi ảnh, yêu cầu chỉnh sửa, nhật ký đầy đủ, thông tin tài khoản, khóa API, tên thiết bị riêng hoặc địa chỉ tailnet. Nếu vấn đề thuộc về thành phần phụ thuộc, hãy báo qua kênh bảo mật của dự án đó.

Nếu có thể, hãy kiểm tra trên bản Echapic Art mới nhất đã phát hành. Chính sách này không cam kết cập nhật bảo mật cho bản cũ hoặc thời hạn phản hồi cố định.

## Giữ trình chỉnh sửa ở chế độ riêng tư

- Giữ ComfyUI trên `127.0.0.1`. Không mở cổng router, không dùng proxy công khai hoặc Tailscale Funnel cho ứng dụng.
- Nếu cần truy cập từ điện thoại, dùng Tailscale **Serve** và giới hạn người dùng, thiết bị đáng tin cậy bằng quy tắc truy cập tailnet. Người được cấp quyền truy cập ComfyUI có thể đọc ảnh đầu vào, kết quả, nhật ký hoặc gửi tác vụ.
- Nếu muốn ảnh và yêu cầu chỉnh sửa không được gửi đến máy chủ khác, hãy giữ điểm cuối của mô hình ngôn ngữ thị giác (VLM) trên PC. Khi bật chức năng VLM, điểm cuối từ xa có thể nhận các dữ liệu này.
- Xem [hướng dẫn cài đặt và xử lý lỗi](docs/SETUP.md) và [README](README.md) để biết thêm chi tiết.

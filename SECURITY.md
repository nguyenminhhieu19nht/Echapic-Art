# Security policy / Chính sách bảo mật / 安全策略

> [!IMPORTANT]
> **Project status — paused indefinitely at v1.0.7.** / **Dự án tạm ngưng vô thời hạn** / **项目无限期暂停**
>
> **English** — Echapic Art is no longer actively maintained. **No new security patches or advisories will be issued.** The source remains open under the MIT License, so you may review, patch and fork it yourself. Use it at your own risk.
> **Tiếng Việt** — Echapic Art không còn được bảo trì tích cực. **Sẽ không có bản vá hay thông báo bảo mật mới.** Mã nguồn vẫn mở dưới giấy phép MIT để bạn tự xem xét, vá lỗi và fork. Tự chịu rủi ro khi sử dụng.
> **中文** — Echapic Art 已不再积极维护，**不会发布新的安全补丁或公告**。源代码仍以 MIT 许可证公开，你可自行审查、修补并 fork。使用风险自负。

## Report a vulnerability privately

For a security issue in Echapic Art, use the repository's **Security → Advisories → Report a vulnerability** option if available. If it is not available, ask the maintainers for a private reporting channel in a public issue without describing the vulnerability. Do not post vulnerability details publicly before coordinating with the maintainers.

Include the release or commit, affected component, expected and observed behavior, and potential impact. If needed, use a minimal example with synthetic data on an instance you own. Do not include photos, prompts, full logs, account details, API keys, private device names or tailnet URLs. For issues specific to an upstream dependency, use that project's security reporting channel.

Report against the latest published Echapic Art release where possible (currently `v1.0.7`). This policy does not promise security updates for older releases or a fixed response time.

## Web reference harvester (v1.0.7)

The **Learn from the Internet** task is **off by default** (`LCIM_WEB_SEARCH=0`) and lives entirely outside the image-editing flow.

- It is available only after the user enables it on the server and confirms in its own dialog.
- `POST /mobile/library/web-search` only talks to allow-listed hosts (DuckDuckGo, Wikimedia Commons); every returned image URL is checked against a private/loopback/link-local/reserved IP block list before download, then validated for MIME type and a size cap. This blocks SSRF against internal services.
- The library store (`data/knowledge-library.json`) and reference images (`data/library-refs/`) are local only and never uploaded.
- The other library routes (list, module/group save/delete, and the VLM `autoselect`/`distill`) are classified as read/heavy for rate-limiting and require the same auth layer as the rest of `/mobile/*`.

## Storage cleanup endpoints (v1.0.7)

The **Settings → Data → Storage & permanent cleanup** panel is backed by two routes:

- `GET /mobile/storage/stats` (read group) returns the live file count and bytes of each disk item.
- `POST /mobile/storage/purge` (heavy group) permanently deletes the selected targets. It returns **409** while a GPU job is running, and it never touches AI models, the ComfyUI core, or `data/auth-config.json` / `data/auth-token.txt`.

**Path locking:** every disk path these routes read or delete is passed through `Path.resolve()` and must stay inside `REPO_ROOT` or `COMFY_ROOT`; a target that escapes those roots (via `..`, an absolute path or a symlink) is rejected. The routes reuse the same auth layer as the rest of `/mobile/*`, so a remote client still needs a token or an unlocked password session.

## Access control in v1.0.7

Echapic Art adds an application-level authentication and hardening layer in front of the editor (`/mobile/*`, `/editor`) and the ComfyUI routes the editor uses. **It does not replace network security**: keep the server on loopback and use Tailscale ACLs and device approval as described below.

- **Two opt-in locks.** `data/auth-config.json` holds `token_enabled` and `password_enabled`. Both are **off by default**, so the editor opens directly and the header chip stays hidden. Either one opens the editor; turn them on in **Settings → Data → Security**.
- **Token Lock.** The token comes from the `LCIM_AUTH_TOKEN` environment variable. Otherwise it is generated once and stored in `custom_nodes/local_mobile_editor/data/auth-token.txt`, printed once on startup as `[Echapic Art] Mobile access token (<source>): <token>`. Treat that file as a secret. Enabling the lock first shows the token, its file, the protected routes and a copyable `#token=` link.
- **Password Lock.** Passwords may contain any characters and be any length from 1 upward; there is no minimum. Each is stored only as a salted PBKDF2-SHA256 hash (200,000 iterations) and is never sent back in plain text. Several passwords unlock in parallel. A successful unlock returns a short-lived session token the client keeps in `sessionStorage`, so a reload keeps the session but closing the tab clears it. Tune the lifetime with `LCIM_SESSION_TTL` (default 43,200 s).
- **Loopback bypass.** Requests from `127.0.0.1` / `::1` with a loopback `Host` are allowed without a token by default, so the desktop workflow and the CDP tests keep working. Set `LCIM_AUTH_ALLOW_LOCALHOST=0` to require a lock credential even on loopback.
- **Remote detection.** A request is treated as remote when the peer is not a loopback address, when a forwarding header is present (`X-Forwarded-For` / `X-Real-IP`, which Tailscale Serve adds because it proxies from `127.0.0.1`), or when the `Host` header is not a loopback name.
- **How the credential travels.** `Authorization: Bearer <token>`, the `X-LCIM-Token` or `X-Echapic-Token` header, or `?token=` for `<img>` and WebSocket URLs that cannot carry headers. In a browser, open `https://<machine>.<tailnet>.ts.net/mobile#token=<token>` once: the app stores the token in `localStorage`, removes it from the URL, and shows an **Unlock** dialog (token and/or password) whenever a remote device still has no credential. The header chip shows `Locked` / `Unlocked` while a lock is on.
- **Protected surface.** Everything under `/mobile/*` (except the shell assets needed to draw the lock screen and the public status/unlock routes) and the ComfyUI core routes `/prompt`, `/history`, `/queue`, `/upload/image`, `/upload/mask`, `/view`, `/interrupt` and `/ws`.
- **Rate limits per client.** Heavy GPU/VLM routes 12/min, uploads 30/min, other reads 240/min. Tune with `LCIM_HEAVY_PER_MIN`, `LCIM_UPLOAD_PER_MIN`, `LCIM_READ_PER_MIN`. Exceeding a limit returns `429`.
- **Brute-force lock.** 20 failed attempts from one client within 5 minutes block that client for 5 minutes (`429`).
- **Origin check.** Cross-origin requests whose `Origin` does not match the server host are rejected with `403`; allow extra origins with `LCIM_ALLOWED_ORIGINS`.
- **Payload limits.** JSON bodies 12 MB, uploads 64 MB, any request body 96 MB; larger requests return `413`.
- **Audit log.** Failed authentication, blocked clients, bad origins and oversized payloads are appended to `data/audit.log` (local, capped at 256 KB and rotated; ignored by git).
- **Immediate reset and recovery.** `auth-config.json` is re-read whenever its mtime changes, so editing or deleting it takes effect without a restart. `Reset-Auth.bat` deletes the runtime and source copies and returns both locks to off at once. The recovery card in Settings lists token state and password names; passwords are never printed.
- **Disable.** `LCIM_AUTH=off` turns the guard off. Do not use this when the port is reachable from another device.

**Caveats**

- The locks guard the HTTP API, not the tailnet. Keep Tailscale **Serve** only, never Funnel, never a router port forward, and keep device approval/ACLs on.
- Scripts or custom nodes that call the API directly must send a token or password session too when they run remotely.
- If the guard cannot attach at startup (a warning is logged), remote requests are **not** authenticated by it. Check the console log after upgrading.
- The dashboard still cannot tell a compromised credential from a legitimate one. Rotate the token (`LCIM_AUTH_TOKEN`, or delete `data/auth-token.txt` and restart) or delete a password in Settings if you suspect a leak.
- The lock layer covers only the routes listed above. ComfyUI core has no login; uncovered routes remain unauthenticated.

## Keep the editor private

- Keep ComfyUI bound to `127.0.0.1`. Do not expose the runtime through router port forwarding, a public proxy or `tailscale funnel`. Keep device approval and ACLs on.
- If you need phone access, use Tailscale **Serve** and restrict the service to trusted users and devices with your tailnet access rules. The v1.0.5 lock layer is the second gate; the tailnet is the first.
- **ComfyUI core has no login.** The Echapic Art guard adds a token or password lock in front of the editor and its ComfyUI routes, but the raw ComfyUI node UI and any other route it does not cover are still unauthenticated. Anyone who can reach an uncovered route could submit workflows and run Python through custom nodes, which is effectively **remote code execution (RCE)** on the host. Keep the port off the Internet, use a trusted tailnet/ACL, a separate Windows user or a VM for untrusted access, and run `Remote-Access-Off.bat` (or `tailscale serve --https=443 off`) when finished.
- Keep the optional vision-language model (VLM) endpoint on the PC if you want images and prompts to stay local to the editing setup. A remote VLM endpoint can receive them when VLM features are enabled.
- See [setup and troubleshooting](docs/SETUP.md) and the [README](README.md) for details.

## Báo cáo lỗ hổng qua kênh riêng

Nếu phát hiện lỗ hổng trong Echapic Art, dùng **Security → Advisories → Report a vulnerability** của kho mã nếu có. Nếu không có nút này, hãy mở issue chỉ để xin kênh liên hệ riêng, không mô tả lỗ hổng trong issue. Chỉ công bố chi tiết sau khi đã trao đổi với người bảo trì.

Cho biết bản phát hành hoặc commit, thành phần bị ảnh hưởng, hành vi dự kiến, hành vi quan sát được và tác động. Nếu cần ví dụ, dùng dữ liệu giả lập trên bản cài đặt do bạn quản lý. Không gửi ảnh, yêu cầu chỉnh sửa, nhật ký đầy đủ, thông tin tài khoản, khóa API, tên thiết bị riêng hoặc địa chỉ tailnet. Nếu vấn đề thuộc về thành phần phụ thuộc, hãy báo qua kênh bảo mật của dự án đó.

Nếu có thể, hãy kiểm tra trên bản Echapic Art mới nhất đã phát hành (hiện là `v1.0.7`). Chính sách này không cam kết cập nhật bảo mật cho bản cũ hoặc thời hạn phản hồi cố định.

## Tác vụ thu thập tham chiếu từ Internet (v1.0.7)

Tác vụ **Học từ Internet** **mặc định TẮT** (`LCIM_WEB_SEARCH=0`) và nằm hoàn toàn ngoài luồng chỉnh sửa ảnh.

- Chỉ khả dụng sau khi người dùng bật trên server và xác nhận trong dialog riêng.
- `POST /mobile/library/web-search` chỉ nói chuyện với host trong allow-list (DuckDuckGo, Wikimedia Commons); mỗi URL ảnh trả về được kiểm tra với danh sách chặn IP nội bộ/loopback/link-local/reserved trước khi tải, rồi xác thực MIME và giới hạn dung lượng. Điều này chặn SSRF vào dịch vụ nội bộ.
- Kho thư viện (`data/knowledge-library.json`) và ảnh tham chiếu (`data/library-refs/`) chỉ nằm cục bộ và không bao giờ được tải lên.
- Các route thư viện khác (liệt kê, lưu/xóa module/nhóm, và `autoselect`/`distill` của VLM) được phân loại read/heavy để giới hạn tần suất và yêu cầu cùng lớp xác thực như phần còn lại của `/mobile/*`.

## Route dọn dẹp dữ liệu (v1.0.7)

Khu **Cài đặt → Dữ liệu → Dọn dẹp dữ liệu & Tối ưu dung lượng** dùng hai route:

- `GET /mobile/storage/stats` (nhóm read) trả số file và dung lượng thực tế của từng mục trên ổ đĩa.
- `POST /mobile/storage/purge` (nhóm heavy) xóa vĩnh viễn các mục được chọn. Route trả **409** khi GPU đang chạy, và không bao giờ đụng tới model AI, ComfyUI lõi, hay `data/auth-config.json` / `data/auth-token.txt`.

**Khóa đường dẫn:** mọi đường dẫn đĩa mà hai route này đọc hoặc xóa đều đi qua `Path.resolve()` và phải nằm trong `REPO_ROOT` hoặc `COMFY_ROOT`; mục nào vượt ra ngoài hai gốc đó (qua `..`, đường dẫn tuyệt đối hay symlink) đều bị từ chối. Route dùng chung lớp xác thực với phần còn lại của `/mobile/*`, nên client từ xa vẫn cần token hoặc phiên password đã mở khóa.

## Kiểm soát truy cập trong v1.0.7

Echapic Art thêm một lớp xác thực và gia cố ở tầng ứng dụng phía trước trình chỉnh sửa (`/mobile/*`, `/editor`) và các route ComfyUI mà trình chỉnh sửa dùng. **Lớp này không thay thế bảo mật mạng**: vẫn giữ server trên loopback và dùng ACL + phê duyệt thiết bị của Tailscale như mô tả bên dưới.

- **Hai khóa tuỳ chọn.** `data/auth-config.json` giữ `token_enabled` và `password_enabled`. Cả hai **mặc định tắt**, nên editor mở thẳng và chip header bị ẩn. Trúng một trong hai là vào; bật trong **Cài đặt → Dữ liệu → Bảo mật**.
- **Khóa Token.** Token lấy từ biến môi trường `LCIM_AUTH_TOKEN`. Nếu không có, token được sinh một lần, lưu ở `custom_nodes/local_mobile_editor/data/auth-token.txt` và in một lần lúc khởi động dạng `[Echapic Art] Mobile access token (<nguồn>): <token>`. Hãy coi tệp đó là bí mật. Khi bật, hộp thoại hiện token, tệp lưu, route được bảo vệ và link `#token=` để sao chép.
- **Khóa Password.** Password dùng ký tự tùy ý, độ dài từ 1 trở lên, không ép tối thiểu. Mỗi password chỉ lưu hash PBKDF2-SHA256 kèm salt (200.000 vòng) và không bao giờ gửi lại dạng thô. Nhiều password mở khóa song song. Mở khóa thành công trả một session token ngắn hạn mà client giữ trong `sessionStorage`, nên reload vẫn giữ còn đóng tab thì xóa. Chỉnh thời hạn bằng `LCIM_SESSION_TTL` (mặc định 43.200 s).
- **Bỏ qua token với loopback.** Request từ `127.0.0.1` / `::1` với `Host` loopback được cho qua mà không cần token, để luồng desktop và test CDP vẫn chạy. Đặt `LCIM_AUTH_ALLOW_LOCALHOST=0` nếu muốn bắt buộc token cả trên loopback.
- **Nhận diện truy cập từ xa.** Một request bị coi là remote khi peer không phải loopback, khi có header chuyển tiếp (`X-Forwarded-For` / `X-Real-IP`, do Tailscale Serve thêm vì nó proxy từ `127.0.0.1`), hoặc khi `Host` không phải tên loopback.
- **Cách truyền token.** `Authorization: Bearer <token>`, header `X-LCIM-Token` hoặc `X-Echapic-Token`, hoặc `?token=` cho URL `<img>` và WebSocket (không gắn header được). Trên trình duyệt, mở `https://<may>.<tailnet>.ts.net/mobile#token=<token>` một lần: app lưu token vào `localStorage`, xoá khỏi URL, và hiện hộp thoại **Mở khoá** (token và/hoặc password) khi thiết bị từ xa chưa có thông tin. Chip trên header hiện `Đã khoá` / `Đã mở khoá` khi có khóa.
- **Phạm vi được bảo vệ.** Toàn bộ `/mobile/*` (trừ asset cần để vẽ màn hình khoá và route status/unlock công khai) và các route lõi ComfyUI `/prompt`, `/history`, `/queue`, `/upload/image`, `/upload/mask`, `/view`, `/interrupt`, `/ws`.
- **Giới hạn tần suất theo client.** Route nặng GPU/VLM 12/phút, upload 30/phút, đọc khác 240/phút. Chỉnh bằng `LCIM_HEAVY_PER_MIN`, `LCIM_UPLOAD_PER_MIN`, `LCIM_READ_PER_MIN`. Vượt hạn mức trả `429`.
- **Khoá chống dò.** 20 lần thất bại từ một client trong 5 phút sẽ khoá client đó 5 phút (`429`).
- **Kiểm tra Origin.** Request cross-origin có `Origin` không khớp host server bị từ chối `403`; thêm origin hợp lệ bằng `LCIM_ALLOWED_ORIGINS`.
- **Giới hạn payload.** JSON 12 MB, upload 64 MB, mọi body 96 MB; lớn hơn trả `413`.
- **Nhật ký audit.** Xác thực sai, client bị khoá, origin sai và payload quá lớn được ghi vào `data/audit.log` (cục bộ, tối đa 256 KB rồi xoay vòng; git bỏ qua).
- **Đặt lại và khôi phục tức thì.** `auth-config.json` được đọc lại mỗi khi mtime đổi, nên sửa hoặc xóa tệp có hiệu lực ngay, không cần restart. `Reset-Auth.bat` xóa bản runtime và source, đưa cả hai khóa về tắt ngay. Thẻ khôi phục trong Cài đặt liệt kê trạng thái token và tên password; không bao giờ in password.
- **Tắt.** `LCIM_AUTH=off` tắt lớp bảo vệ. Không dùng khi cổng truy cập được từ thiết bị khác.

**Lưu ý**

- Khóa bảo vệ HTTP API, không bảo vệ tailnet. Chỉ dùng Tailscale **Serve**, không Funnel, không mở cổng router, và giữ phê duyệt thiết bị/ACL.
- Script hoặc custom node gọi API trực tiếp cũng phải gửi token hoặc session password khi chạy từ xa.
- Nếu lớp bảo vệ không gắn được lúc khởi động (có cảnh báo trong log), request từ xa **không** được lớp này xác thực. Kiểm tra console sau khi nâng cấp.
- Hệ thống không phân biệt được thông tin bị lộ với thông tin hợp lệ. Xoay token (`LCIM_AUTH_TOKEN`, hoặc xoá `data/auth-token.txt` rồi khởi động lại) hoặc xóa password trong Cài đặt nếu nghi ngờ.
- Lớp khóa chỉ phủ các route nêu trên. ComfyUI lõi không có đăng nhập; route ngoài phạm vi vẫn chưa xác thực.

## Giữ trình chỉnh sửa ở chế độ riêng tư

- Giữ ComfyUI trên `127.0.0.1`. Không mở cổng router, không dùng proxy công khai hoặc Tailscale Funnel cho ứng dụng.
- Nếu cần truy cập từ điện thoại, dùng Tailscale **Serve** và giới hạn người dùng, thiết bị đáng tin cậy bằng quy tắc truy cập tailnet. Lớp khóa v1.0.7 là cổng thứ hai; tailnet là cổng thứ nhất.
- **ComfyUI lõi không có đăng nhập.** Lớp bảo vệ của Echapic Art thêm token hoặc password trước trình chỉnh sửa và các route ComfyUI của nó, nhưng giao diện node ComfyUI gốc và route ngoài phạm vi vẫn chưa xác thực. Ai vào được một route ngoài phạm vi có thể gửi workflow và chạy Python qua custom node, tương đương **thực thi mã từ xa (RCE)** trên máy chủ. Giữ cổng khỏi Internet, dùng tailnet/ACL tin cậy, user Windows riêng hoặc VM cho truy cập không tin cậy, và chạy `Remote-Access-Off.bat` (hoặc `tailscale serve --https=443 off`) khi xong.
- Nếu muốn ảnh và yêu cầu chỉnh sửa không được gửi đến máy chủ khác, hãy giữ điểm cuối của mô hình ngôn ngữ thị giác (VLM) trên PC. Khi bật chức năng VLM, điểm cuối từ xa có thể nhận các dữ liệu này.
- Xem [hướng dẫn cài đặt và xử lý lỗi](docs/SETUP.md) và [README](README.md) để biết thêm chi tiết.

## 私有漏洞报告

如发现 Echapic Art 的安全问题，请使用仓库的 **Security → Advisories → Report a vulnerability**。若没有该入口，请只开 issue 申请私下联系渠道，不要在 issue 中描述漏洞。与维护者协调前，请勿公开漏洞细节。

请说明版本或 commit、受影响组件、预期与实际行为以及潜在影响。如需示例，请在你自己的实例上使用合成数据。不要发送照片、提示词、完整日志、账号信息、API 密钥、私有设备名或 tailnet 地址。属于上游依赖的问题，请走该项目的安全渠道。

请尽量针对最新发布的 Echapic Art（当前为 `v1.0.7`）报告。本政策不承诺为旧版本提供安全更新，也不承诺固定响应时间。

## 网络参考采集器 (v1.0.7)

**从互联网学习** 任务 **默认关闭**（`LCIM_WEB_SEARCH=0`），完全独立于图像编辑流程。

- 仅在用户在服务器上启用并在其专用对话框中确认后才可用。
- `POST /mobile/library/web-search` 只访问白名单主机（DuckDuckGo、Wikimedia Commons）；每个返回的图片 URL 在下载前都会对照私有/回环/链路本地/保留 IP 阻断列表检查，然后校验 MIME 类型与大小上限。这可阻止对内网服务的 SSRF。
- 资源库存储（`data/knowledge-library.json`）与参考图（`data/library-refs/`）仅保存在本机，绝不上传。
- 其他资源库路由（列表、模块/组保存删除，以及 VLM 的 `autoselect`/`distill`）被归类为 read/heavy 以便限流，并要求与 `/mobile/*` 其余部分相同的认证层。

## 存储清理路由 (v1.0.7)

**设置 → 数据 → 存储清理与永久删除** 面板由两个路由支撑：

- `GET /mobile/storage/stats`（read 组）返回每个磁盘项的实时文件数与字节大小。
- `POST /mobile/storage/purge`（heavy 组）永久删除所选目标。GPU 正在运行时返回 **409**，且绝不触碰 AI 模型、ComfyUI 核心或 `data/auth-config.json` / `data/auth-token.txt`。

**路径锁定：** 这两个路由读取或删除的每个磁盘路径都经过 `Path.resolve()`，且必须位于 `REPO_ROOT` 或 `COMFY_ROOT` 内；越过这两个根（通过 `..`、绝对路径或符号链接）的目标一律拒绝。这些路由与其余 `/mobile/*` 共用同一认证层，远程客户端仍需令牌或已解锁的密码会话。

## v1.0.7 的访问控制

Echapic Art 在编辑器（`/mobile/*`、`/editor`）及其使用的 ComfyUI 路由前增加了一层应用级认证与加固。**它不能替代网络安全**：请继续让服务器只监听本机回环地址，并按下方说明使用 Tailscale ACL 与设备审批。

- **两个可选锁。** `data/auth-config.json` 保存 `token_enabled` 与 `password_enabled`。二者**默认关闭**，因此编辑器直接打开且顶部芯片隐藏。任一锁均可进入；在**设置 → 数据 → 安全**中开启。
- **令牌锁。** 令牌取环境变量 `LCIM_AUTH_TOKEN`；否则生成一次并保存到 `custom_nodes/local_mobile_editor/data/auth-token.txt`，启动时打印一次 `[Echapic Art] Mobile access token (<来源>): <token>`。请把该文件视为机密。开启时会先显示令牌、保存文件、受保护路由与可复制的 `#token=` 链接。
- **密码锁。** 密码可用任意字符，长度从 1 起，没有下限。仅以加盐 PBKDF2-SHA256 哈希（200,000 次迭代）保存，之后不再以明文发送。多个密码可并行解锁。解锁成功返回短会话令牌，客户端保存在 `sessionStorage`，刷新保留、关闭标签页清除。可用 `LCIM_SESSION_TTL` 调整（默认 43,200 秒）。
- **回环免 token。** 来自 `127.0.0.1` / `::1` 且 `Host` 为回环名的请求默认无需凭据，保证桌面流程与 CDP 测试可用。设置 `LCIM_AUTH_ALLOW_LOCALHOST=0` 可要求回环也带锁凭据。
- **远程判定。** 当对端不是回环地址、存在转发头（`X-Forwarded-For` / `X-Real-IP`，Tailscale Serve 因从 `127.0.0.1` 代理而添加）或 `Host` 不是回环名时，请求被视为远程。
- **凭据传递。** `Authorization: Bearer <token>`、`X-LCIM-Token` / `X-Echapic-Token` 头，或 `<img>` 与 WebSocket 用的 `?token=`。在浏览器中打开一次 `https://<machine>.<tailnet>.ts.net/mobile#token=<token>`：应用把 token 存入 `localStorage`、从 URL 移除，并在远程设备缺少凭据时显示**解锁**对话框（令牌和/或密码）。有锁时顶部芯片显示 `已锁定` / `已解锁`。
- **受保护范围。** `/mobile/*`（除绘制解锁界面所需的静态资源与公开的 status/unlock 路由）以及 ComfyUI 核心路由 `/prompt`、`/history`、`/queue`、`/upload/image`、`/upload/mask`、`/view`、`/interrupt`、`/ws`。
- **按客户端的限流。** GPU/VLM 重路由 12/分钟，上传 30/分钟，其他读取 240/分钟。可用 `LCIM_HEAVY_PER_MIN`、`LCIM_UPLOAD_PER_MIN`、`LCIM_READ_PER_MIN` 调整；超限返回 `429`。
- **防爆破锁定。** 同一客户端 5 分钟内 20 次失败，将锁定该客户端 5 分钟（`429`）。
- **Origin 校验。** `Origin` 与服务器 host 不符的跨源请求返回 `403`；可用 `LCIM_ALLOWED_ORIGINS` 追加允许的源。
- **载荷限制。** JSON 12 MB、上传 64 MB、任意请求体 96 MB；超出返回 `413`。
- **审计日志。** 认证失败、被锁定客户端、错误 Origin 和超大载荷写入 `data/audit.log`（本地、上限 256 KB 后轮转，git 忽略）。
- **立即重置与恢复。** `auth-config.json` 每次 mtime 变化都会重新读取，因此外部修改或删除立即生效，无需重启。`Reset-Auth.bat` 删除运行时与源码副本，两个锁立即恢复关闭。设置中的恢复卡列出令牌状态与密码名称，从不打印密码。
- **关闭。** `LCIM_AUTH=off` 关闭防护。端口可被其他设备访问时不要这样做。

**注意**

- 锁保护的是 HTTP API，不是 tailnet。只用 Tailscale **Serve**，不要 Funnel，不要路由器端口转发，并保持设备审批/ACL。
- 直接调用 API 的脚本或自定义节点在远程运行时也必须携带令牌或密码会话。
- 若启动时防护未能挂载（日志出现警告），远程请求**不会**被该层认证。升级后请检查控制台。
- 系统无法区分泄露的凭据与合法凭据。若怀疑泄露，请轮换令牌（`LCIM_AUTH_TOKEN`，或删除 `data/auth-token.txt` 后重启）或在设置中删除密码。
- 锁层只覆盖上述路由。ComfyUI 核心没有登录，未覆盖路由仍未认证。

## 保持编辑器私有

- 让 ComfyUI 只监听 `127.0.0.1`。不要通过路由器端口转发、公共代理或 Tailscale Funnel 暴露运行时。
- 如需手机访问，使用 Tailscale **Serve**，并用 tailnet 访问规则限制为可信用户与设备。v1.0.7 的锁层是第二道门，tailnet 是第一道。
- **ComfyUI 核心没有登录。** Echapic Art 的防护在编辑器及其 ComfyUI 路由前加了令牌或密码锁，但原生 ComfyUI 节点界面和未覆盖的路由仍未认证。能访问未覆盖路由的人可以提交工作流并通过自定义节点执行 Python，等同于主机上的**远程代码执行（RCE）**。请让端口远离互联网，使用可信 tailnet/ACL，必要时使用独立 Windows 用户或虚拟机，并在用完后运行 `Remote-Access-Off.bat`（或 `tailscale serve --https=443 off`）。
- 若希望图片与提示词留在本机，请把可选的视觉语言模型（VLM）端点放在 PC 上。启用 VLM 时，远程端点可能收到这些数据。
- 详情见[安装与故障排查](docs/SETUP.md)和 [README](README.md)。

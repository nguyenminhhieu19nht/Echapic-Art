import { app } from "../../scripts/app.js";

app.registerExtension({
    name: "local.clipboard.image",
    setup() {
        const button = document.createElement("button");
        button.textContent = "Dán ảnh";
        button.title = "Dán ảnh từ clipboard vào Load Image (Ctrl+V)";
        button.style.cssText = "position:fixed;left:76px;bottom:24px;z-index:1000;padding:10px 16px;border:1px solid #64748b;border-radius:8px;background:#1e293b;color:white;font:14px system-ui;cursor:pointer;box-shadow:0 2px 8px #0006";
        document.body.append(button);

        const dialog = document.createElement("dialog");
        dialog.style.cssText = "max-width:420px;width:calc(100vw - 48px);padding:22px;border:1px solid #64748b;border-radius:12px;background:#1e293b;color:white;font:15px system-ui";
        const heading = document.createElement("h3");
        heading.textContent = "Dán ảnh vào workflow";
        const message = document.createElement("p");
        const surface = document.createElement("div");
        surface.contentEditable = "plaintext-only";
        surface.setAttribute("role", "textbox");
        surface.setAttribute("aria-label", "Vùng dán ảnh từ clipboard");
        surface.tabIndex = 0;
        surface.textContent = "Chạm giữ tại đây → Dán, hoặc nhấn Ctrl+V.";
        surface.style.cssText = "padding:24px 12px;border:1px dashed #94a3b8;border-radius:8px;min-height:60px;user-select:text";
        const close = document.createElement("button");
        close.textContent = "Đóng";
        close.style.cssText = "margin-top:16px;padding:8px 18px;cursor:pointer";
        close.onclick = () => dialog.close();
        dialog.append(heading, message, surface, close);
        document.body.append(dialog);

        function explain(text) {
            message.textContent = text;
            if (!dialog.open) dialog.showModal();
            surface.focus();
        }

        function targetNode() {
            const selected = Object.values(app.canvas.selected_nodes ?? {}).filter(n => n.type === "LoadImage");
            if (selected.length === 1) return selected[0];
            const nodes = (app.graph._nodes ?? []).filter(n => n.type === "LoadImage");
            if (selected.length === 0 && nodes.length === 1) return nodes[0];
            throw new Error("Hãy chọn đúng một node Load Image làm ảnh đầu vào, rồi dán lại.");
        }

        function loadImage(node, blob) {
            if (!node.graph || !node.pasteFiles) {
                throw new Error("Node ảnh chưa sẵn sàng. Hãy mở workflow Image Editor và thử lại.");
            }
            if (node.isUploading) throw new Error("Ảnh đang được tải vào. Hãy chờ rồi thử lại.");
            const extension = ({ "image/jpeg": "jpg", "image/webp": "webp", "image/gif": "gif", "image/bmp": "bmp", "image/avif": "avif" })[blob.type] ?? "png";
            const file = new File([blob], `clipboard-${crypto.randomUUID()}.${extension}`, { type: blob.type });
            node.pasteFiles([file]);
            if (dialog.open) dialog.close();
        }

        let reading = false;
        button.onclick = async () => {
            if (reading) return;
            let node;
            try {
                node = targetNode();
            } catch (error) {
                explain(error.message);
                return;
            }
            if (!navigator.clipboard?.read) {
                explain("Trình duyệt không hỗ trợ nút đọc clipboard. Hãy dán ảnh vào vùng bên dưới hoặc dùng chọn file tại Load Image.");
                return;
            }
            reading = true;
            button.disabled = true;
            try {
                const items = await navigator.clipboard.read();
                for (const item of items) {
                    const type = item.types.find(t => t.startsWith("image/"));
                    if (type) {
                        loadImage(node, await item.getType(type));
                        return;
                    }
                }
                explain("Clipboard chưa có dữ liệu ảnh. Hãy dùng Sao chép hình ảnh hoặc chụp màn hình, rồi dán lại. Sao chép link ảnh không phải sao chép ảnh.");
            } catch (error) {
                explain(error.name === "NotAllowedError"
                    ? "Trình duyệt chưa cho đọc clipboard. Hãy dán vào vùng bên dưới; nếu không có mục Dán ảnh, dùng chọn file tại Load Image."
                    : `Không đọc được ảnh: ${error.message}`);
            } finally {
                reading = false;
                button.disabled = false;
            }
        };

        document.addEventListener("paste", (event) => {
            const editing = event.target instanceof Element && event.target.closest("input,textarea,[contenteditable]");
            if (editing && !surface.contains(event.target)) return;
            const image = Array.from(event.clipboardData?.items ?? []).find(item => item.type.startsWith("image/"))?.getAsFile();
            if (!image) return;
            event.preventDefault();
            event.stopImmediatePropagation();
            try {
                loadImage(targetNode(), image);
            } catch (error) {
                explain(error.message);
            }
        }, true);
    },
});

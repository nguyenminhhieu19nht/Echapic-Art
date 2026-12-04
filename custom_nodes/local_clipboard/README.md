# Local clipboard image

Adds a visible **Dán ảnh** button and image paste handling to existing LoadImage nodes. Uses ComfyUI's native `pasteFiles` upload/preview flow. No model nodes, packages or outbound services are added.

- Chooses the single selected LoadImage, otherwise the sole LoadImage in the active graph. Multiple possible targets require explicit selection.
- Reads clipboard only on button click or a user paste event. Copies one image per action and uses a unique filename.
- Leaves text input/prompt paste and ordinary node clipboard handling alone when no image is present.
- If Clipboard API is unavailable/denied or has no image, shows an actionable paste area. Actual mobile image paste depends on the browser and keyboard; file upload remains available.

Installed on ComfyUI 0.45.0 / frontend 1.58.5. Tested on Windows Edge with a 96×64 PNG: button and Ctrl+V both populated the existing LoadImage, uploaded images matched the source pixels. Extension also served over the private Tailscale HTTPS link with matching hash. Android clipboard not directly tested.

To disable: move this extension folder outside `custom_nodes`, restart an idle ComfyUI server and reload the browser. Workflows and model files do not depend on it.

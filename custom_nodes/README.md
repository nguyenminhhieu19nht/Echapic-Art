# Custom nodes

Two small custom nodes are developed for Echapic Art. The ComfyUI runtime
itself (`ComfyUI_windows_portable/`) is not committed because it contains
Python, model weights and user images.

- `local_mobile_editor/` — the `/mobile` PWA, VLM routes, forecast, review,
  issue reports, run journal, icons and tests.
- `local_clipboard/` — paste an image from the clipboard into the node graph.

## Repo → runtime

```powershell
robocopy "custom_nodes\local_mobile_editor" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output

robocopy "custom_nodes\local_clipboard" `
         "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_clipboard" /E /XD __pycache__
```

Restart ComfyUI after changing Python files. HTML, CSS, JS and icons are read
per request, so a browser reload is enough for frontend-only changes.

## Runtime → repo

Only during development, copy the edited source back. Never copy `data/`,
`test-output/`, logs or user images.

```powershell
robocopy "ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor" `
         "custom_nodes\local_mobile_editor" /E /XD __pycache__ data test-output /PURGE
```

## Tests

The UI tests need a running ComfyUI server and Microsoft Edge. They mock the
VLM, prompt, history and queue routes, so no GPU work happens.

```powershell
node custom_nodes\local_mobile_editor\test-ui.cjs
node custom_nodes\local_mobile_editor\test-editor.cjs
node custom_nodes\local_mobile_editor\test-gpu-mask.cjs   # real GPU, optional
```

Screenshots go to `custom_nodes/local_mobile_editor/test-output/`.

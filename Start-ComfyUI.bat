@echo off
cd /d "%~dp0ComfyUI_windows_portable"
python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build --listen 127.0.0.1 --port 8188 --offline --fast-disk --cache-none --preview-method none --disable-auto-launch
pause

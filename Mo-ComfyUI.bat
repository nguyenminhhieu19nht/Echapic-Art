@echo off
cd /d "%~dp0"
"ComfyUI_windows_portable\python_embeded\python.exe" -s "open-comfyui.py"
if errorlevel 1 pause

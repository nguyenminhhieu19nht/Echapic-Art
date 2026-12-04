@echo off
cd /d "%~dp0"
"ComfyUI_windows_portable\python_embeded\python.exe" -s "remote-access\remote-control.py" off
pause

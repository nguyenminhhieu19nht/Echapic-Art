@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "RUNTIME=ComfyUI_windows_portable\ComfyUI\custom_nodes\local_mobile_editor\data\auth-config.json"
set "SOURCE=custom_nodes\local_mobile_editor\data\auth-config.json"
set "REMOVED=0"

if exist "%RUNTIME%" (
  del /f /q "%RUNTIME%" >nul 2>&1
  if not exist "%RUNTIME%" (
    echo [Echapic Art] Deleted %RUNTIME%
    set "REMOVED=1"
  )
)
if exist "%SOURCE%" (
  del /f /q "%SOURCE%" >nul 2>&1
  if not exist "%SOURCE%" (
    echo [Echapic Art] Deleted %SOURCE%
    set "REMOVED=1"
  )
)

echo.
echo [Echapic Art] All security locks (Token Lock and Password Lock) are back to the default: OFF.
echo [Echapic Art] Má»i khÃ³a báº£o máº­t (Token Lock vÃ  Password Lock) Ä‘Ã£ vá» máº·c Ä‘á»‹nh: Táº®T.
echo [Echapic Art] The change takes effect immediately (mtime check); no ComfyUI restart needed.
echo [Echapic Art] Thay Ä‘á»•i cÃ³ hiá»‡u lá»±c ngay (kiá»ƒm tra mtime), khÃ´ng cáº§n khá»Ÿi Ä‘á»™ng láº¡i ComfyUI.
if "%REMOVED%"=="0" echo [Echapic Art] No auth-config.json found; the locks were already off / KhÃ´ng tháº¥y auth-config.json; cÃ¡c khÃ³a vá»‘n Ä‘Ã£ táº¯t.
echo.
pause
endlocal

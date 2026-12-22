@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall_dtiv.ps1"
if errorlevel 1 (
  echo.
  echo [ERRO] A desinstalacao do DTIV falhou.
  pause
  exit /b 1
)
pause

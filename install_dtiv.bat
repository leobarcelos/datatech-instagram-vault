@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0install_dtiv.ps1"
if errorlevel 1 (
  echo.
  echo [ERRO] A instalacao do DTIV falhou.
  pause
  exit /b 1
)
echo.
echo DTIV instalado com sucesso.
pause

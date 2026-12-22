@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title DTIV 0.2.0-test.4 - Reset local data

set "DTIV_DATA=%LOCALAPPDATA%\DataTech\DTIV"

echo ============================================================
echo  DataTech Instagram Vault - CLEAN START RESET
echo ============================================================
echo.
echo This will permanently delete DTIV development/test data from:
echo.
echo   %DTIV_DATA%
echo.
echo It includes the SQLite database, default Library, Saved index,
echo thumbnails, cache, logs, backups and local settings.
echo.
echo Files downloaded to CUSTOM EXTERNAL folders are NOT deleted.
echo.
echo Close DTIV before continuing.
echo.
set /p "CONFIRM=Type RESET and press Enter to continue: "
if /I not "%CONFIRM%"=="RESET" (
    echo.
    echo Reset cancelled. Nothing was deleted.
    echo.
    pause
    exit /b 0
)

if not exist "%DTIV_DATA%" (
    echo.
    echo No DTIV AppData folder was found. Nothing to delete.
    echo.
    pause
    exit /b 0
)

echo.
echo Removing DTIV local data...
rmdir /s /q "%DTIV_DATA%"
if exist "%DTIV_DATA%" (
    echo.
    echo [ERROR] The folder could not be completely removed.
    echo Make sure DTIV and Firefox-related DTIV processes are closed,
    echo then run this reset again.
    echo.
    pause
    exit /b 1
)

echo.
echo ============================================================
echo  RESET COMPLETE

echo  Launch run_dtiv.bat to start DTIV 0.2.0-test.4 with a clean archive.
echo ============================================================
echo.
pause
endlocal
exit /b 0

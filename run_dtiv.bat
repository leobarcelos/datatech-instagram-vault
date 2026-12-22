@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title DataTech Instagram Vault - DTIV 0.2.0-test.4

set "VENV_PY=%CD%\.venv\Scripts\python.exe"
set "SQLA_CHECK=%TEMP%\dtiv_sqlalchemy_check.txt"
set "EXTRACTOR_REPAIR_ATTEMPTED=0"


echo ============================================================
echo  DataTech Instagram Vault - DTIV 0.2.0-test.4
echo ============================================================
echo.

if not exist "%VENV_PY%" goto :bootstrap

goto :ensure_project

:bootstrap
echo [DTIV] Primeiro uso detectado: o ambiente virtual ainda nao existe.
echo [DTIV] Procurando Python 3.12 ou 3.13...

set "PY_CMD="
set "PY_ARG="

where py >nul 2>&1
if not errorlevel 1 (
    py -3.13 -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,13) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py"
        set "PY_ARG=-3.13"
        goto :create_venv
    )

    py -3.12 -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,12) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py"
        set "PY_ARG=-3.12"
        goto :create_venv
    )
)

where python >nul 2>&1
if not errorlevel 1 (
    python -c "import sys; raise SystemExit(0 if (3,12) <= sys.version_info[:2] < (3,14) else 1)" >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=python"
        set "PY_ARG="
        goto :create_venv
    )
)

echo.
echo [ERRO] Python 3.12 ou 3.13 nao foi encontrado.
echo Instale uma dessas versoes do Python e marque a opcao para adicionar o Python ao PATH,
echo ou instale o Python Launcher ^("py"^) no Windows.
echo.
pause
exit /b 1

:create_venv
echo [DTIV] Criando ambiente virtual .venv...
%PY_CMD% %PY_ARG% -m venv ".venv"
if errorlevel 1 (
    echo.
    echo [ERRO] Nao foi possivel criar o ambiente virtual.
    echo.
    pause
    exit /b 1
)

goto :install_project

:ensure_project
echo [DTIV] Verificando ambiente...
"%VENV_PY%" -c "import dtiv, PySide6, alembic, pydantic, PIL, requests, gallery_dl, yt_dlp, imageio_ffmpeg, fastapi, uvicorn" >nul 2>&1
if errorlevel 1 goto :install_project

goto :check_sqlalchemy

:install_project
echo [DTIV] Instalando/atualizando dependencias do projeto...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :install_error

"%VENV_PY%" -m pip install -e "."
if errorlevel 1 goto :install_error

goto :check_sqlalchemy

:check_sqlalchemy
if exist "%SQLA_CHECK%" del /q "%SQLA_CHECK%" >nul 2>&1
"%VENV_PY%" -c "import sqlalchemy; print(sqlalchemy.__version__)" >"%SQLA_CHECK%" 2>&1
if not errorlevel 1 goto :launch

echo.
echo [DTIV] O SQLAlchemy nao conseguiu carregar neste Windows.
echo [DTIV] Tentando modo de compatibilidade sem extensoes C/Cython...
type "%SQLA_CHECK%"
echo.

goto :repair_sqlalchemy

:repair_sqlalchemy
"%VENV_PY%" -m pip uninstall -y SQLAlchemy >nul 2>&1
set "DISABLE_SQLALCHEMY_CEXT=1"
"%VENV_PY%" -m pip install --no-cache-dir --no-binary=SQLAlchemy "SQLAlchemy>=2.0,<3"
if errorlevel 1 goto :sqlalchemy_repair_error

"%VENV_PY%" -c "import sqlalchemy; print('[DTIV] SQLAlchemy OK:', sqlalchemy.__version__)"
if errorlevel 1 goto :sqlalchemy_repair_error

goto :launch

:sqlalchemy_repair_error
echo.
echo ============================================================
echo [ERRO] O modo de compatibilidade do SQLAlchemy tambem falhou.
echo Nao desative o Controle de Aplicativo do Windows.
echo Copie ou fotografe esta mensagem e me envie para diagnostico.
echo ============================================================
echo.
pause
exit /b 1

:extractor_error
if "%EXTRACTOR_REPAIR_ATTEMPTED%"=="1" goto :extractor_repair_failed
set "EXTRACTOR_REPAIR_ATTEMPTED=1"
echo.
echo ============================================================
echo [DTIV] Os motores de download nao estao disponiveis no ambiente.
echo [DTIV] Tentando uma reinstalacao automatica do projeto...
echo ============================================================
echo.
"%VENV_PY%" -m pip install -e "."
if errorlevel 1 goto :install_error
goto :launch

:extractor_repair_failed
echo.
echo ============================================================
echo [ERRO] gallery-dl ou yt-dlp continuam indisponiveis apos a reparacao.
echo Copie ou fotografe esta mensagem e me envie para diagnostico.
echo ============================================================
echo.
pause
exit /b 1

:install_error
echo.
echo [ERRO] A instalacao das dependencias falhou.
echo Verifique sua conexao com a internet e as mensagens acima.
echo.
pause
exit /b 1

:launch
echo.
echo [DTIV] Verificando motores de download...
"%VENV_PY%" -c "import gallery_dl, yt_dlp; print('[DTIV] gallery-dl: OK'); print('[DTIV] yt-dlp: OK')"
if errorlevel 1 goto :extractor_error

echo.
echo [DTIV] Iniciando aplicacao...
echo.
"%VENV_PY%" -m dtiv.main
set "DTIV_EXIT=%ERRORLEVEL%"

if not "%DTIV_EXIT%"=="0" (
    echo.
    echo ============================================================
    echo [ERRO] O DTIV encerrou com codigo %DTIV_EXIT%.
    echo Copie ou fotografe a mensagem acima e me envie para diagnostico.
    echo ============================================================
    echo.
    pause
    exit /b %DTIV_EXIT%
)

endlocal
exit /b 0

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "DTIV 0.2.0-test.4 setup" -ForegroundColor Cyan

function Find-CompatiblePython {
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($version in @("3.13", "3.12")) {
            & py "-$version" -c "import sys; raise SystemExit(0 if (3,12) <= sys.version_info[:2] < (3,14) else 1)" 2>$null
            if ($LASTEXITCODE -eq 0) {
                return @{ Command = "py"; Args = @("-$version") }
            }
        }
    }

    if (Get-Command python -ErrorAction SilentlyContinue) {
        & python -c "import sys; raise SystemExit(0 if (3,12) <= sys.version_info[:2] < (3,14) else 1)" 2>$null
        if ($LASTEXITCODE -eq 0) {
            return @{ Command = "python"; Args = @() }
        }
    }

    throw "Python 3.12 ou 3.13 nao encontrado."
}

$python = Find-CompatiblePython

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Criando .venv..."
    & $python.Command @($python.Args) -m venv .venv
}

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $venvPython -m pip install --upgrade pip
& $venvPython -m pip install -e .

try {
    & $venvPython -c "import sqlalchemy; print(sqlalchemy.__version__)"
    if ($LASTEXITCODE -ne 0) { throw "SQLAlchemy import failed" }
}
catch {
    Write-Host "SQLAlchemy foi bloqueado ao carregar uma extensao nativa. Instalando modo pure-Python..." -ForegroundColor Yellow
    & $venvPython -m pip uninstall -y SQLAlchemy | Out-Null
    $env:DISABLE_SQLALCHEMY_CEXT = "1"
    & $venvPython -m pip install --no-cache-dir --no-binary=SQLAlchemy "SQLAlchemy>=2.0,<3"
    & $venvPython -c "import sqlalchemy; print('SQLAlchemy OK:', sqlalchemy.__version__)"
}

Write-Host "Setup concluido. Execute run_dtiv.bat" -ForegroundColor Green

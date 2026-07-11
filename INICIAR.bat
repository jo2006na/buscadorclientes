@echo off
title Buscador de Clientes
cd /d "%~dp0"

echo ============================================
echo   BUSCADOR DE CLIENTES
echo   Iniciando programa, espera un momento...
echo ============================================
echo.

rem Instalar dependencias si falta flask
python -c "import flask" 2>nul
if errorlevel 1 (
    echo Instalando componentes necesarios la primera vez...
    python -m pip install -r requirements.txt
)

rem Abrir el navegador luego de unos segundos
start "" cmd /c "timeout /t 3 >nul && start http://localhost:5000"

python app.py

pause

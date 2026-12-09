@echo off
chcp 65001 >nul
title Music Pro - Servidor
color 0B
set "FRONTEND_DIR=%~dp0..\musicpro-frontend"

echo.
echo  ==========================================
echo   Music Pro Tour 2026 - Iniciando...
echo  ==========================================
echo.

if not exist "%~dp0venv\Scripts\activate.bat" (
    echo [ERROR] Entorno virtual no encontrado. Por favor, ejecuta instalar.bat primero.
    pause
    exit /b 1
)

where fnm >nul 2>&1
if %errorlevel%==0 (
    for /f "tokens=*" %%i in ('fnm env --shell cmd') do %%i
)

echo.
echo  Backend iniciando...
start "Music Pro - Backend Django (8000)" cmd /k "cd /d "%~dp0" && call venv\Scripts\activate.bat && python manage.py runserver"

if exist "%FRONTEND_DIR%\package.json" (
    echo  Frontend iniciando...
    start "Music Pro - Frontend React (5173)" cmd /k "cd /d "%FRONTEND_DIR%" && npm run dev"
) else (
    echo [ADVERTENCIA] No se encontro %~dp0..\musicpro-frontend\package.json. El frontend no se iniciara.
)

timeout /t 3 /nobreak >nul

echo.
echo  ==========================================
echo  URLS DISPONIBLES:
echo  ==========================================
echo  Backend / Tienda: http://127.0.0.1:8000/
echo  API v0: http://127.0.0.1:8000/api/v0/
echo  Frontend React: http://localhost:5173/
echo.

start "" "http://localhost:5173/"
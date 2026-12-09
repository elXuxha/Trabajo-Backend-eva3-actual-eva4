@echo off
chcp 65001 >nul
title Music Pro - Instalacion
color 0A
set "FRONTEND_DIR=%~dp0..\musicpro-frontend"

echo.
echo  ==========================================
echo   Music Pro Tour 2026 - INSTALACION
echo  ==========================================
echo.

python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python no esta instalado.
    echo  Descarga desde: https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist "%~dp0venv" (
    echo [1/6] Creando entorno virtual...
    python -m venv "%~dp0venv"
) else (
    echo [1/6] Entorno virtual ya existe.
)

call "%~dp0venv\Scripts\activate.bat"

pip install --upgrade pip >nul 2>&1
echo [2/6] Actualizando pip...

echo [3/6] Instalando dependencias...
pip install -r "%~dp0requirements.txt"
if %errorlevel% neq 0 (
    echo [ERROR] Error al instalar dependencias.
    pause
    exit /b 1
)

echo.
echo  ==========================================
echo  !!! ATENCION !!!
echo  MySQL (WampServer) debe estar en verde y corriendo antes de migrar.
echo  Presione una tecla para continuar con la base de datos...
pause >nul

echo [4/6] Aplicando migraciones...
python manage.py check
if %errorlevel% neq 0 (
    echo [ERROR] Fallo en la comprobacion de Django. Revisa configuracion y dependencias.
    pause
    exit /b 1
)

python manage.py migrate
if %errorlevel% neq 0 (
    echo [ERROR] Error al aplicar migraciones.
    pause
    exit /b 1
)

if exist "%FRONTEND_DIR%\package.json" (
    echo [5/6] Instalando dependencias de Frontend...
    where fnm >nul 2>&1
    if %errorlevel%==0 (
        for /f "tokens=*" %%i in ('fnm env --shell cmd') do %%i
        pushd "%FRONTEND_DIR%"
        npm install
        popd
    ) else (
        echo [5/6] Advertencia: fnm no encontrado. Saltando instalacion de frontend.
    )
) else (
    echo [5/6] Advertencia: No se encontro %~dp0..\musicpro-frontend\package.json. Saltando instalacion de frontend.
)

echo [6/6] Generando datos ficticios con Faker...
python generate_fake_data.py

echo [7/7] Creando usuarios de prueba...
python create_users.py

echo.
echo  ==========================================
echo   INSTALACION COMPLETADA CON EXITO!
echo  ==========================================
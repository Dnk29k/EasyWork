@echo off
chcp 65001 > nul
echo ============================================
echo   Instalando LimpiaGest...
echo ============================================
echo.

:: Verificar Python
python --version >nul 2>&1
if errorlevel 1 (
    echo Python no encontrado. Por favor instala Python 3.12 o superior e intenta de nuevo.
    echo Asegúrate de marcar "Add Python to PATH" durante la instalación.
    pause
    exit /b
)

:: Crear entorno virtual
echo Creando entorno virtual (venv)...
python -m venv venv
if errorlevel 1 (
    echo Error al crear el entorno virtual.
    pause
    exit /b
)

:: Activar entorno e instalar dependencias
echo Instalando dependencias necesarias (esto puede tardar unos minutos)...
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo Error al instalar las dependencias.
    pause
    exit /b
)

:: Crear estructura de carpetas de datos
if not exist data mkdir data
if not exist data\uploads mkdir data\uploads

echo.
echo ✅ LimpiaGest instalado correctamente.
echo    Haz doble clic en LimpiaGest.bat para iniciar la aplicación.
pause

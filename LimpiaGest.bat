@echo off
chcp 65001 > nul
echo Iniciando el servidor backend de LimpiaGest...
start /min cmd /c "cd /d %~dp0 && venv\Scripts\activate && python -m backend.main"
timeout /t 3 >nul
echo Abriendo la aplicación en tu navegador predeterminado...
start http://localhost:8080
exit

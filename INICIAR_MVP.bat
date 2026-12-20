@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Crie o ambiente Python 3.12 conforme o README.md antes de iniciar.
  pause
  exit /b 1
)
echo Abra http://127.0.0.1:5000 no navegador.
echo Para encerrar, pressione Ctrl+C.
".venv\Scripts\python.exe" -m backend.app
pause

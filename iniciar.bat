@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
if exist "%VENV_PY%" goto :run

set "SYSPY="
if exist "%LocalAppData%\Programs\Python\Python312\python.exe" set "SYSPY=%LocalAppData%\Programs\Python\Python312\python.exe"
if not defined SYSPY if exist "%ProgramFiles%\Python312\python.exe" set "SYSPY=%ProgramFiles%\Python312\python.exe"
if not defined SYSPY (
  where py >nul 2>&1
  if not errorlevel 1 set "SYSPY=py"
)
if not defined SYSPY (
  where python >nul 2>&1
  if not errorlevel 1 set "SYSPY=python"
)
if not defined SYSPY goto :nopython

echo Creando entorno local...
if "%SYSPY%"=="py" (
  py -3.12 -m venv .venv
) else (
  "%SYSPY%" -m venv .venv
)
if errorlevel 1 goto :venvfail
echo Instalando dependencias...
"%VENV_PY%" -m pip install --upgrade pip
"%VENV_PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :pipfail
if not exist "%VENV_PY%" goto :venvfail

:run
echo.
echo Sabores de Casa
echo http://127.0.0.1:8000
echo Cierra esta ventana para detener el sistema.
echo.
start "" "http://127.0.0.1:8000"
"%VENV_PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
goto :end

:nopython
echo No se encontro Python 3.12.
echo Instala Python 3.12 y marca Add python.exe to PATH.
goto :end

:venvfail
echo No se pudo crear el entorno virtual.
goto :end

:pipfail
echo Fallo la instalacion. Revisa la conexion e intenta de nuevo.
goto :end

:end
pause
endlocal
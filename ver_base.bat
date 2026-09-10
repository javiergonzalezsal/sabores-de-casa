@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "DB=%~dp0datos\sabores_casa.db"
if not exist "%DB%" (
  echo No se encontro la base de datos:
  echo   %DB%
  echo.
  echo Arranca el sistema una vez con iniciar.bat.
  echo Al abrir http://127.0.0.1:8000 se crea el archivo solo.
  echo.
  pause
  exit /b 1
)

set "DBBROWSER="
if exist "%ProgramFiles%\DB Browser for SQLite\DB Browser for SQLite.exe" set "DBBROWSER=%ProgramFiles%\DB Browser for SQLite\DB Browser for SQLite.exe"
if not defined DBBROWSER if exist "%ProgramFiles(x86)%\DB Browser for SQLite\DB Browser for SQLite.exe" set "DBBROWSER=%ProgramFiles(x86)%\DB Browser for SQLite\DB Browser for SQLite.exe"
if not defined DBBROWSER if exist "%LocalAppData%\Programs\DB Browser for SQLite\DB Browser for SQLite.exe" set "DBBROWSER=%LocalAppData%\Programs\DB Browser for SQLite\DB Browser for SQLite.exe"
if not defined DBBROWSER (
  where "DB Browser for SQLite.exe" >nul 2>&1
  if not errorlevel 1 for /f "delims=" %%I in ('where "DB Browser for SQLite.exe" 2^>nul') do (
    set "DBBROWSER=%%I"
    goto :abrir
  )
)

:abrir
if not defined DBBROWSER goto :noapp

echo Abriendo la base con DB Browser for SQLite
echo   %DB%
start "" "%DBBROWSER%" "%DB%"
exit /b 0

:noapp
echo No esta instalado DB Browser for SQLite.
echo.
echo Es un programa gratis. En una terminal de Windows escribe:
echo.
echo   winget install -e --id DBBrowserForSQLite.DBBrowserForSQLite
echo.
echo Si winget no funciona, descarga la version de Windows en:
echo   https://sqlitebrowser.org/
echo.
echo No instales MySQL ni PostgreSQL. La base es ese archivo .db
echo de la carpeta datos, no un servidor.
echo.
pause
exit /b 1

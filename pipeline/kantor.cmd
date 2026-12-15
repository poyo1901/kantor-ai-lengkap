@echo off
rem Perintah operasional kantor (Windows). Lihat kantor_cli.py.
setlocal
set "PY=%KANTOR_PYTHON%"
if "%PY%"=="" if exist "%~dp0..\..
untime\python\python.exe" set "PY=%~dp0..\..
untime\python\python.exe"
if "%PY%"=="" set "PY=python"
"%PY%" "%~dp0kantor_cli.py" %*

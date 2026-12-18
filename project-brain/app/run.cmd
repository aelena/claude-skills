@echo off
rem Starts the brain companion app and opens the browser. Extra arguments are passed on, e.g. run.cmd --port 8800
setlocal
python "%~dp0server.py" --open %*
if errorlevel 1 pause

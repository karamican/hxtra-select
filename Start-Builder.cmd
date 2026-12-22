@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
set PYTHONDONTWRITEBYTECODE=1
if exist ".venv\Scripts\python.exe" goto deps
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -m venv .venv
if errorlevel 1 goto fail
goto deps
:python
python -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -c "import numpy, ziglang" >nul 2>nul
if not errorlevel 1 goto launch
echo First run downloads NumPy and Zig into this folder. Firmware stays local.
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements-select.txt
if errorlevel 1 goto fail
:launch
".venv\Scripts\python.exe" selector.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Setup or startup failed. Use 64-bit Python 3.11 or 3.12 and check START-HERE.txt.
pause
exit /b 1

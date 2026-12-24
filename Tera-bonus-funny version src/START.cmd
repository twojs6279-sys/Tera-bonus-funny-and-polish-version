@echo off
setlocal
cd /d "%~dp0"
if not exist "Prank.py" goto missing
if not exist "ksztalty.py" goto missing
py -3 -c "import ctypes" >nul 2>&1
if not errorlevel 1 (
    where pyw.exe >nul 2>&1
    if errorlevel 1 (
        py -3 "%~dp0Prank.py"
    ) else (
        start "" pyw.exe -3 "%~dp0Prank.py"
    )
    exit /b
)
python -c "import ctypes, sys; sys.exit(sys.version_info.major != 3)" >nul 2>&1
if errorlevel 1 goto pythonmissing
where pythonw.exe >nul 2>&1
if errorlevel 1 (
    python "%~dp0Prank.py"
) else (
    start "" pythonw.exe "%~dp0Prank.py"
)
exit /b
:missing
echo Rozpakuj caly ZIP do jednego folderu.
pause
exit /b 1
:pythonmissing
echo Wymagany jest Python 3 dla Windows.
pause
exit /b 1

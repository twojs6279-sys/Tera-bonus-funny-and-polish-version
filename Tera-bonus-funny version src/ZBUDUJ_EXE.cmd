@echo off
setlocal
cd /d "%~dp0"
if not exist "Prank.py" goto missing
if not exist "ksztalty.py" goto missing
if exist "TeraBonus.exe" goto exists
set "PY=py -3"
py -3 -c "import ctypes" >nul 2>&1
if errorlevel 1 set "PY=python"
%PY% -c "import ctypes,sys; sys.exit(sys.version_info.major != 3)" >nul 2>&1
if errorlevel 1 goto pythonmissing
set "WORK=%TEMP%\PrankBuild-%RANDOM%-%RANDOM%"
mkdir "%WORK%" || goto failed
echo Tworze tymczasowe srodowisko Pythona i instaluje w nim PyInstaller...
%PY% -m venv "%WORK%\env" || goto failed
"%WORK%\env\Scripts\python.exe" -m pip install --disable-pip-version-check pyinstaller || goto failed
"%WORK%\env\Scripts\python.exe" -m PyInstaller --onefile --windowed --noupx --name TeraBonus --workpath "%WORK%\build" --specpath "%WORK%" --distpath "%CD%" "%CD%\Prank.py" || goto failed
if not exist "TeraBonus.exe" goto failed
echo Gotowe: "%CD%\TeraBonus.exe"
echo Tymczasowy folder kompilacji mozna usunac: "%WORK%"
pause
exit /b 0
:exists
echo Plik TeraBonus.exe juz istnieje. Nie zostal nadpisany.
pause
exit /b 1
:missing
echo Rozpakuj caly ZIP do jednego folderu.
pause
exit /b 1
:pythonmissing
echo Wymagany jest Python 3 dla Windows.
pause
exit /b 1
:failed
echo Budowanie nie powiodlo sie. Sprawdz komunikat powyzej.
pause
exit /b 1
